"""Generate a minimal, compile-only Q10 DTS from verified Q10 hardware data."""
from pathlib import Path
import json
import struct
from fdt import read_fdt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'port'
OUT.mkdir(exist_ok=True)
nodes, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())


def value(data):
    if not data:
        return ''
    if data[0] and data.endswith(b'\0') and all(c == 0 or 32 <= c < 127 for c in data):
        return ' = ' + ', '.join(json.dumps(s) for s in data[:-1].decode().split('\0'))
    if len(data) % 4 == 0:
        return ' = <' + ' '.join(f'0x{x:x}' for x in struct.unpack('>' + 'I' * (len(data) // 4), data)) + '>'
    return ' = [' + ' '.join(f'{x:02x}' for x in data) + ']'


def emit(path, depth=1, name=None, skip=(), overrides=None, children=True):
    tabs = '\t' * depth
    lines = [tabs + (name or path.rsplit('/', 1)[-1]) + ' {']
    props = dict(nodes[path])
    props.pop('phandle', None)
    for key in skip:
        props.pop(key, None)
    for key, data in props.items():
        if overrides and key in overrides:
            lines.append(tabs + '\t' + key + ' = ' + overrides[key] + ';')
        else:
            lines.append(tabs + '\t' + key + value(data) + ';')
    if children:
        for child in nodes:
            if child.rpartition('/')[0] == path:
                lines.extend(emit(child, depth + 1))
    lines.append(tabs + '};')
    return lines


lines = ['// SPDX-License-Identifier: GPL-2.0-only',
         '/* CAT Q10: compile-only first stage; not a flashable/boot-validated DTS.',
         ' * Data: q10-stock.dtb, cross-checked with q10-running.dtb.',
         ' * Clock/pinctrl bindings: dpusta/telstra-5g-modem-2, pinned in reference.json.',
         ' * NAND remains disabled until NANDX/ECC/PMT are ported and verified.',
         ' * LK runtime reservation insertion and watchdog handling are still unverified.',
         ' */', '/dts-v1/;', '', '/ {',
         '\tmodel = "CAT Q10 (MT6890) compile baseline";',
         '\tcompatible = "mediatek,evb6890v1_64_cpe_nand", "mediatek,mt6890";',
         '\t#address-cells = <2>;', '\t#size-cells = <2>;', '\tinterrupt-parent = <&gic>;', '',
         '\taliases { serial0 = &uart0; };',
         '\tchosen {', '\t\tstdout-path = "serial0:921600n8";',
         '\t\tbootargs = "console=ttyS0,921600n1 earlycon=uart8250,mmio32,0x11002000 rdinit=/init loglevel=8 clk_ignore_unused pd_ignore_unused";',
         '\t};', '', '\tcpus {', '\t\t#address-cells = <1>;', '\t\t#size-cells = <0>;']
for p in nodes:
    if p.startswith('/cpus/cpu@'):
        reg = int.from_bytes(nodes[p]['reg'], 'big')
        lines.extend(emit(p, 2, name=f'cpu@{reg:x}', children=False,
                          skip=('operating-points-v2', 'cpu-idle-states', 'dynamic-power-coefficient', '#cooling-cells')))
lines += ['\t};', '']
lines += emit('/psci') + ['']
lines += ['\t/* LK changes /memory in the stock FDT; verify its fixup for this renamed node.',
          '\t * The default below retains stock usable range, not a guessed total RAM size. */']
lines += emit('/memory', name='memory@40000000') + ['']
lines += emit('/reserved-memory') + ['']
lines += emit('/timer', skip=('interrupt-parent',)) + ['']
lines += emit('/interrupt-controller', name='gic: interrupt-controller@c000000', overrides={'interrupt-parent': '<&gic>'}) + ['']
lines += emit('/clocks') + ['']
for path, label, compatibles in [
    ('/topckgen@10000000', 'topckgen', '"mediatek,mt6890-topckgen", "mediatek,topckgen", "syscon"'),
    ('/infracfg_ao@10001000', 'infracfg_ao', '"mediatek,mt6890-infracfg_ao", "mediatek,infracfg_ao", "syscon"'),
    ('/pericfg@10003000', 'pericfg', '"mediatek,mt6890-pericfg", "syscon"'),
    ('/apmixed@1000c000', 'apmixedsys', '"mediatek,mt6890-apmixedsys", "mediatek,apmixed", "syscon"')]:
    # Some stock clock DTs use a generic node spelling; locate the known register.
    if path not in nodes:
        address = int(path.split('@')[1], 16)
        path = next(p for p, v in nodes.items() if v.get('reg', b'')[:8] == struct.pack('>II', 0, address))
    chunk = emit(path, name=label + ': ' + path[1:], overrides={'compatible': compatibles}, children=False)
    chunk.insert(-1, '\t\t#clock-cells = <1>;')
    lines += chunk + ['']
lines += emit('/pinctrl@10005000', name='pio: pinctrl@10005000', children=False,
              overrides={'gpio-ranges': '<&pio 0 0 0xeb>', 'interrupt-parent': '<&gic>'})[:-1]
lines += ['\t\t#address-cells = <0>;']
lines += emit('/pinctrl@10005000/nandcdefault', 2, name='nand_pins: nandcdefault')
lines += ['\t};', '']
# The 26 MHz oscillator phandle in the stock UART is rewritten to a stable label.
for i, line in enumerate(lines):
    if line.strip() == 'clk26m {':
        lines[i] = line.replace('clk26m {', 'clk26m: clk26m {')
lines += emit('/serial@11002000', name='uart0: serial@11002000', skip=('dmas', 'dma-names'),
              overrides={'clocks': '<&clk26m>, <&infracfg_ao 23>'}) + ['']
chunk = emit('/nfi@11005000', name='nfi: nfi@11005000',
             overrides={'status': '"disabled"', 'pinctrl-0': '<&nand_pins>',
                        'clocks': '<&topckgen 84>, <&topckgen 33>, <&topckgen 20>, <&topckgen 16>, <&topckgen 38>, <&topckgen 7>, <&topckgen 29>, <&topckgen 15>, <&topckgen 200>, <&infracfg_ao 120>, <&infracfg_ao 118>'})
lines += ['\t/* Original NANDX v2 binding; 6.12 has no mt6880-nfc match. */'] + chunk
lines += ['};', '']
(OUT / 'mt6890-q10.dts').write_text('\n'.join(lines), encoding='utf-8', newline='\n')
print(OUT / 'mt6890-q10.dts')
