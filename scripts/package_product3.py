"""Assemble the PRODUCT3 update bundle and run its consistency checks."""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product3-20261214')
boot_src = R / 'out/sdk3-usb3fix/boot-q10-sdk3-usb3fix-signed.img'
rootfs_src = Path('C:/q10-tmp/product3-rootfs.ubi')
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product3-signed.img'
rootfs_name = 'rootfs-q10-product3.ubi'
restore_name = 'boot-q10-original-restore.img'
for src, name in [(boot_src, boot_name), (rootfs_src, rootfs_name), (restore_src, restore_name)]:
    shutil.copyfile(src, dest / 'images' / name)

for n in ['DA_Q10_FULL_RECOVERY.bin', 'flash.xsd']:
    shutil.copyfile(base / n, dest / n)

SELECT = {'boot_a': boot_name, 'boot_b': boot_name, 'rootfs_a': rootfs_name}

scatter = E.parse(base / 'scatter-update.xml').getroot()
for p in scatter.findall('./storage_type/partition_index'):
    part = p.findtext('partition_name')
    if part in SELECT:
        p.find('is_download').text = 'true'
        p.find('file_name').text = 'images/' + SELECT[part]
    else:
        p.find('is_download').text = 'false'
        p.find('file_name').text = 'NONE'
E.indent(scatter)
scatter_path = dest / 'scatter-update.xml'
E.ElementTree(scatter).write(scatter_path, encoding='utf-8', xml_declaration=True)

flash = E.parse(base / 'flash-update.xml').getroot()
flash.find('dagent').text = str(dest / 'DA_Q10_FULL_RECOVERY.bin')
flash.find('scatter').text = str(scatter_path)
E.indent(flash)
E.ElementTree(flash).write(dest / 'flash-update.xml', encoding='utf-8', xml_declaration=True)

# ---- consistency checks ----
def sha(x):
    return hashlib.sha256(x.read_bytes() if isinstance(x, Path) else x).hexdigest()
checks = {}

tree = E.parse(dest / 'scatter-update.xml').getroot()
selected = [p.findtext('partition_name') for p in tree.findall('./storage_type/partition_index')
            if p.findtext('is_download') == 'true']
checks['selected_partitions'] = selected
assert selected == ['boot_a', 'boot_b', 'rootfs_a'], selected

for p in tree.findall('./storage_type/partition_index'):
    if p.findtext('is_download') == 'true':
        f = dest / p.findtext('file_name')
        assert f.is_file(), f
for p in tree.findall('./storage_type/partition_index'):
    if p.findtext('is_download') != 'true':
        assert p.findtext('file_name') == 'NONE', p.findtext('partition_name')

flash_tree = E.parse(dest / 'flash-update.xml').getroot()
dagent = Path(flash_tree.findtext('dagent'))
assert dagent.is_file() and Path(flash_tree.findtext('scatter')).is_file()

boot = dest / 'images' / boot_name
rootfs = dest / 'images' / rootfs_name
restore = dest / 'images' / restore_name

packing = json.loads((R / 'out/sdk3-usb3fix/packing-verification.json').read_text())
checks['boot_sha256'] = sha(boot)
assert checks['boot_sha256'] == packing['candidate_sha256'], 'boot image mismatch vs packing'
checks['boot_matches_packer'] = True
checks['kernel_unchanged'] = packing['kernel_image_unchanged']
checks['nfi_status'] = packing['nfi_status']
assert packing['nfi_status'] == 'okay'

assert boot.stat().st_size == 32 * 1024 * 1024, boot.stat().st_size
assert rootfs.read_bytes()[:4] == b'UBI#', 'rootfs is not a UBI image'
checks['rootfs_ubi_magic'] = True
checks['rootfs_sha256'] = sha(rootfs)
checks['rootfs_bytes'] = rootfs.stat().st_size

checks['restore_sha256'] = sha(restore)
assert checks['restore_sha256'] == \
    '612a2a7b0a68ec87967eb2778ba04476eb3e8646751f87cce9843e59cf385440', 'restore is not stock boot_a'

checks['dagent_sha256'] = sha(dagent)
checks['boot_and_rootfs_files'] = sorted(SELECT.values())

report = {
    'release': 'PRODUCT3',
    'flash': str(dest / 'flash-update.xml'),
    'mode': 'Download Only; boot_a, boot_b, rootfs_a; no format, no repartition',
    'contains': ['IMS APN profile fix', 'APN presets with user/pass = apn', 'dial pad',
                 'SMS/dial without +86', 'USB3 vusb33 supply + U3 PHY init', 'no usb2-recovery marker'],
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
sums = ''.join(sha(p.read_bytes()) + '  ' + str(p.relative_to(dest)) + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
