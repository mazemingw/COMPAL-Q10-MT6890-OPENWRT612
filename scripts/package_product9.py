"""PRODUCT9: rootfs with full vendor (SDK) USB2 PHY init/power sequence tphy.

Same PRODUCT8 kernel (OTG+extcon, dual-role mtu3), same boot image.
Rootfs rebuilt from the flashed PRODUCT5 rootfs plus all live updates:
  q10_tphy_sdk.ko  -> --full-usb2-trial build (fb1f579f..., 37312)
  mtu3.ko          -> dual-role build (9e0f46a5..., 92064)
  xhci-mtk-hcd.ko  -> added (d78e2bfc..., 30784)
  q10_usb_switch.ko + autoload q10-usb-up (e3284f32 / efd3869b)
  SHA256SUMS regenerated (25 lines)
"""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product9-20261215')
boot_src = R / 'out/sdk3-usb3otg/boot-q10-sdk3-usb3otg-signed.img'
rootfs_src = Path('C:/q10-tmp/product9-rootfs.ubi')
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product9-signed.img'
rootfs_name = 'rootfs-q10-product9.ubi'
restore_name = 'boot-q10-original-restore.img'
for src, name in [(boot_src, boot_name), (rootfs_src, rootfs_name), (restore_src, restore_name)]:
    shutil.copyfile(src, dest / 'images' / name)
for n in ['DA_Q10_FULL_RECOVERY.bin', 'flash.xsd']:
    shutil.copyfile(base / n, dest / n)

SELECT = {'boot_a': boot_name, 'boot_b': boot_name, 'rootfs_a': rootfs_name}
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
scatter = dest / 'scatter-update.xml'
tree.write(str(scatter), encoding='utf-8', xml_declaration=True)

flash_tree = E.parse(base / 'flash-update.xml')
flash_root = flash_tree.getroot()
flash_root.find('dagent').text = str(dest / 'DA_Q10_FULL_RECOVERY.bin')
flash_root.find('scatter').text = str(scatter)
E.indent(flash_root)
flash_tree.write(str(dest / 'flash-update.xml'), encoding='utf-8', xml_declaration=True)


def sha(x):
    return hashlib.sha256(x.read_bytes() if isinstance(x, Path) else x).hexdigest()

boot = dest / 'images' / boot_name
rootfs = dest / 'images' / rootfs_name
restore = dest / 'images' / restore_name
packing = json.loads((R / 'out/sdk3-usb3otg/packing-verification.json').read_text())
sel = [p.findtext('partition_name') for p in
       E.parse(scatter).getroot().findall('./storage_type/partition_index')
       if p.findtext('is_download') == 'true']
assert sel == ['boot_a', 'boot_b', 'rootfs_a'], sel
checks = {
    'boot_sha256': sha(boot),
    'boot_matches_packer': sha(boot) == packing['candidate_sha256'],
    'kernel_sha256': packing['kernel_sha256'],
    'rootfs_sha256': sha(rootfs),
    'rootfs_ubi_magic': rootfs.read_bytes()[:4] == b'UBI#',
    'rootfs_bytes': rootfs.stat().st_size,
    'rootfs_tphy_fullu2_sha256': 'fb1f579ffcdae4a4ed6506a2f8e0c0e478ba3e8c5cc7daffbc11e4410c4227f2',
    'rootfs_mtu3_sha256': '9e0f46a52c0d4e9e4f5028998f84d98af5408d626823e5adca388e7fa90d636f',
    'rootfs_xhci_mtk_hcd_sha256': 'd78e2bfc376f7096a6b07e03750a58440d29e4c3319b434880b9ca54323b1762',
    'restore_sha256': sha(restore),
    'selected': sel,
}
assert boot.stat().st_size == 32 * 1024 * 1024
assert checks['rootfs_sha256'] == \
    '5a874d9f68adad3c83a9a4045ba7f422345ec420882964c3b49148d2eaaf7344'
assert checks['boot_matches_packer']

report = {
    'release': 'PRODUCT9',
    'flash': str(dest / 'flash-update.xml'),
    'mode': 'Download Only; boot_a, boot_b, rootfs_a; no format',
    'fix': 'full SDK (sdk-telephony) USB2 PHY init/power_on/off/exit/props_set sequence in q10_tphy_sdk; PRODUCT8 OTG+extcon kernel/boot retained; rootfs also carries dual-role mtu3.ko + xhci-mtk-hcd.ko + q10_usb_switch.ko + autoload q10-usb-up',
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(dest / 'README.txt').write_text(
    'PRODUCT9：完整复刻旧固件(SDK) USB2 PHY init/power 序列的试验包\n'
    '内容 = PRODUCT8 的 boot（OTG+extcon 内核 8664f818 + OTG DTB）+ 新 rootfs。\n'
    '新 rootfs：q10_tphy_sdk.ko 改用 --full-usb2-trial 版（SDK sdk-telephony 的\n'
    'u2_phy_instance_init/power_on/power_off/exit/props_set 整套替换；37312 字节，\n'
    'sha fb1f579f…）；并带上 dual-role mtu3.ko (9e0f46a5)、xhci-mtk-hcd.ko\n'
    '(d78e2bfc)、q10_usb_switch.ko (e3284f32) 和带 autoload 的 q10-usb-up。\n'
    '说明：早前试过一次 full-usb2-trial，但那时还没有 da_ref/force-mode/OTG+\n'
    'extcon。这次是在 PRODUCT8 全套配置之上再试。\n'
    'SP Flash Tool 加载 flash-update.xml，Download Only，\n'
    'boot_a+boot_b+rootfs_a（不要格式化、不要重分区）。\n'
    'rootfs 会重置配置（root password，无线 12345678）。\n'
    '开机自动尝试 super-speed；15 秒未枚举则回退 USB2 RNDIS (192.168.77.1)。',
    encoding='utf-8-sig')
sums = ''.join(sha(p.read_bytes()) + '  ' + p.relative_to(dest).as_posix() + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
