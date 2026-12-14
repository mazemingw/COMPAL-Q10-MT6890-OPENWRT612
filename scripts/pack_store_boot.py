"""Pack and sign a Q10 diagnostic boot candidate locally. Never flashes/reboots.

Uses the original Q10 cert1 and cert2 template, and a separately verified public
MediaTek SDK test image key. Cryptographic validity is not a hardware boot test.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import struct
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from fdt import read_fdt
from mtk_boot import align, audit_boot, certificate, der, mkimage, sha

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/partition-trial'
PARTITION = 32 * 1024 * 1024


def mkid(kernel, dtb):
    identity = hashlib.sha1()
    for blob in [kernel, b'', b'', b'', dtb]:
        identity.update(blob)
        identity.update(struct.pack('<I', len(blob)))
    return identity.digest() + bytes(12)


def body(header, kernel, table):
    header = bytearray(header)
    struct.pack_into('<I', header, 8, len(kernel))
    struct.pack_into('<I', header, 1648, len(table))
    header[576:608] = mkid(kernel, table)
    return bytes(header) + kernel + bytes(align(len(kernel), 2048) - len(kernel)) + table + bytes(align(len(table), 2048) - len(table))


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dtb', type=Path, default=ROOT / 'out/nand-ramdiag/mt6890-q10-nand-ramdiag.dtb')
    parser.add_argument('--output-dir', type=Path, default=OUT)
    parser.add_argument('--candidate-name', default='boot-q10-nand-ramdiag-signed.img')
    parser.add_argument('--kernel-dir', type=Path, default=ROOT / 'out/nand-ramdiag')
    parser.add_argument('--nfi-status', choices=['disabled', 'okay'], default='disabled')
    args = parser.parse_args()
    assert Path(args.candidate_name).name == args.candidate_name
    OUT = args.output_dir.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    template_path = ROOT / 'evidence/live/boot_a.img'
    original = template_path.read_bytes()
    original_audit = audit_boot(template_path)
    assert len(original) == PARTITION and sha(original) == '612a2a7b0a68ec87967eb2778ba04476eb3e8646751f87cce9843e59cf385440'
    ks = struct.unpack_from('<I', original, 8)[0]
    ds = struct.unpack_from('<I', original, 1648)[0]
    table_start = 2048 + align(ks, 2048)
    old_table = original[table_start:table_start + ds]
    old_body_end = table_start + align(ds, 2048)
    assert body(original[:2048], original[2048:2048 + ks], old_table) == original[:old_body_end], 'Original body reconstruction'
    h = struct.unpack_from('>8I', old_table)
    assert h[0] == 0xd7b7ab1e and h[1] == len(old_table) and h[2:6] == (32, 32, 1, 32)
    entry = struct.unpack_from('>8I', old_table, 32)
    assert entry[1] == 64 and old_table[64:64 + entry[0]] == (ROOT / 'device-tree/q10-stock.dtb').read_bytes()
    image_path = args.kernel_dir / 'Image'
    image = image_path.read_bytes()
    probe = json.loads((args.kernel_dir / 'qemu-placement-test.json').read_text())
    assert probe['passed'] and probe['placement_probe']['original_image_sha256'] == sha(image)
    assert image[56:60] == b'ARMd'
    text_offset, memory_size = struct.unpack_from('<QQ', image, 8)
    assert text_offset == 0 and 0x40080000 + memory_size < 0x41f00000
    config = (args.kernel_dir / 'config').read_text()
    assert 'CONFIG_RELOCATABLE=y' in config
    fdt = args.dtb.read_bytes()
    nodes, meta = read_fdt(fdt)
    assert meta['total_size'] == len(fdt)
    assert nodes['/nfi@11005000']['status'] == args.nfi_status.encode() + b'\0'
    assert nodes['/nfi@11005000']['compatible'] == b'q10,mt6880-nfc-store\0q10,mt6880-nfc-ro\0'
    verified=json.loads((args.kernel_dir/'verification.json').read_text())
    assert verified['all_passed'] and verified['conditional_user_data_overlay'] and verified['contains_private_device_data']
    for path in ['/chosen', '/reserved-memory', '/reserved-memory/gps-reserve-memory',
                 '/reserved-memory/wocpu0_emi@50000000', '/reserved-memory/wocpu1_emi@50040000',
                 '/reserved-memory/wocpu_data@50100000']:
        assert path in nodes, path
    assert '/memory@40000000' in nodes
    table = struct.pack('>8I', h[0], len(fdt) + 64, *h[2:]) + struct.pack('>8I', len(fdt), 64, *entry[2:]) + fdt
    compressed = bytearray(gzip.compress(image, compresslevel=9, mtime=0))
    compressed[9] = 3
    assert gzip.decompress(compressed) == image
    new_body = body(original[:2048], bytes(compressed), table)
    allowed = set(range(8, 12)) | set(range(576, 608)) | set(range(1648, 1652))
    assert all(i in allowed for i in range(2048) if new_body[i] != original[i])
    one = mkimage(original, old_body_end)
    two = mkimage(original, align(one['end'], 16))
    assert one['name'] == 'cert1' and two['name'] == 'cert2'
    c1, c2 = certificate(one['payload']), certificate(two['payload'])
    key_path = ROOT / 'reference/mtk-test-signing/img_prvk.pem'
    private = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    assert private.public_key().public_numbers() == c1['keys'][1].public_numbers() == c2['keys'][0].public_numbers()
    old_hash = hashlib.sha256(original[2048:old_body_end]).digest()
    old_header_hash = hashlib.sha256(original[:2048]).digest()
    tbs = c2['tbs']
    assert tbs.count(old_hash) == tbs.count(old_header_hash) == 1
    new_tbs = tbs.replace(old_hash, hashlib.sha256(new_body[2048:]).digest()).replace(old_header_hash, hashlib.sha256(new_body[:2048]).digest())
    signature = private.sign(new_tbs, padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32), hashes.SHA256())
    # The original certificate is SEQUENCE {TBS, algorithm, BIT STRING signature}.
    cert_tree = der(two['payload'])
    assert len(signature) == 256 and len(cert_tree['children']) == 3
    assert two['payload'].endswith(c2['signature']) and len(c2['signature']) == 256
    cert = two['payload'].replace(tbs, new_tbs)
    cert = cert[:-256] + signature
    assert len(cert) == len(two['payload'])
    signed = new_body + one['header'] + one['payload']
    signed += bytes(align(len(signed), 16) - len(signed))
    signed += two['header'] + cert
    signed += bytes(align(len(signed), 16) - len(signed))
    compact_size = len(signed)
    assert compact_size < PARTITION
    signed += bytes(PARTITION - len(signed))
    candidate = OUT / args.candidate_name
    candidate.write_bytes(signed)
    checked = audit_boot(candidate)
    new_one = mkimage(signed, len(new_body))
    assert new_one['header'] + new_one['payload'] == one['header'] + one['payload'], 'Original cert1 unchanged'
    restore = OUT / 'boot-q10-original-restore.img'
    restore.write_bytes(original)
    result = {'candidate': candidate.name, 'candidate_sha256': sha(signed), 'partition_bytes': PARTITION,
              'compact_signed_bytes': compact_size, 'original_body_reconstruction_exact': True,
              'original_cert1_unchanged': True, 'public_sdk_image_key_matches_q10': True,
              'header_changes_only_kernel_size_dtb_size_id': True,
              'kernel_image_unchanged': True, 'kernel_sha256': sha(image),
              'kernel_text_offset': hex(text_offset), 'qemu_q10_address_probe_passed': True,
              'q10_kernel_booted': False, 'device_flash_written': False,
              'nfi_status': args.nfi_status, 'nand_policy':'user_data-only; default disarmed; owned overlay can arm', 'contains_private_device_data':True, 'device_bootloader_acceptance_verified': False,
              'restore': restore.name, 'restore_sha256': sha(original),
              'cryptographic_audit': checked, 'original_audit': original_audit}
    (OUT / 'packing-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    (OUT / 'SHA256SUMS').write_text(''.join(sha(p.read_bytes()) + '  ' + p.name + '\n' for p in [candidate, restore]))
    print(json.dumps({k: v for k, v in result.items() if k not in ['cryptographic_audit', 'original_audit']}, indent=2))


if __name__ == '__main__':
    main()
