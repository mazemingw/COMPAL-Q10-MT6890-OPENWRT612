"""Verify RAM diagnostic artifacts, embedded initramfs and real QEMU evidence."""
from pathlib import Path
import gzip
import hashlib
import json
import stat
import struct
import subprocess
import zlib
from fdt import read_fdt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/ramdiag'
checks = []


def require(condition, description):
    assert condition, description
    checks.append(description)


require((OUT / 'build-exit-code').read_text().strip() == '0', 'Build exited successfully')
for line in (OUT / 'SHA256SUMS').read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    require(hashlib.sha256((OUT / name).read_bytes()).hexdigest() == expected, 'Build-host hash: ' + name)
archive = (OUT / 'initramfs.cpio').read_bytes()
require(gzip.decompress((OUT / 'initramfs.cpio.gz').read_bytes()) == archive, 'Standalone gzip archive matches newc archive')
entries, offset = {}, 0
while offset < len(archive):
    header = archive[offset:offset + 110]
    require(header[:6] == b'070701', f'newc header at {offset}')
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
for path, source in [('init', 'init'), ('bin/q10-report', 'q10-report'), ('bin/q10-selftest', 'q10-selftest')]:
    require(entries[path]['data'] == (ROOT / 'ramdiag' / source).read_bytes(), path + ' matches reviewed source')
    require(entries[path]['fields'][1] == stat.S_IFREG | 0o755, path + ' is executable')
require(entries['bin/sh']['data'].rstrip(b'\0') == b'busybox', '/bin/sh points to static BusyBox (newc may include terminal NUL)')
require(entries['dev/console']['fields'][9:11] == [5, 1], '/dev/console character-device number')
require(entries['bin/busybox']['data'] == (OUT / 'busybox').read_bytes(), 'Embedded BusyBox matches artifact')
elf = (OUT / 'busybox').read_bytes()
require(elf[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', elf, 18)[0] == 183, 'BusyBox is little-endian ELF64 AArch64')
phoff = struct.unpack_from('<Q', elf, 32)[0]
phsize, phcount = struct.unpack_from('<HH', elf, 54)
ptypes = [struct.unpack_from('<I', elf, phoff + i * phsize)[0] for i in range(phcount)]
require(2 not in ptypes and 3 not in ptypes, 'BusyBox has no dynamic loader or dynamic program segment')
image = (OUT / 'Image').read_bytes()
require(image[56:60] == b'ARM\x64', 'ARM64 Image magic')
memory_size = struct.unpack_from('<Q', image, 16)[0]
require(len(image) <= memory_size, 'Image file fits its declared memory footprint')
require(0x40080000 + memory_size < 0x41f00000, 'Diagnostic Image stays below original header DTB address')
require(0x40080000 + memory_size < 0x42880000, 'Diagnostic Image stays below current pstore reservation')
embedded = []
for position in range(len(image)):
    if image[position:position + 4] == b'\x1f\x8b\x08\x00':
        try:
            stream = zlib.decompressobj(16 + zlib.MAX_WBITS)
            payload = stream.decompress(image[position:])
            if stream.eof and payload == archive:
                embedded.append(position)
        except zlib.error:
            pass
require(len(embedded) == 1, 'Built Image contains exactly the verified compressed initramfs')
config = set((OUT / 'config').read_text().splitlines())
for line in ['# CONFIG_BLOCK is not set', '# CONFIG_MTD is not set', '# CONFIG_MMC is not set',
             '# CONFIG_PCI is not set', '# CONFIG_NET is not set', 'CONFIG_RELOCATABLE=y',
             'CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y', 'CONFIG_WATCHDOG_OPEN_TIMEOUT=0',
             'CONFIG_WATCHDOG_SYSFS=y', 'CONFIG_PSTORE_RAM=y', 'CONFIG_PSTORE_CONSOLE=y']:
    require(line in config, 'Final config: ' + line)
nodes, _ = read_fdt((OUT / 'mt6890-q10-ramdiag.dtb').read_bytes())
stock, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
for key in ['compatible', 'reg']:
    require(nodes['/watchdog@10007000'][key] == stock['/watchdog@10007000'][key], 'Watchdog ' + key + ' matches Q10 DT')
require(nodes['/nfi@11005000']['status'] == b'disabled\0', 'NAND node is disabled')
dtc = ROOT / 'tools/ucrt64/bin/dtc.exe'
proc = subprocess.run([str(dtc), '-I', 'dtb', '-O', 'dts', '-o', str(OUT / 'mt6890-q10-ramdiag.compiled.dts'),
                       str(OUT / 'mt6890-q10-ramdiag.dtb')], capture_output=True)
require(proc.returncode == 0 and not proc.stderr, 'Q10 diagnostic DTB decompiles without DTC warnings')
for stem in ['qemu', 'qemu-placement']:
    report = json.loads((OUT / (stem + '-test.json')).read_text())
    require(report['passed'] and report['exit_code'] == 0, stem + ': VM boot/shell/selftest/poweroff passed')
    require(report['q10_hardware_tested'] is False, stem + ': does not claim a Q10 hardware test')
    lines = {line.strip() for line in (OUT / (stem + '-serial.log')).read_bytes().replace(b'\r', b'').splitlines()}
    for marker in report['markers']:
        require(marker.encode() in lines, stem + ': actual serial output ' + marker)
placement = json.loads((OUT / 'qemu-placement-test.json').read_text())['placement_probe']
require(placement['observed_kernel_code_address'] == '0x40080000', 'QEMU placement probe actually executed at Q10 header load address')
require(placement['original_image_sha256'] == hashlib.sha256(image).hexdigest(), 'Placement probe originates from this exact Image')
result = {'checks_passed': len(checks), 'checks': checks, 'image_file_size': len(image), 'image_memory_size': memory_size,
          'embedded_archive_offset': hex(embedded[0]), 'archive_entries': len(entries),
          'qemu_normal_and_q10_load_address_probe_passed': True, 'q10_hardware_tested': False,
          'boot_image_packed': False, 'storage_drivers_enabled': False,
          'sha256': {name: hashlib.sha256((OUT / name).read_bytes()).hexdigest() for name in ['Image', 'mt6890-q10-ramdiag.dtb', 'busybox', 'initramfs.cpio.gz']}}
(OUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'checks'}, indent=2))
