"""Verify the already packed diagnostic candidate and restore files; no hardware access."""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import struct
import subprocess
import xml.etree.ElementTree as ET
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from fdt import read_fdt
from mtk_boot import align, audit_boot, audit_boot_data, certificate, mkimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/partition-trial'
checks = []


def require(condition, name):
    if not condition:
        raise RuntimeError(name)
    checks.append(name)


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=OUT)
    parser.add_argument('--dtb', type=Path, default=ROOT / 'out/nand-ramdiag/mt6890-q10-nand-ramdiag.dtb')
    parser.add_argument('--kernel-dir', type=Path, default=ROOT / 'out/nand-ramdiag')
    parser.add_argument('--nfi-status', choices=['disabled', 'okay'], default='disabled')
    parser.add_argument('--stage-dir', type=Path, default=Path('C:/q10-trial-20261211'))
    args = parser.parse_args()
    OUT = args.output_dir.resolve()
    report = json.loads((OUT / 'packing-verification.json').read_text())
    candidate = OUT / report['candidate']
    image = candidate.read_bytes()
    for name in ['candidate', 'restore']:
        data = (OUT / report[name]).read_bytes()
        require(len(data) == 33554432, '32 MiB image: ' + name)
        require(hashlib.sha256(data).hexdigest() == report[name + '_sha256'], 'Recorded SHA256: ' + name)
        audit_boot(OUT / report[name])
        require(True, 'Certificate chain, image/header hashes and Android ID: ' + name)
    require((OUT / report['restore']).read_bytes() == (ROOT / 'evidence/live/boot_a.img').read_bytes() ==
            (ROOT / 'evidence/live/boot_b.img').read_bytes(), 'Restore is byte-exact original A/B boot')
    ks = struct.unpack_from('<I', image, 8)[0]
    ds = struct.unpack_from('<I', image, 1648)[0]
    table_start = 2048 + align(ks, 2048)
    end = table_start + align(ds, 2048)
    require(gzip.decompress(image[2048:2048 + ks]) == (args.kernel_dir / 'Image').read_bytes(), 'Signed boot contains exact verified kernel/initramfs')
    table = image[table_start:table_start + ds]
    magic, total, hsize, esize, count, entries_off, _, _ = struct.unpack_from('>8I', table)
    require((magic, total, hsize, esize, count, entries_off) == (0xd7b7ab1e, len(table), 32, 32, 1, 32), 'One-entry Android dt_table')
    size, offset = struct.unpack_from('>II', table, entries_off)
    fdt = table[offset:offset + size]
    require(fdt == args.dtb.read_bytes(), 'Signed boot contains exact diagnostic DTB')
    nodes, _ = read_fdt(fdt)
    require(nodes['/nfi@11005000']['status'] == args.nfi_status.encode() + b'\0' and
            nodes['/nfi@11005000']['compatible'] == b'q10,mt6880-nfc-store\0q10,mt6880-nfc-ro\0',
            'NFI status reviewed; separately scoped storage and original RO drivers match')
    one = mkimage(image, end)
    two = mkimage(image, align(one['end'], 16))
    c1, c2 = certificate(one['payload']), certificate(two['payload'])
    key = serialization.load_pem_private_key((ROOT / 'reference/mtk-test-signing/img_prvk.pem').read_bytes(), password=None)
    require(key.public_key().public_numbers() == c1['keys'][1].public_numbers() == c2['keys'][0].public_numbers(), 'Published SDK image key matches Q10 certificate')
    # Verify independently through the system's OpenSSL CLI.
    pub = OUT / 'cert2-image-public.pem'
    tbs = OUT / 'cert2-tbs.der'
    signature = OUT / 'cert2-signature.bin'
    pub.write_bytes(c1['keys'][1].public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    tbs.write_bytes(c2['tbs']); signature.write_bytes(c2['signature'])
    run = subprocess.run(['C:/Program Files/Git/usr/bin/openssl.exe', 'dgst', '-sha256', '-verify', str(pub),
                          '-sigopt', 'rsa_padding_mode:pss', '-sigopt', 'rsa_pss_saltlen:32',
                          '-sigopt', 'rsa_mgf1_md:sha256', '-signature', str(signature), str(tbs)], capture_output=True)
    require(run.returncode == 0 and b'Verified OK' in run.stdout, 'Independent OpenSSL certificate signature verification')
    for label, pos in [('header', 64), ('kernel', 3000), ('signature', two['end'] - 1)]:
        changed = bytearray(image); changed[pos] ^= 1
        try:
            audit_boot_data(changed, 'tampered-' + label)
        except (InvalidSignature, AssertionError):
            require(True, 'Reject tampered ' + label)
        else:
            raise RuntimeError('Accepted tampered ' + label)
    stage = args.stage_dir
    console = ET.parse(stage / 'console-readback.xml')
    require([c.tag for c in console.find('commands')] == ['READ-PARTITION'] * 3, 'Only three read commands in console config')
    require([c.get('partition') for c in console.find('commands')] == ['misc', 'boot_a', 'boot_b'], 'Read targets explicitly named')
    require(console.find('./general/connect-args').get('conn_stage') == '2nd DA', 'Connection target includes both DA stages')
    for scatter in stage.glob('scatter-*.xml'):
        parts = ET.parse(scatter).findall('./storage_type/partition_index')
        selected = [p.findtext('partition_name') for p in parts if p.findtext('is_download') == 'true']
        expected = [] if scatter.stem == 'scatter-readonly' else ['boot_' + scatter.stem[-1]]
        require(len(parts) == 47 and selected == expected, 'Exact selected partition: ' + scatter.name)
    require((stage / report['candidate']).read_bytes() == image, 'ASCII staging candidate matches reviewed image')
    result = {'all_passed': True, 'checks_passed': len(checks), 'checks': checks,
              'openssl_cert2_verified': True, 'tampered_inputs_rejected': ['header', 'kernel', 'signature'],
              'candidate_sha256': report['candidate_sha256'], 'q10_bootloader_acceptance_tested': False,
              'device_written_by_verifier': False}
    (OUT / 'independent-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'checks'}, indent=2))


if __name__ == '__main__':
    main()
