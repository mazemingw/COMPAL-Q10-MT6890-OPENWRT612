"""Extract Android v2 boot DTBs and compare stock, boot slots and live trees."""
from pathlib import Path
import gzip
import hashlib
import json
import struct
import subprocess
import tarfile
from fdt import read_fdt, printable, diff

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'device-tree'
OUT.mkdir(exist_ok=True)
DTC = ROOT / 'tools/ucrt64/bin/dtc.exe'


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def process(name, data):
    nodes, meta = read_fdt(data)
    (OUT / (name + '.dtb')).write_bytes(data)
    meta.update(sha256=hashlib.sha256(data).hexdigest(), nodes=len(nodes), properties=sum(map(len, nodes.values())))
    save_json(OUT / (name + '.json'), {p: {k: printable(v) for k, v in props.items()} for p, props in nodes.items()})
    logs = []
    for command in ([str(DTC), '-I', 'dtb', '-O', 'dts', '-o', str(OUT / (name + '.dts')), str(OUT / (name + '.dtb'))],
                    [str(DTC), '-I', 'dts', '-O', 'dtb', '-o', str(OUT / (name + '.roundtrip.dtb')), str(OUT / (name + '.dts'))]):
        r = subprocess.run(command, capture_output=True)
        logs.append(r.stderr)
        assert r.returncode == 0, r.stderr.decode(errors='replace')
    round_nodes, round_meta = read_fdt((OUT / (name + '.roundtrip.dtb')).read_bytes())
    assert round_nodes == nodes and round_meta['reservations'] == meta['reservations']
    meta['dtc_roundtrip_properties_equal'] = True
    (OUT / (name + '.dtc.log')).write_bytes(b'\n'.join(logs))
    save_json(OUT / (name + '.metadata.json'), meta)
    print(name, len(data), 'nodes', len(nodes), 'roundtrip OK')
    return nodes


def boot(name, path):
    data = path.read_bytes()
    assert data[:8] == b'ANDROID!'
    ks, ka, rs, ra, ss, sa, ta, pg, hv, osver = struct.unpack_from('<10I', data, 8)
    assert hv == 2 and pg == 2048 and rs == 0 and ss == 0
    dt_size, dt_addr = struct.unpack_from('<IQ', data, 1648)
    dt_start = pg + (ks + pg - 1) // pg * pg
    table = data[dt_start:dt_start + dt_size]
    magic, total, hsize, esize, count, eoff, pagesize, version = struct.unpack_from('>8I', table)
    assert magic == 0xd7b7ab1e and total == len(table) and hsize == 32 and esize == 32
    meta = {'source': str(path.relative_to(ROOT.parent)), 'file_size': len(data), 'file_sha256': hashlib.sha256(data).hexdigest(),
            'android_version': hv, 'page_size': pg, 'kernel_size': ks, 'kernel_address': hex(ka),
            'dt_table_offset': hex(dt_start), 'dt_table_size': dt_size, 'dtb_address': hex(dt_addr),
            'dt_count': count, 'entries': []}
    (OUT / (name + '.kernel.gz')).write_bytes(data[pg:pg + ks])
    kernel = gzip.decompress(data[pg:pg + ks])
    (OUT / (name + '.Image')).write_bytes(kernel)
    meta['uncompressed_kernel_size'] = len(kernel)
    nodes = None
    for index in range(count):
        fields = struct.unpack_from('>8I', table, eoff + index * esize)
        size, offset = fields[:2]
        blob = table[offset:offset + size]
        assert len(blob) == size
        meta['entries'].append({'index': index, 'file_offset': hex(dt_start + offset), 'size': size, 'id': list(fields[2:])})
        nodes = process(name if count == 1 else f'{name}-{index}', blob)
    save_json(OUT / (name + '.boot.json'), meta)
    return nodes


def main():
    stock = boot('q10-stock', ROOT.parent / 'guanfang-yuanbanbao/BM1R1A.GLO_023.040/boot-verified.img')
    a = boot('q10-boot-a', ROOT / 'evidence/live/boot_a.img')
    b = boot('q10-boot-b', ROOT / 'evidence/live/boot_b.img')
    live = process('q10-running', (ROOT / 'evidence/live/running.dtb').read_bytes())
    sysfs = {}
    with tarfile.open(ROOT / 'evidence/live/device-tree.tar') as t:
        for m in t:
            path = '/' + m.name.removeprefix('./').rstrip('/')
            if m.isdir():
                sysfs.setdefault(path, {})
            elif m.isfile():
                parent, _, key = path.rpartition('/')
                sysfs.setdefault(parent or '/', {})[key] = t.extractfile(m).read()
    sysfs.pop('/.', None)
    synthetic = {p: v.pop('name') for p, v in sysfs.items() if 'name' in v and 'name' not in live.get(p, {})}
    # Linux synthesizes this property during unflattening; compare it separately.
    assert all(v == (p.rsplit('/', 1)[-1].split('@')[0] + '\0').encode() for p, v in synthetic.items())
    save_json(OUT / 'sysfs-synthetic-names.json', {p: printable(v) for p, v in synthetic.items()})
    comparisons = {'stock-to-boot-a': diff(stock, a), 'boot-a-to-boot-b': diff(a, b),
                   'boot-a-to-running': diff(a, live), 'running-to-sysfs': diff(live, sysfs)}
    for name, changes in comparisons.items():
        save_json(OUT / (name + '.diff.json'), changes)
        print(name, len(changes), 'property differences')
    (ROOT / 'evidence/live/config-4.19.205').write_bytes(gzip.decompress((ROOT / 'evidence/live/config.gz').read_bytes()))


if __name__ == '__main__':
    main()
