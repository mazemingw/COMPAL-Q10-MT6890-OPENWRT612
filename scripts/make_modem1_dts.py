"""Generate modem transport nodes from Q10 stock DT, retaining the proven base."""
from pathlib import Path
import json,struct
from fdt import read_fdt
ROOT=Path(__file__).resolve().parents[1]
nodes,_=read_fdt((ROOT/'device-tree/q10-stock.dtb').read_bytes())
selected=[]
compatibles={b'mediatek,mddriver',b'mediatek,dpmaif',b'mediatek,infracfg_ao_mem',
 b'mediatek,gpio_usage_mapping',b'mediatek,gpio',b'mediatek,dbgapb',
 b'mediatek,rf_clock_buffer',b'mediatek,md_attr_node',b'mediatek,md-rf'}
for name,props in nodes.items():
    comp=props.get('compatible',b'').rstrip(b'\0')
    if comp in compatibles or comp.startswith((b'mediatek,ap_ccif',b'mediatek,md_ccif',b'mediatek,md2md_')):
        selected.append(name)
assert '/mddriver' in selected and '/dpmaif@10014000' in selected
def value(data):
    if not data:return ''
    if data[0] and data.endswith(b'\0') and all(x==0 or 32<=x<127 for x in data):return ' = '+', '.join(json.dumps(s) for s in data[:-1].decode().split('\0'))
    if len(data)%4==0:return ' = <'+' '.join(f'0x{x:x}' for x in struct.unpack('>'+'I'*(len(data)//4),data))+'>'
    return ' = ['+' '.join(f'{x:02x}' for x in data)+']'
lines=['// SPDX-License-Identifier: GPL-2.0-only',
 '#include "mt6890-q10-openwrt-radio1.dts"',
 '&q10_spm_syscon { compatible = "mediatek,mt6890-scpsys", "mediatek,sleep", "syscon", "simple-mfd"; };',
 '&q10_spm { power-domain@7 { reg = <7>; #power-domain-cells = <0>; mediatek,infracfg = <&infracfg_ao>; }; };',
 '/ {']
for name in selected:
    assert name.count('/')==1,name
    lines.append('\t'+name[1:]+' {')
    for key,data in nodes[name].items():
        if key in ['phandle','linux,phandle']:continue
        if key=='clocks':
            cells=struct.unpack('>'+'I'*(len(data)//4),data)
            assert all(x==15 for x in cells[0::2]),(name,key)
            rendered=' = '+', '.join(f'<&infracfg_ao {x}>' for x in cells[1::2])
        elif key=='power-domains':
            assert name=='/mddriver' and struct.unpack('>II',data)[1]==7
            rendered=' = <&q10_spm 7>'
        elif name=='/gpio_usage_mapping' and key.startswith('GPIO_'):
            _,pin,flags=struct.unpack('>III',data);rendered=f' = <&pio {pin} {flags}>'
        elif key=='interrupt-parent':rendered=' = <&gic>'
        else:rendered=value(data)
        lines.append('\t\t'+key+rendered+';')
    lines.append('\t};')
lines.append('};')
(ROOT/'port/mt6890-q10-openwrt-modem1.dts').write_text('\n'.join(lines)+'\n')
(ROOT/'evidence/wifi-modem-plan/modem1-dt-source.json').write_text(json.dumps(dict(source='device-tree/q10-stock.dtb',nodes=selected,rebound_properties=['clocks','power-domains','GPIO_*','interrupt-parent'],ethernet_added=False),indent=2)+'\n')
print('Generated Q10 modem DT:',len(selected),'stock nodes')
