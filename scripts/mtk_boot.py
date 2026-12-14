"""Q10 Android v2 / MediaTek certificate format helpers. No device access."""
from pathlib import Path
import hashlib
import struct
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def align(value, multiple):
    return (value + multiple - 1) // multiple * multiple


def der(data, offset=0):
    tag, length = data[offset:offset + 2]
    header = 2
    if length & 128:
        count = length & 127
        assert 0 < count <= 4
        length = int.from_bytes(data[offset + 2:offset + 2 + count], 'big')
        header += count
    start, end = offset + header, offset + header + length
    assert end <= len(data)
    node = {'tag': tag, 'value': data[start:end], 'encoded': data[offset:end], 'end': end, 'children': []}
    if tag & 32:
        while start < end:
            child = der(data, start)
            node['children'].append(child)
            start = child['end']
        assert start == end
    return node


def certificate(blob):
    root = der(blob)
    assert root['end'] == len(blob) and root['tag'] == 0x30
    tbs, algorithm, signature = root['children']
    assert signature['tag'] == 3 and signature['value'][0] == 0
    keys, values = [], {}
    for i, node in enumerate(tbs['children']):
        if node['tag'] == 0x30:
            try:
                keys.append(serialization.load_der_public_key(node['encoded']))
            except ValueError:
                pass
        if node['tag'] == 6 and i + 1 < len(tbs['children']):
            value = tbs['children'][i + 1]
            if value['tag'] == 3:
                assert value['value'][0] == 0
                values[node['value'].hex()] = value['value'][1:]
    return {'tbs': tbs['encoded'], 'signature': signature['value'][1:], 'keys': keys, 'values': values}


def mkimage(data, offset):
    assert data[offset:offset + 4] == bytes.fromhex('88168858')
    size = struct.unpack_from('<I', data, offset + 4)[0]
    header = struct.unpack_from('<I', data, offset + 52)[0]
    assert header == 512 and offset + header + size <= len(data)
    name = data[offset + 8:offset + 40].split(b'\0')[0].decode('ascii')
    return {'name': name, 'offset': offset, 'end': offset + header + size,
            'header': data[offset:offset + header], 'payload': data[offset + header:offset + header + size]}


def verify_pair(one, two):
    c1, c2 = certificate(one), certificate(two)
    assert len(c1['keys']) == 2 and len(c2['keys']) == 1
    root, image = c1['keys']
    assert image.public_numbers() == c2['keys'][0].public_numbers()
    pss = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)
    root.verify(c1['signature'], c1['tbs'], pss, hashes.SHA256())
    image.verify(c2['signature'], c2['tbs'], pss, hashes.SHA256())
    fingerprints = {}
    for label, key in [('root', root), ('image', image)]:
        spki = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        fingerprints[label] = {'spki_sha256': sha(spki), 'bits': key.key_size,
                               'modulus_prefix': hex(key.public_numbers().n)[2:34],
                               'exponent': key.public_numbers().e}
    return c2, {'root_signature_valid_with_embedded_key': True,
                'image_signature_valid_with_delegated_key': True, 'rsa_pss_sha256_salt_bytes': 32,
                'keys': fingerprints, 'cert1_sha256': sha(one)}


def hash_matches(cert, candidates):
    # MediaTek extended certificate OIDs: content hash (.2.1), header hash (.2.4).
    content = cert['values']['60867693160201']
    header = cert['values']['60867693160204']
    matches = {label: sha(blob) for label, blob in candidates.items() if hashlib.sha256(blob).digest() == content}
    assert matches, 'Content hash scope did not match the input data'
    return header, matches


def audit_boot_data(data, source):
    assert data[:8] == b'ANDROID!'
    ks, ka, rs, ra, ss, sa, ta, page, version, osv = struct.unpack_from('<10I', data, 8)
    assert version == 2 and page == 2048 and not rs and not ss
    dt_size, dt_address = struct.unpack_from('<IQ', data, 1648)
    dt_start = page + align(ks, page)
    end = dt_start + align(dt_size, page)
    one = mkimage(data, end)
    two = mkimage(data, align(one['end'], 16))
    assert one['name'] == 'cert1' and two['name'] == 'cert2'
    cert, result = verify_pair(one['payload'], two['payload'])
    header_hash, scopes = hash_matches(cert, {'boot_body_after_header_with_padding': data[page:end]})
    assert header_hash == hashlib.sha256(data[:page]).digest()
    identity = hashlib.sha1()
    for blob in [data[page:page + ks], b'', b'', b'', data[dt_start:dt_start + dt_size]]:
        identity.update(blob); identity.update(struct.pack('<I', len(blob)))
    assert identity.digest() == data[576:596]
    result.update(source=source, file_sha256=sha(data), android_header_version=version,
                  page_size=page, kernel_load_address=hex(ka), dtb_load_address=hex(dt_address),
                  cert1_offset=hex(end), cert2_offset=hex(two['offset']),
                  header_hash_valid=True, content_hash_scope=scopes, mkbootimg_id_valid=True)
    return result


def audit_boot(path):
    return audit_boot_data(path.read_bytes(), str(path.relative_to(ROOT.parent)))
