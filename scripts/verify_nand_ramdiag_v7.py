"""Verify the isolated NAND diagnostic image; never accesses the Q10."""
from pathlib import Path
import gzip
import hashlib
import json
import re
import stat
import shutil
import struct
import subprocess
import zlib
from fdt import read_fdt
from prepare_nand_readonly import body_span

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/nand-ramdiag-v7'
SOURCE = ROOT / 'build/nand-ramdiag-v7/nandx'
checks = []


def require(condition, description):
    if not condition:
        raise RuntimeError(description)
    checks.append(description)


def sha(data):
    return hashlib.sha256(data).hexdigest()


require((OUT / 'build-exit-code').read_text().strip() == '0', 'Build exited successfully')
log = (ROOT / 'out-v7-build.log').read_text(errors='replace')
require('Q10_NAND_RAMDIAG_BUILD_COMPLETE' in log, 'Build completion marker')
warnings = [line for line in log.splitlines() if re.search(r'\b(?:warning|error):', line)]
require(not warnings or (len(warnings) == 1 and 'applets/usage.c:52:' in warnings[0] and 'ignoring return value' in warnings[0]),
        'Only the recorded BusyBox host usage-generator warning; no kernel/module warnings')
release = (OUT / 'kernelrelease').read_text().strip()
require(release == '6.12.118-q10-nand-ramdiag-v7', 'Isolated kernel release')
for line in (OUT / 'SHA256SUMS').read_text().splitlines():
    expected, name = line.split()
    require(sha((OUT / name).read_bytes()) == expected, 'Build-host hash: ' + name)

prepared = json.loads((OUT / 'prepared.json').read_text())
for name, digest in prepared['files'].items():
    require(sha((SOURCE / name).read_bytes()) == digest, 'Prepared source: ' + name)
for guard in prepared['write_guards']:
    text = (SOURCE / guard['file']).read_text()
    start, end = body_span(text, guard['function'])
    body = re.sub(r'/\*.*?\*/', '', text[start:end], flags=re.S)
    require('return -EROFS;' in body and not re.search(
        r'\b(?:nandx_write|nandx_erase|writel|send_cmd|write_page|program_page)\s*\(', body),
        'Permanent write guard: ' + guard['function'])

archive = (OUT / 'initramfs.cpio').read_bytes()
require(gzip.decompress((OUT / 'initramfs.cpio.gz').read_bytes()) == archive, 'Standalone compressed archive')
entries, offset = {}, 0
while offset < len(archive):
    header = archive[offset:offset + 110]
    require(header[:6] == b'070701', 'newc header at ' + str(offset))
    fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
    size, name_size = fields[6], fields[11]
    name = archive[offset + 110:offset + 110 + name_size - 1].decode()
    offset = (offset + 110 + name_size + 3) & ~3
    payload = archive[offset:offset + size]
    offset = (offset + size + 3) & ~3
    if name == 'TRAILER!!!':
        break
    require(name not in entries, 'Unique archive path: ' + name)
    entries[name] = {'fields': fields, 'data': payload}
for path, source in [('init', 'ramdiag-nand/init'), ('bin/q10-report', 'ramdiag/q10-report'),
                     ('bin/q10-selftest', 'ramdiag-nand/q10-selftest')]:
    require(entries[path]['data'] == (ROOT / source).read_bytes(), 'Reviewed script: ' + path)
    require(entries[path]['fields'][1] == stat.S_IFREG | 0o755, 'Executable script: ' + path)
require(b'insmod' not in entries['init']['data'] and b'modprobe' not in entries['init']['data'],
        'Init does not automatically load NAND modules')
