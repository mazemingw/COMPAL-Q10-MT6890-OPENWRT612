"""Reconstruct each supplied UBI rootfs and unpack selected porting components."""
from pathlib import Path
import hashlib
import json
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'OPENWRT/firmware-analysis/python-libs'))
from dissect.squashfs import SquashFS

IMAGES = {
    'official': 'guanfang-yuanbanbao/BM1R1A.GLO_023.040/ubi-rootfs.squashfs',
    'official-mod': 'guanfang-gaibanbao/rootfs_mod_0_2-guanfang-gai',
    'openwrt419': 'op-gaibanbao/rootfs_mod_0_3-op-gai',
}


def crc(data):
    return (zlib.crc32(data) ^ 0xffffffff) & 0xffffffff


def main():
    dest = ROOT / 'rootfs'
    dest.mkdir(exist_ok=True)
    records = {}
    for name, rel in IMAGES.items():
        data = (ROOT.parent / rel).read_bytes()
        lebs, geometry = {}, set()
        for pos in range(0, len(data), 262144):
            block = data[pos:pos + 262144]
            assert len(block) == 262144 and block[:4] == b'UBI#'
            assert crc(block[:60]) == int.from_bytes(block[60:64], 'big'), 'EC CRC'
            vid, start = struct.unpack_from('>II', block, 16)
            geometry.add((262144, vid, start))
            header = block[vid:vid + 64]
            assert header[:4] == b'UBI!'
            assert crc(header[:60]) == int.from_bytes(header[60:64], 'big'), 'VID CRC'
            volume, index = struct.unpack_from('>II', header, 8)
            if volume == 0:
                assert index not in lebs, 'Ambiguous duplicate LEB'
                lebs[index] = block[start:]
        assert sorted(lebs) == list(range(len(lebs)))
        image = b''.join(lebs[i] for i in range(len(lebs)))
        assert image[:4] == b'hsqs'
        size = struct.unpack_from('<Q', image, 40)[0]
        assert 96 <= size <= len(image)
        image = image[:size]
        sq = dest / (name + '.squashfs')
        sq.write_bytes(image)
        manifest, relevant = {}, []
        with sq.open('rb') as f:
            fs = SquashFS(f)
            stack = [('', fs.root)]
            while stack:
                prefix, node = stack.pop()
                if node.is_dir():
                    for child in node.iterdir():
                        stack.append((prefix + '/' + child.name, child))
                elif node.is_file():
                    blob = node.open().read()
                    manifest[prefix] = {'size': len(blob), 'sha256': hashlib.sha256(blob).hexdigest()}
                    if prefix.startswith(('/lib/firmware/nxp/', '/etc/modules.d/', '/lib/modules/')) or prefix in (
                        '/etc/openwrt_release', '/etc/init.d/wifi', '/etc/init.d/wlan', '/etc/init.d/ccci',
                        '/etc/init.d/mipc', '/lib/preinit/79_move_config', '/lib/upgrade/platform.sh',
                        '/etc/init.d/2ccci_fsd', '/etc/init.d/3ccci_mdinit', '/etc/init.d/mipc_wan.init',
                        '/usr/bin/ccci_fsd', '/usr/bin/ccci_mdinit', '/usr/bin/mipc_wan_cli',
                        '/usr/bin/mtk_netagent', '/usr/sbin/nvram_daemon', '/usr/bin/nvram_daemon',
                        '/usr/lib/libmipc_msg.so', '/usr/lib/libccci.so', '/usr/lib/libnvram.so',
                        '/lib/netifd/proto/mipc.sh', '/lib/upgrade/nand.sh', '/usr/bin/mtk_wan_mipc.sh'):
                        target = dest / name / prefix.lstrip('/')
                        assert target.resolve().is_relative_to((dest / name).resolve())
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(blob)
                        relevant.append(prefix)
                elif node.is_symlink():
                    manifest[prefix] = {'symlink': node.link}
        (dest / (name + '.manifest.json')).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        records[name] = {'source': rel, 'source_size': len(data), 'source_sha256': hashlib.sha256(data).hexdigest(),
                         'squashfs_size': size, 'squashfs_sha256': hashlib.sha256(image).hexdigest(),
                         'ubi_geometry_peb_vid_data': [list(v) for v in geometry], 'ubi_rootfs_lebs': len(lebs),
                         'entries': len(manifest), 'extracted_files': relevant,
                         'device_tree_files': [p for p in manifest if p.endswith(('.dtb', '.dts', '.dtsi'))]}
        print(name, 'squashfs', size, 'entries', len(manifest), 'extracted', len(relevant), 'CRC OK')
    (dest / 'sources.json').write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
