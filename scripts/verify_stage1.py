"""Check the compiled ARM64 Image and Q10 DTS against the original hardware data."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
from fdt import read_fdt

ROOT = Path(__file__).resolve().parents[1]
stock, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
candidate, _ = read_fdt((ROOT / 'out/mt6890-q10.dtb').read_bytes())
checks = []


def require(condition, description):
    assert condition, description
    checks.append(description)


def props_match(old, new, keys):
    for key in keys:
        require(stock[old].get(key) == candidate[new].get(key), f'{new}: {key} matches Q10')


def clock_refs(tree, path):
    lookup = {p.get('phandle'): p for p in tree.values() if 'phandle' in p}
    data = tree[path]['clocks']
    pos, result = 0, []
    while pos < len(data):
        provider = lookup[data[pos:pos + 4]]
        count = int.from_bytes(provider['#clock-cells'], 'big')
        pos += 4
        # Compare provider hardware address, not generated phandle numbers.
        result.append((provider.get('reg'), provider.get('clock-frequency'), data[pos:pos + 4 * count]))
        pos += 4 * count
    return result


for old, new in [('/cpus/cpu@0', '/cpus/cpu@0'), ('/cpus/cpu@001', '/cpus/cpu@100'),
                 ('/cpus/cpu@002', '/cpus/cpu@200'), ('/cpus/cpu@003', '/cpus/cpu@300')]:
    props_match(old, new, ['compatible', 'reg', 'enable-method', 'clock-frequency'])
props_match('/interrupt-controller', '/interrupt-controller@c000000', ['compatible', 'reg', 'interrupts', '#interrupt-cells'])
props_match('/timer', '/timer', ['compatible', 'interrupts', 'clock-frequency'])
props_match('/serial@11002000', '/serial@11002000', ['compatible', 'reg', 'interrupts', 'clock-names'])
props_match('/pinctrl@10005000', '/pinctrl@10005000', ['compatible', 'reg', 'reg-names', 'interrupts'])
props_match('/memory', '/memory@40000000', ['reg', 'device_type'])
for path in stock:
    if path.startswith('/reserved-memory/'):
        props_match(path, path, [k for k in stock[path] if k != 'phandle'])
    if path.startswith('/pinctrl@10005000/nandcdefault/'):
        props_match(path, path, list(stock[path]))
props_match('/nfi@11005000', '/nfi@11005000', ['compatible', 'reg', 'interrupts', 'clock-names'])
for path in ['/serial@11002000', '/nfi@11005000']:
    require(clock_refs(stock, path) == clock_refs(candidate, path), path + ': resolved clocks match Q10')
require(candidate['/nfi@11005000']['status'] == b'disabled\0', 'NAND remains disabled')
require(not any(p.startswith(('/soc/ethernet', '/mmc@', '/gpio_leds', '/gpio_keys', '/pcie@')) for p in candidate),
        'No Telstra board peripherals were imported')

image = (ROOT / 'out/Image').read_bytes()
require(image[56:60] == b'ARM\x64', 'ARM64 Image magic')
text_offset, image_size = struct.unpack_from('<QQ', image, 8)
require(0 < image_size <= 0x2800000, 'Image fits below current Q10 pstore reservation at 0x42880000 (compile size check)')
require(64 <= len(image) <= image_size, 'Image memory footprint includes the file and zero-filled BSS')
for line in (ROOT / 'out/SHA256SUMS').read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    require(hashlib.sha256((ROOT / 'out' / name.strip()).read_bytes()).hexdigest() == expected,
            'Transferred artifact matches build-host SHA256: ' + name.strip())
config = (ROOT / 'out/config').read_text()
for line in (ROOT / 'port/q10-compile.config').read_text().splitlines():
    if line.startswith(('CONFIG_', '# CONFIG_')):
        require(line in config.splitlines(), 'Final config: ' + line)
dtc = ROOT / 'tools/ucrt64/bin/dtc.exe'
r = subprocess.run([str(dtc), '-I', 'dtb', '-O', 'dts', '-o', str(ROOT / 'out/mt6890-q10.compiled.dts'),
                    str(ROOT / 'out/mt6890-q10.dtb')], capture_output=True)
require(r.returncode == 0 and not r.stderr, 'Compiled Q10 DTB decompiles without dtc warnings')
result = {'checks_passed': len(checks), 'checks': checks, 'image_text_offset': hex(text_offset),
          'image_size': image_size, 'image_file_size': len(image), 'dtb_size': (ROOT / 'out/mt6890-q10.dtb').stat().st_size,
          'hardware_boot_tested': False, 'boot_image_packed': False,
          'sha256': {name: hashlib.sha256((ROOT / 'out' / name).read_bytes()).hexdigest()
                     for name in ['Image', 'mt6890-q10.dtb', 'config']}}
(ROOT / 'out/verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'checks'}, indent=2))
