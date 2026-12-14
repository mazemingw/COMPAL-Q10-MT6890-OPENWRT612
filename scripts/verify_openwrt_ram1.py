"""Verify the first Q10 OpenWrt RAM artifact, without contacting Q10."""
from pathlib import Path
import gzip
import hashlib
import json
import re
import stat
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/openwrt-ram1'
checks = []

def require(ok, description):
    if not ok:
        raise RuntimeError(description)
    checks.append(description)

def sha(data):
    return hashlib.sha256(data).hexdigest()

require((OUT/'build-exit-code').read_text().strip() == '0', 'Successful build exit')
release = (OUT/'kernelrelease').read_text().strip()
require(release == '6.12.118-q10-openwrt-ram1', 'Custom kernel release')
log = (ROOT/'build-openwrt-ram1.log').read_text(errors='replace')
require('Q10_OPENWRT_RAM_BUILD_COMPLETE' in log, 'Build completion marker')
warnings = [line for line in log.splitlines() if re.search(r'\b(?:warning|error):', line)]
require(all('applets/usage.c:52:' in line and 'ignoring return value' in line for line in warnings), 'No kernel/module warnings')
for line in (OUT/'SHA256SUMS').read_text().splitlines():
    digest, name = line.split()
    require(sha((OUT/name).read_bytes()) == digest, 'Build artifact hash: '+name)
image = (OUT/'Image').read_bytes()
require(image[56:60] == b'ARMd', 'ARM64 Image')
offset, size = struct.unpack_from('<QQ', image, 8)
require(offset == 0 and len(image) <= size and 0x40080000+size < 0x41f00000, 'Image within proven Q10 load window')
archive = (OUT/'initramfs.cpio').read_bytes()
require(gzip.decompress((OUT/'initramfs.cpio.gz').read_bytes()) == archive, 'Initramfs gzip integrity')
embedded = []
for match in re.finditer(b'\x1f\x8b\x08\x00', image):
    try:
        stream = zlib.decompressobj(31)
        payload = stream.decompress(image[match.start():])
        if stream.eof and payload == archive:
            embedded.append(match.start())
    except zlib.error:
        pass
require(len(embedded) == 1, 'Exact reviewed initramfs embedded once')
entries = {}; pos = 0
while pos < len(archive):
    header = archive[pos:pos+110]
    require(header[:6] == b'070701', 'Valid newc header '+str(pos))
    fields = [int(header[6+i*8:14+i*8],16) for i in range(13)]
    size, name_size = fields[6], fields[11]
    name = archive[pos+110:pos+110+name_size-1].decode()
    pos = (pos+110+name_size+3)&~3
    payload = archive[pos:pos+size]; pos = (pos+size+3)&~3
    if name == 'TRAILER!!!': break
    require(name not in entries, 'Unique archive entry '+name)
    entries[name] = (fields, payload)
for name in ['sbin/init','sbin/procd','sbin/ubusd','sbin/netifd','sbin/uci','usr/sbin/uhttpd']:
    data = entries[name][1]
    require(data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H',data,18)[0] == 183, 'AArch64 OpenWrt binary '+name)
require(b"DISTRIB_RELEASE='25.12.6'" in entries['etc/openwrt_release'][1], 'Official OpenWrt release identity')
require(b'INITRAMFS=1' in entries['init'][1] and b'tmpfs' in entries['init'][1], 'Official RAM-root init flow')
require(b'ttyS0::askfirst' in entries['etc/inittab'][1], 'Q10 UART login')
require(not any(name.startswith(('lib/modules/','etc/modules.d/','etc/modules-boot.d/')) and entries[name][0][1]&stat.S_IFREG for name in entries), 'No foreign kernel modules or autoload files')
require(b'\nP:kernel\n' not in entries['lib/apk/db/installed'][1] and b'\nP:kmod-' not in entries['lib/apk/db/installed'][1], 'No foreign kernel package version claims')
for line in (OUT/'modules.SHA256SUMS').read_text().splitlines():
    digest, name = line.split(); data = entries['lib/q10/'+name][1]
    require(sha(data) == digest and data == (OUT/name).read_bytes(), 'Matching embedded module '+name)
    require(('vermagic='+release+' SMP mod_unload aarch64').encode() in data, 'Module ABI '+name)
config = set((OUT/'config').read_text().splitlines())
for line in ['CONFIG_NET=y','CONFIG_UNIX=y','CONFIG_INET=y','CONFIG_MTD=y','CONFIG_MFD_SYSCON=y',
             '# CONFIG_BLOCK is not set','# CONFIG_MTD_UBI is not set','# CONFIG_MMC is not set','# CONFIG_PCI is not set']:
    require(line in config, 'Kernel requirement '+line)
provenance = json.loads((OUT/'openwrt-rootfs-provenance.json').read_text())
require(provenance['sha256'] == '8fcb00eb886d9add37e111a4ec43d47d57aa74742281c6a8f348a7a7ec37edb7', 'Published official userspace digest')
prepared = json.loads((OUT/'prepared.json').read_text())
require(len(prepared['write_guards']) == 18, '18 permanent NAND write guards')
for name, digest in prepared['files'].items():
    require(sha((ROOT/'build/openwrt-ram1/nandx'/name).read_bytes()) == digest, 'Compiled source '+name)
for name in ['qemu-test.json','qemu-placement-test.json']:
    result = json.loads((OUT/name).read_text())
    require(result['passed'], 'OpenWrt execution '+name)
result = {'all_passed':True,'checks_passed':len(checks),'checks':checks,
          'kernel_release':release,'image_sha256':sha(image),'userspace_version':'25.12.6',
          'rootfs_in_ram':True,'nand_write_enabled':False,'q10_hardware_tested':False,
          'hardware_network_wifi_modem_tested':False}
(OUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='checks'},indent=2))
