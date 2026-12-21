"""Regroup signed Lab5 images using the original SP Flash Tool v6 relative paths."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'scripts'))
from mtk_boot import audit_boot_data

def sha(data):
    return hashlib.sha256(data).hexdigest()

def make_portable(original):
    factory = root.parent / 'guanfang-yuanbanbao/BM1R1A.GLO_023.040/download_agent'
    out = Path.home()/'Downloads'/(original.stem + '-Portable.zip')
    if out.exists() or not __debug__:
        raise RuntimeError('New destination and assertions required')
    files = {}
    with ZipFile(original) as source:
        for line in source.read('SHA256SUMS').decode().splitlines():
            digest, path = line.split('  ', 1)
            assert sha(source.read(path)) == digest, path
        for name in ('status.sh', 'test-window.sh', 'build.json'):
            files[name] = source.read(name)
        readme = source.read('README.txt').decode('utf-8-sig')
        p = readme.index('1. 解压')
        q = readme.index('选 Download Only', p)
        readme = readme[:p] + (
            '1. 把便携 ZIP 复制到刷机电脑，完整解压到短英文目录。无需运行脚本。\n'
            '   SP Flash Tool V6 → Download-XML → 01-med\\download_agent\\flash.xml。\n'
            '   不要选 MT6890_openwrt_scatter.xml。不要从压缩包中直接打开，也不要单独移动 XML。\n'
            '   ') + readme[q:]
        readme = readme.replace('flash-02-ppe.xml', '02-ppe\\download_agent\\flash.xml')
        readme = readme.replace('flash-99-rollback.xml', '99-rollback\\download_agent\\flash.xml')
        assert 'Prepare.cmd' not in readme and 'flash-01-med.xml' not in readme
        files['README.txt'] = readme.encode('utf-8-sig')
        da = source.read('DA_Q10_FULL_RECOVERY.bin')
        assert sha(da) == '7abe0b8ccc01ec3f25036f1d44f48b2ed8c35f6a6409e5c15a4d924fa70e50c4'
        for stage in ['01-med', '99-rollback']:
            img = source.read('images/' + stage + '.img')
            assert sha(img) == json.loads(files['build.json'])['verified'][stage]['sha256']
            audit = audit_boot_data(img, stage)
            assert audit['image_signature_valid_with_delegated_key'] and audit['root_signature_valid_with_embedded_key']
            agent = stage + '/download_agent/'
            entry = (factory/'flash.xml').read_bytes().replace(b'DA_BR.bin', b'DA_Q10_FULL_RECOVERY.bin')
            assert ET.fromstring(entry).findtext('scatter') == '../MT6890_openwrt_scatter.xml'
            assert ET.fromstring(entry).findtext('dagent') == 'DA_Q10_FULL_RECOVERY.bin'
            files[agent+'flash.xml'] = entry
            files[agent+'flash.xsd'] = (factory/'flash.xsd').read_bytes()
            files[agent+'DA_Q10_FULL_RECOVERY.bin'] = da
            partition = source.read('scatter-'+stage+'.xml').replace(('images/'+stage+'.img').encode(), b'boot-verified.img')
            parts = ET.fromstring(partition).findall('.//partition_index')
            enabled = [a for a in parts if a.findtext('is_download') == 'true']
            assert len(parts) == 45 and len(enabled) == 1
            boot = enabled[0]
            assert boot.findtext('partition_name') == 'boot_a'
            assert boot.findtext('file_name') == 'boot-verified.img'
            assert int(boot.findtext('linear_start_addr'), 0) == int(boot.findtext('physical_start_addr'), 0) == 0x13500000
            assert int(boot.findtext('partition_size'), 0) == len(img) == 0x2000000
            files[stage+'/MT6890_openwrt_scatter.xml'] = partition
            files[stage+'/boot-verified.img'] = img
    files['SHA256SUMS'] = ''.join(sha(b)+'  '+n+'\n' for n,b in sorted(files.items())).encode()
    with ZipFile(out, 'x', ZIP_DEFLATED, compresslevel=4) as z:
        for n,b in files.items():
            z.writestr(n,b)
    with ZipFile(out) as z:
        assert all(z.read(n) == b for n,b in files.items())
    checksum = sha(out.read_bytes())
    out.with_suffix('.zip.sha256').write_text(checksum+'  '+out.name+'\n', encoding='ascii')
    print(out, out.stat().st_size, checksum)

if __name__ == '__main__':
    make_portable(root/'out/ppe/Q10-P20-PPE-Lab5.zip')
