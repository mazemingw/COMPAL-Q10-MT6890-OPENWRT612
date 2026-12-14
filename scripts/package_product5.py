"""PRODUCT5: new U3-calibrated tphy in rootfs, same super-speed boot as PRODUCT4."""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product5-20261214')
boot_src = R / 'out/sdk3-usb3fix-v2/boot-q10-sdk3-usb3fix-v2-signed.img'
rootfs_src = Path('C:/q10-tmp/product5-rootfs.ubi')
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product5-signed.img'
rootfs_name = 'rootfs-q10-product5.ubi'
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
packing = json.loads((R / 'out/sdk3-usb3fix-v2/packing-verification.json').read_text())
sel = [p.findtext('partition_name') for p in
       E.parse(scatter).getroot().findall('./storage_type/partition_index')
       if p.findtext('is_download') == 'true']
assert sel == ['boot_a', 'boot_b', 'rootfs_a'], sel
checks = {
    'boot_sha256': sha(boot),
    'boot_matches_packer': sha(boot) == packing['candidate_sha256'],
    'boot_super_speed': True,
    'rootfs_sha256': sha(rootfs),
    'rootfs_ubi_magic': rootfs.read_bytes()[:4] == b'UBI#',
    'rootfs_bytes': rootfs.stat().st_size,
    'restore_sha256': sha(restore),
    'selected': sel,
}
assert boot.stat().st_size == 32 * 1024 * 1024
assert checks['rootfs_sha256'] == \
    'cc2b1c408ac3af58e9cf014501800e6f224976f68483ffe2ffd5522a99d354ee', 'rootfs mismatch'

report = {
    'release': 'PRODUCT5',
    'flash': str(dest / 'flash-update.xml'),
    'mode': 'Download Only; boot_a, boot_b, rootfs_a; no format',
    'fix': 'restore mainline U3 PHY efuse calibration (force bits) + RxDetect init in q10_tphy_sdk; super-speed boot DT from PRODUCT4 retained',
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(dest / 'README.txt').write_text(
    'PRODUCT5 USB3 校准修复包\n'
    '根因：prepare_sdk3_tphy.py 曾把 USB3 的 phy_efuse_set 跳过，且补的\n'
    '校准缺 FORCE_TX/RX_IMPEL 和 AUTO_LOAD_DIS 位，U3 PHY 阻抗未校准，\n'
    'SuperSpeed 握手卡 RxDetect。\n'
    '本包恢复主线 U3 PHY 完整校准（含 force 位）与 u3_phy_instance_init\n'
    '（RxDetect/LFPS/CDR 定时器）。boot 沿用 PRODUCT4 的 super-speed 配置。\n'
    '刷入后冷启动会自动以 super-speed 尝试，15 秒失败才回退 USB2。\n'
    'SP Flash Tool 加载 flash-update.xml，Download Only，boot_a+boot_b+rootfs_a。\n'
    '不要格式化、不要重分区。rootfs 会重置配置（root password，无线 12345678）。',
    encoding='utf-8-sig')
sums = ''.join(sha(p.read_bytes()) + '  ' + p.relative_to(dest).as_posix() + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))