require(entries['bin/sh']['data'].rstrip(b'\0') == b'busybox', 'Static BusyBox shell symlink')
require(entries['dev/console']['fields'][9:11] == [5, 1], 'Console character-device number')
require(entries['etc/q10-kernelrelease']['data'].decode().strip() == release, 'Embedded release identity')
require(entries['lib/q10/SHA256SUMS']['data'] == (OUT / 'modules.SHA256SUMS').read_bytes(), 'Embedded module hash list')
for line in (OUT / 'modules.SHA256SUMS').read_text().splitlines():
    digest, name = line.split()
    data = (OUT / name).read_bytes()
    require(sha(data) == digest and entries['lib/q10/' + name]['data'] == data, 'Embedded matching module: ' + name)
    require(data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<HH', data, 16) == (1, 183), 'ARM64 module: ' + name)
    require(('vermagic=' + release + ' SMP mod_unload aarch64').encode() in data, 'Exact module ABI: ' + name)
require(b'depends=q10_pmt_ro\0' in (OUT / 'q10_nandx_ro.ko').read_bytes(), 'Required PMT module dependency')
busybox = (OUT / 'busybox').read_bytes()
require(entries['bin/busybox']['data'] == busybox, 'Embedded BusyBox matches artifact')
require(busybox[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', busybox, 18)[0] == 183, 'ARM64 BusyBox')
phoff = struct.unpack_from('<Q', busybox, 32)[0]
phsize, phcount = struct.unpack_from('<HH', busybox, 54)
ptypes = [struct.unpack_from('<I', busybox, phoff + i * phsize)[0] for i in range(phcount)]
require(2 not in ptypes and 3 not in ptypes, 'BusyBox has no dynamic loader or dynamic segment')
bc = set((OUT / 'busybox.config').read_text().splitlines())
for line in ['CONFIG_INSMOD=y', 'CONFIG_LSMOD=y', '# CONFIG_DD is not set',
             '# CONFIG_FLASH_ERASEALL is not set', '# CONFIG_NANDWRITE is not set']:
    require(line in bc, 'BusyBox config: ' + line)

image = (OUT / 'Image').read_bytes()
require(image[56:60] == b'ARM\x64', 'ARM64 Image magic')
memory_size = struct.unpack_from('<Q', image, 16)[0]
require(len(image) <= memory_size, 'Image fits declared memory footprint')
require(0x40080000 + memory_size < 0x41f00000, 'Image stays below header DTB address')
require(0x40080000 + memory_size < 0x42880000, 'Image stays below current pstore reservation')
embedded = []
for match in re.finditer(b'\x1f\x8b\x08\x00', image):
    try:
        stream = zlib.decompressobj(16 + zlib.MAX_WBITS)
        payload = stream.decompress(image[match.start():])
        if stream.eof and payload == archive:
            embedded.append(match.start())
    except zlib.error:
        pass
require(len(embedded) == 1, 'Image contains exactly the verified initramfs')
config = set((OUT / 'config').read_text().splitlines())
for line in ['# CONFIG_BLOCK is not set', 'CONFIG_MTD=y', '# CONFIG_MTD_UBI is not set',
             '# CONFIG_MTD_CMDLINE_PARTS is not set', '# CONFIG_MTD_OF_PARTS is not set',
             '# CONFIG_MMC is not set', '# CONFIG_PCI is not set', '# CONFIG_NET is not set',
             'CONFIG_RELOCATABLE=y', 'CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y',
             'CONFIG_WATCHDOG_OPEN_TIMEOUT=0', 'CONFIG_PSTORE_RAM=y', 'CONFIG_PSTORE_CONSOLE=y']:
    require(line in config, 'Kernel config: ' + line)
nodes, _ = read_fdt((OUT / 'mt6890-q10-nand-ramdiag.dtb').read_bytes())
stock, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
require(nodes['/nfi@11005000']['status'] == b'disabled\0', 'Q10 NFI disabled for initial kernel boot')
require(nodes['/nfi@11005000']['compatible'] == b'q10,mt6880-nfc-ro\0', 'Dedicated NAND compatible')
for key in ['compatible', 'reg']:
    require(nodes['/watchdog@10007000'][key] == stock['/watchdog@10007000'][key], 'Q10 watchdog ' + key)
proc = subprocess.run([shutil.which('dtc') or str(ROOT / 'tools/ucrt64/bin/dtc.exe'), '-I', 'dtb', '-O', 'dts', '-o',
                       str(OUT / 'mt6890-q10-nand-ramdiag.compiled.dts'),
                       str(OUT / 'mt6890-q10-nand-ramdiag.dtb')], capture_output=True)
require(proc.returncode == 0 and not proc.stderr, 'DTB decompiles without warnings')
case_count = 0
for name in ['host-tests.json', 'pmt-host-tests.json']:
    result = json.loads((OUT / name).read_text())
    require(result['passed'] and result['asan'] and result['ubsan'] and not result['hardware_accessed'], 'Host fault tests: ' + name)
    case_count += result['cases']
require(case_count == 32, 'All 32 host fault cases passed')
for stem in ['qemu', 'qemu-placement']:
    result = json.loads((OUT / (stem + '-test.json')).read_text())
    require(result['passed'] and result['exit_code'] == 0 and result['q10_hardware_tested'] is False, 'QEMU passed: ' + stem)
    lines = {line.strip() for line in (OUT / (stem + '-serial.log')).read_bytes().replace(b'\r', b'').splitlines()}
    require(result['markers'].get('Q10_NAND_MODULES_LOADED') is True, 'Both modules loaded in ' + stem)
    for marker in result['markers']:
        require(marker.encode() in lines, 'Guest serial marker: ' + stem + ': ' + marker)
placement = json.loads((OUT / 'qemu-placement-test.json').read_text())['placement_probe']
require(placement['observed_kernel_code_address'] == '0x40080000', 'QEMU code actually ran at Q10 load address')
require(placement['original_image_sha256'] == sha(image), 'Placement probe uses this exact Image')
require(sha((ROOT / 'out/ramdiag/Image').read_bytes()) == '79ae73ac940ce7ca9a42a9018f1941104e1e006cef5279f72332b30d77e4a9d8',
        'Original no-MTD diagnostic Image unchanged')
result = {'all_passed': True, 'checks_passed': len(checks), 'checks': checks,
          'module_release': release, 'host_fault_cases': case_count, 'qemu_modules_loaded': True,
          'q10_hardware_tested': False, 'q10_nand_probed': False, 'flash_image_generated': False,
          'image_file_size': len(image), 'image_memory_size': memory_size,
          'embedded_archive_offset': hex(embedded[0]), 'image_sha256': sha(image)}
(OUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'checks'}, indent=2))
