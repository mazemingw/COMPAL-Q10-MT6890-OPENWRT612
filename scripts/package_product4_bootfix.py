"""Boot-only fix bundle: revert the vusb33-supply that broke USB2+USB3."""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product4-bootfix-20261214')
boot_src = R / 'out/sdk3-usb3fix-v2/boot-q10-sdk3-usb3fix-v2-signed.img'
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product4-signed.img'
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
packing = json.loads((R / 'out/sdk3-usb3fix-v2/packing-verification.json').read_text())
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

report = {
    'release': 'PRODUCT4-bootfix',
    'flash': str(dest / 'flash-bootonly.xml'),
    'mode': 'Download Only; boot_a, boot_b only; no rootfs, no format',
    'fix': 'remove vusb33-supply (was failing devm_regulator_get => no UDC => USB2 and USB3 both dead)',
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(dest / 'README.txt').write_text(
    'PRODUCT4 boot-only 修复包\n'
    '问题：PRODUCT3 的 vusb33-supply 指向 regulator-fixed，但内核未启用\n'
    'CONFIG_REGULATOR_FIXED_VOLTAGE，导致 mtu3 probe 报 failed to get vusb33，\n'
    'UDC 不注册，USB3 和 USB2 全部失效。\n'
    '本包只更新 boot_a/boot_b，移除该 supplier，恢复 dummy regulator 路径。\n'
    'rootfs 无需重刷（IMS/APN/拨号盘已在上一个包生效）。\n'
    'SP Flash Tool 加载 flash-bootonly.xml，Download Only，仅 boot_a+boot_b。\n'
    '不要格式化、不要刷 rootfs。',
    encoding='utf-8-sig')
sums = ''.join(sha(p.read_bytes()) + '  ' + p.relative_to(dest).as_posix() + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
