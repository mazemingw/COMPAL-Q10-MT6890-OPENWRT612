"""Verify the first Q10 OpenWrt RAM artifact, without contacting Q10."""
from pathlib import Path
import gzip
import hashlib
import json
import re
import stat
import struct
import zlib
import argparse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/openwrt-store1'
p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,default=OUT);p.add_argument('--build-log',type=Path,default=ROOT/'out/openwrt-store1-build.log');args=p.parse_args();OUT=args.output_dir.resolve()
checks = []

def require(ok, description):
    if not ok:
        raise RuntimeError(description)
    checks.append(description)

def sha(data):
    return hashlib.sha256(data).hexdigest()

require((OUT/'build-exit-code').read_text().strip() == '0', 'Successful build exit')
release = (OUT/'kernelrelease').read_text().strip()
require(release == '6.12.118-q10-openwrt-store1', 'Custom kernel release')
log = args.build_log.read_text(errors='replace')
require('Q10_OPENWRT_STORE1_BUILD_COMPLETE' in log, 'Build completion marker')
warnings = [line for line in log.splitlines() if re.search(r'\b(?:warning|error):', line)]
cap_header=(ROOT/'build/openwrt-store1/linux-6.12.118/drivers/pmdomain/mediatek/mt6890-q10-pcie-pm.h').read_text()
require('#define Q10_SCPD_MD BIT(14)' in cap_header, 'MD capability fits the kernel u16 field')
require(not any('[-Woverflow]' in line for line in warnings), 'No capability overflow in STORE1 build')

require(all(any(x in line for x in ['applets/usage.c:52:', 'archival/libarchive/data_extract_all.c:235:', 'modutils/modutils.c:118:', 'mlan/mlan_init.c:1611:', 'mlan/mlan_init.c:1568:', '[-Wmissing-prototypes]', '[-Waddress]', '[-Wempty-body]', '[-Wimplicit-fallthrough]', '[-Wimplicit-fallthrough=]']) for line in warnings), 'No unreviewed compiler warning category')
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
for line in ['CONFIG_USB_MTU3=m','CONFIG_USB_MTU3_GADGET=y','CONFIG_USB_CONFIGFS_RNDIS=y','CONFIG_PHY_MTK_TPHY=y','CONFIG_NET=y','CONFIG_UNIX=y','CONFIG_INET=y','CONFIG_MTD=y','CONFIG_MFD_SYSCON=y',
             'CONFIG_BLOCK=y','CONFIG_MTD_UBI=y','# CONFIG_MMC is not set','CONFIG_PCI=y','CONFIG_NVMEM_Q10_DEVINFO=y','CONFIG_PCIE_MEDIATEK_GEN3=m','CONFIG_PHY_MTK_PCIE=m','CONFIG_CFG80211=y']:
    require(line in config, 'Kernel requirement '+line)
provenance = json.loads((OUT/'openwrt-rootfs-provenance.json').read_text())
require(provenance['sha256'] == '8fcb00eb886d9add37e111a4ec43d47d57aa74742281c6a8f348a7a7ec37edb7', 'Published official userspace digest')
prepared = json.loads((OUT/'prepared.json').read_text())
require(len(prepared['write_guards']) == 18, '18 permanent NAND write guards')
for name, digest in prepared['files'].items():
    require(sha((ROOT/'build/openwrt-store1/nandx'/name).read_bytes()) == digest, 'Compiled source '+name)
for name in ['qemu-test.json','qemu-placement-test.json']:
    result = json.loads((OUT/name).read_text())
    require(result['passed'], 'OpenWrt execution '+name)
for name in ['q10-usb-up','q10-usb-config']:
    require(entries['usr/sbin/'+name][1] == (ROOT/'port/usb1'/name).read_bytes().replace(b'*-q10-openwrt-usb1)', b'*-q10-openwrt-store1)'), 'Reviewed USB script '+name)
require(b'q10-usb-up' not in entries['etc/rc.local'][1], 'USB controller loading remains manual')
require(b'192.168.77.1' in entries['etc/config/network'][1], 'USB management address')
require(b"dhcp_option '3'" in entries['etc/config/dhcp'][1] and b"dhcp_option '6'" in entries['etc/config/dhcp'][1], 'DHCP advertises no default route or DNS')
guard=json.loads((OUT/'usb-guard-host-tests.json').read_text())
require(guard['passed'] and guard['power_bit_combinations']==1024, 'Read-only power guard host tests')
from fdt import read_fdt
old, om=read_fdt((ROOT/'out/nand-ramdiag-v5/mt6890-q10-nand-probe-v5.dtb').read_bytes())
new, nm=read_fdt((OUT/'mt6890-q10-openwrt-store1.dtb').read_bytes())
require(all(new.get(name)==props for name,props in old.items() if name!='/nfi@11005000'), 'Every proven base DT node/property except explicit NFI compatible preserved')
require(all(new['/nfi@11005000'].get(k)==v for k,v in old['/nfi@11005000'].items() if k!='compatible'),'NFI registers/IRQs/clocks/pins preserved')
require(new['/nfi@11005000']['compatible']==b'q10,mt6880-nfc-store\0q10,mt6880-nfc-ro\0','Explicit scoped NFI compatible plus RO fallback')
require(om['reservations']==nm['reservations'], 'DT reservation map preserved')
u=new['/usb@11201000'];phy=new['/usb-phy@11e30000/usb2-phy@11e30000']
stock,_=read_fdt((ROOT/'device-tree/q10-stock.dtb').read_bytes())
require(u['reg']==stock['/usb@11201000']['reg'] and u['interrupts']==stock['/usb@11201000']['interrupts'], 'Controller MMIO and IRQ match Q10 stock')
require(phy['reg']==stock['/usb-phy@11e30000/usb2-phy0@11e30000']['reg'], 'PHY MMIO matches stock')
require(u['dr_mode']==b'peripheral\0' and u['maximum-speed']==b'high-speed\0', 'USB2 device-only trial')
infra=struct.unpack('>I',new['/infracfg_ao@10001000']['phandle'])[0]
require(u['clocks']==struct.pack('>4I',infra,132,infra,73), 'Stock USB clock IDs')

exec((ROOT/'scripts/verify_store1_extra.py').read_text(), globals())

result = {'all_passed':True,'checks_passed':len(checks),'checks':checks,
          'kernel_release':release,'image_sha256':sha(image),'userspace_version':'25.12.6',
          'rootfs_in_ram':True,'nand_write_enabled':False,'conditional_user_data_overlay':True,'contains_private_device_data':True,'nand_write_policy':'only user_data; unowned partition remains disarmed','q10_hardware_tested':False,
          'hardware_network_wifi_modem_tested':False}
(OUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='checks'},indent=2))
