"""Check the cross-compiled NXP modules without installing or loading them."""
from pathlib import Path
import hashlib
import json
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/wifi-api'
checks = []


def require(condition, label):
    assert condition, label
    checks.append(label)


require((OUT / 'build-exit-code').read_text().strip() == '0', 'Build and modpost exited successfully')
for line in (OUT / 'SHA256SUMS').read_text().splitlines():
    expected, name = line.split()
    require(hashlib.sha256((OUT / name).read_bytes()).hexdigest() == expected, 'Build-host hash: ' + name)
for name in ['mlan', 'moal']:
    elf = (OUT / (name + '.ko')).read_bytes()
    require(elf[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', elf, 18)[0] == 183,
            name + ': little-endian ARM64 ELF64 module')
    info = (OUT / (name + '.modinfo')).read_text()
    require('6.12.118-q10-wifi-api' in info, name + ': correct kernel vermagic')
info = (OUT / 'moal.modinfo').read_text()
for ident in ['2B43', '2B44']:
    require('pci:v00001B4Bd0000' + ident in info, 'PCI alias: 1b4b:' + ident.lower())
require('mlan' in re.search(r'depends:\s*(.*)', info)[1], 'moal declares dependency on mlan')
compat = json.loads((OUT / 'compat.json').read_text())
require(compat['has_net_device_argument'] and compat['patched_guard_count'] == 2,
        'Both callback guards adapt to the real 6.12.118 header signature')
require(compat['pci_device_table_export_added'], 'PCI module table export is present')
args = set((OUT / 'driver-make.args').read_text().splitlines())
require('CONFIG_PCIE9098=y' in args and 'CONFIG_IMX_SUPPORT=n' in args, '9098 PCIe enabled without i.MX platform hooks')
require('CONFIG_MFG_CMD_SUPPORT=n' in args, 'Manufacturing command support disabled')
require(all(line.endswith('=n') for line in args if line.startswith(('CONFIG_SD', 'CONFIG_USB'))),
        'Other SDIO/USB chip families disabled')
result = {'checks_passed': len(checks), 'checks': checks, 'modules_compiled': True, 'modules_loaded': False,
          'q10_hardware_tested': False, 'target_kernel': '6.12.118-q10-wifi-api',
          'warning_limit': 'Two unused PCIe suspend/resume functions with PM disabled; no warning suppression used',
          'sha256': {name: hashlib.sha256((OUT / name).read_bytes()).hexdigest() for name in ['mlan.ko', 'moal.ko', 'config']}}
(OUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
