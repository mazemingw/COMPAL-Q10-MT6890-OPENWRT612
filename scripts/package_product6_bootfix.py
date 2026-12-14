"""Boot-only fix: add the missing da_ref analog clock to the USB3 PHY node.

Mainline phy-mtk-tphy requires two clocks per PHY instance ("ref" + "da_ref").
Our DT only had "ref", so the U3 PHY analog reference (stock u3phya_ref =
clk26m) was never enabled and SuperSpeed training never left RxDetect.
Only boot_a/boot_b change (DTB only; kernel Image/rootfs unchanged).
"""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product6-bootfix-20261215')
boot_src = R / 'out/sdk3-usb3fix-daref/boot-q10-sdk3-usb3fix-daref-signed.img'
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product6-signed.img'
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
packing = json.loads((R / 'out/sdk3-usb3fix-daref/packing-verification.json').read_text())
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

# The DTB in the new boot image must carry the da_ref clock; the old one must not.
new_boot = boot.read_bytes()
assert b'da_ref' in new_boot, 'new boot missing da_ref'
assert b'da_ref' not in (R / 'out/sdk3-usb3fix-v2/boot-q10-sdk3-usb3fix-v2-signed.img').read_bytes()

report = {
    'release': 'PRODUCT6-bootfix',
    'flash': str(dest / 'flash-bootonly.xml'),
    'mode': 'Download Only; boot_a, boot_b only; no rootfs, no format',
    'fix': 'add missing da_ref analog clock (clk26m) to usb3-phy@11e30700; mainline tphy clk_bulk now enables both ref and da_ref',
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(dest / 'README.txt').write_text(
    'PRODUCT6 boot-only 修复包（只改设备树 USB3 PHY 时钟）\n'
    '根因：主线 phy-mtk-tphy 每实例需要两个时钟 "ref" + "da_ref"（模拟参考时钟），\n'
    '而 DTS 只给了 ref（clk26m）。U3 PHY 的 analog 参考时钟从未使能，\n'
    'SuperSpeed 训练一直停在 RxDetect。原厂用 u3phya_ref=clk26m 提供该时钟。\n'
    '本次在 usb3-phy@11e30700 节点补上 da_ref=clk26m，不改内核 Image、不改 rootfs。\n'
    'SP Flash Tool 加载 flash-bootonly.xml，Download Only，默认仅 boot_a + boot_b。\n'
    '不要格式化、不要刷 rootfs。\n'
    '刷入后请回传：\n'
    '  dmesg | grep -iE "u3p_dis|max_speed|super-speed|high-speed|u3 efuse"\n'
    '  cat /sys/class/udc/11201000.usb/state\n'
    '  cat /sys/class/udc/11201000.usb/current_speed\n'
    '若 15 秒未枚举会自动回退 USB2 RNDIS（192.168.77.1），SSH 不会失联。\n',
    encoding='utf-8-sig')
sums = ''.join(sha(p.read_bytes()) + '  ' + p.relative_to(dest).as_posix() + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
