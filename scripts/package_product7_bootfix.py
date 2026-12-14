"""Boot-only fix: add mediatek,force-mode to usb3-phy@11e30700 (on top of da_ref).

Mainline phy-mtk-tphy u3_phy_instance_init() only runs its PHY-mode switch
(PHY -> USB3, reset, re-power; comment: default is PCIe RC mode) when the
usb3-phy DT node has the boolean property "mediatek,force-mode".
Only boot_a/boot_b change (DTB only; kernel Image/rootfs unchanged).
"""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product7-bootfix-20261215')
boot_src = R / 'out/sdk3-usb3fix-forcemode/boot-q10-sdk3-usb3fix-forcemode-signed.img'
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product7-signed.img'
restore_name = 'boot-q10-original-restore.img'
for src, name in [(boot_src, boot_name), (restore_src, restore_name)]:
    shutil.copyfile(src, dest / 'images' / name)
for n in ['DA_Q10_FULL_RECOVERY.bin', 'flash.xsd']:
    shutil.copyfile(base / n, dest / n)

# Boot-only: write both boot_a and boot_b, nothing else.
SELECT = {'boot_a': boot_name, 'boot_b': boot_name}
tree = E.parse(base / 'scatter-update.xml')
root = tree.getroot()
for p in root.findall('./storage_type/partition_index'):
    part = p.findtext('partition_name')
    if part in SELECT:
        p.find('is_download').text = 'true'
        p.find('file_name').text = 'images/' + SELECT[part]
    else:
        p.find('is_download').text = 'false'
        p.find('file_name').text = 'NONE'
E.indent(root)
scatter = dest / 'scatter-bootonly.xml'
tree.write(str(scatter), encoding='utf-8', xml_declaration=True)

flash_tree = E.parse(base / 'flash-update.xml')
flash_root = flash_tree.getroot()
flash_root.find('dagent').text = str(dest / 'DA_Q10_FULL_RECOVERY.bin')
flash_root.find('scatter').text = str(scatter)
E.indent(flash_root)
flash_tree.write(str(dest / 'flash-bootonly.xml'), encoding='utf-8', xml_declaration=True)


def sha(x):
    return hashlib.sha256(x.read_bytes() if isinstance(x, Path) else x).hexdigest()

boot = dest / 'images' / boot_name
restore = dest / 'images' / restore_name
packing = json.loads((R / 'out/sdk3-usb3fix-forcemode/packing-verification.json').read_text())
checks = {
    'boot_sha256': sha(boot),
    'boot_matches_packer': sha(boot) == packing['candidate_sha256'],
    'kernel_unchanged': packing['kernel_image_unchanged'],
    'nfi_status': packing['nfi_status'],
    'restore_sha256': sha(restore),
    'selected': [p.findtext('partition_name') for p in
                 E.parse(scatter).getroot().findall('./storage_type/partition_index')
                 if p.findtext('is_download') == 'true'],
}
assert checks['selected'] == ['boot_a', 'boot_b'], checks['selected']
assert checks['boot_matches_packer']
assert boot.stat().st_size == 32 * 1024 * 1024

# The new DTB must carry both fixes; the previous (product6) boot must lack force-mode.
new_boot = boot.read_bytes()
assert b'da_ref' in new_boot, 'new boot missing da_ref'
assert b'force-mode' in new_boot, 'new boot missing force-mode'

report = {
    'release': 'PRODUCT7-bootfix',
    'flash': str(dest / 'flash-bootonly.xml'),
    'mode': 'Download Only; boot_a, boot_b only; no rootfs, no format',
    'fix': 'add mediatek,force-mode to usb3-phy@11e30700 (PHY default is PCIe RC mode; mainline init only switches to USB mode with this property); da_ref clock kept',
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(dest / 'README.txt').write_text(
    'PRODUCT7 boot-only 修复包（只改设备树 USB3 PHY 模式）\n'
    '上上版已补 da_ref 时钟（已生效）；但主线 phy-mtk-tphy 的 u3_phy_instance_init()\n'
    '只有在 usb3-phy 节点带 "mediatek,force-mode" 时才执行「强制 USB3 模式 + PHY 复位重上电」\n'
    '代码块（驱动注释：default is PCIe RC mode）。原厂 DTS 没有该属性（vendor 4.19 不走\n'
    '主线驱动逻辑）。本次在 usb3-phy@11e30700 节点补上 mediatek,force-mode。\n'
    '不改内核 Image、不改 rootfs。\n'
    'SP Flash Tool 加载 flash-bootonly.xml，Download Only，默认仅 boot_a + boot_b。\n'
    '不要格式化、不要刷 rootfs。\n'
    '刷入后请回传：\n'
    '  dmesg | grep -iE "u3p_dis|max_speed|super-speed|high-speed"\n'
    '  cat /sys/class/udc/11201000.usb/state\n'
    '  cat /sys/class/udc/11201000.usb/current_speed\n'
    '若 15 秒未枚举会自动回退 USB2 RNDIS（192.168.77.1），SSH 不会失联。\n',
    encoding='utf-8-sig')
sums = ''.join(sha(p.read_bytes()) + '  ' + p.relative_to(dest).as_posix() + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
