"""Read-only format/cryptographic-consistency audit of the supplied Q10 images.

The certificate format is MediaTek's extended DER, not ordinary X.509.
Embedded public keys establish internal consistency, not eFuse trust or
availability of private signing keys. This script never writes a boot image.
"""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import sys
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from fdt import read_fdt, printable, diff
from mtk_boot import sha, align, der, certificate, mkimage, verify_pair, hash_matches, audit_boot

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'evidence/boot-chain'
DEST.mkdir(parents=True, exist_ok=True)
FW = ROOT.parent / 'guanfang-yuanbanbao/BM1R1A.GLO_023.040'


















def audit_lk():
    data = (FW / 'lk-verified.img').read_bytes()
    pos, groups = 0, []
    while pos < len(data) and any(data[pos:]):
        image = mkimage(data, pos)
        one = mkimage(data, align(image['end'], 16))
        two = mkimage(data, align(one['end'], 16))
        assert one['name'] == 'cert1' and two['name'] == 'cert2'
        cert, result = verify_pair(one['payload'], two['payload'])
        header_hash, scopes = hash_matches(cert, {'payload': image['payload'],
                                               'payload_with_alignment': data[pos + 512:one['offset']]})
        assert header_hash == hashlib.sha256(image['header']).digest()
        result.update(name=image['name'], offset=hex(pos), payload_size=len(image['payload']),
                      header_hash_valid=True, content_hash_scope=scopes)
        groups.append(result)
        if image['name'] == 'lk_main_dtb':
            table = image['payload']
            magic, total, hsize, esize, count, eoff, _, _ = struct.unpack_from('>8I', table)
            assert magic == 0xd7b7ab1e and total == len(table) and count == 1
            size, offset = struct.unpack_from('>II', table, eoff)
            blob = table[offset:offset + size]
            nodes, _ = read_fdt(blob)
            (DEST / 'q10-lk-main.dtb').write_bytes(blob)
            stock, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
            changes = diff(stock, nodes)
            result.update(dtb_nodes=len(nodes), dtb_sha256=sha(blob), boot_dtb_property_differences=len(changes))
            (DEST / 'boot-to-lk-main.diff.json').write_text(json.dumps(changes, indent=2) + '\n')
        pos = align(two['end'], 16)
    assert pos == len(data) or not any(data[pos:])
    return {'file_sha256': sha(data), 'groups': groups}


def disassembly():
    sys.path.insert(0, str(ROOT / 'tools/analysis-python'))
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
    data = (FW / 'lk-verified.img').read_bytes()
    engine = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    engine.skipdata = True
    # Primary LK entry literal pool identifies its linked base as 0x84000000.
    ins = list(engine.disasm(data[512:0x33a00], 0x84000000))
    windows = []
    for i, op in enumerate(ins):
        memory_path = op.mnemonic == 'movw' and op.op_str.endswith(('#0xec75', '#0xf002'))
        kernel_window = op.mnemonic.startswith('mov') and op.op_str == 'r6, #0x2800000'
        if memory_path or kernel_window:
            windows.append('\n'.join(f'file+0x{x.address - 0x84000000 + 512:06x} linked=0x{x.address:08x}: {x.mnemonic} {x.op_str}'
                                     for x in ins[max(0, i - 5):i + 13]))
    assert len(windows) >= 5
    (DEST / 'lk-selected-disassembly.txt').write_text('\n\n'.join(windows) + '\n')


def main():
    result = {'scope': 'Offline internal-consistency checks only; not eFuse trust or hardware boot verification',
              'boot': [audit_boot(p) for p in [FW / 'boot-verified.img', ROOT / 'evidence/live/boot_a.img',
                                              ROOT / 'evidence/live/boot_b.img']],
              'lk': audit_lk(), 'private_keys_used': False, 'boot_image_generated': False,
              'cpe_accessed': False, 'ttl_pad_location': 'unknown', 'ttl_voltage': 'unknown',
              'q10_memory_dump_boot_configuration': 'already captured; no new device access'}
    dtc = ROOT / 'tools/ucrt64/bin/fdtget.exe'
    image_dtb = ROOT / 'out/ramdiag/mt6890-q10-ramdiag.dtb'
    output = subprocess.run([str(dtc), '-tx', str(image_dtb), '/memory', 'reg'], capture_output=True, check=True)
    result['modern_libfdt_memory_path_lookup'] = output.stdout.decode().strip()
    result['memory_path_lookup_limit'] = 'Tests host libfdt; Q10 LK is still not executed by this audit'
    disassembly()
    (DEST / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Verified 3 boot images and', len(result['lk']['groups']), 'signed LK subimages')
    print('Embedded LK DTB:', result['lk']['groups'][-1].get('dtb_nodes'), 'nodes')
    print('No private keys, image signing, boot packing, CPE connection or flash writes')


if __name__ == '__main__':
    main()
