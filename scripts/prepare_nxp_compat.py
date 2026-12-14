"""Adapt the two NXP monitor callback declarations to the actual cfg80211 API."""
from pathlib import Path
import difflib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
driver, kernel, output = map(Path, sys.argv[1:4])
relative = 'mlinux/moal_sta_cfg80211.c'
original = (ROOT / 'reference/nxp-mwifiex' / relative).read_text()
old = '#if CFG80211_VERSION_CODE >= KERNEL_VERSION(6, 13, 0)'
new = '#if defined(Q10_CFG80211_MONITOR_NETDEV) || (CFG80211_VERSION_CODE >= KERNEL_VERSION(6, 13, 0))'
assert original.count(old) == 2, 'Pinned NXP callback guards changed; review before adapting'
modified = original.replace(old, new)
(driver / relative).write_text(modified)
pci_relative = 'mlinux/moal_pcie.c'
pci_original = (ROOT / 'reference/nxp-mwifiex' / pci_relative).read_text()
pci_marker = '};\n/* moal interface ops */'
assert pci_original.count(pci_marker) == 1
pci_modified = pci_original.replace(pci_marker, '};\nMODULE_DEVICE_TABLE(pci, wlan_ids);\n/* moal interface ops */')
(driver / pci_relative).write_text(pci_modified)
header = (kernel / 'include/net/cfg80211.h').read_text()
match = re.search(r'int\s*\(\*set_monitor_channel\)\s*\((.*?)\);', header, re.S)
assert match, 'cfg80211 callback declaration not found'
signature = ' '.join(match[1].split())
has_netdev = 'struct net_device' in signature
flag = 'KCFLAGS=-DQ10_CFG80211_MONITOR_NETDEV=1' if has_netdev else 'KCFLAGS='
(output / 'cfg80211-extra.arg').write_text(flag + '\n')
(output / 'compat.json').write_text(json.dumps({'callback': 'set_monitor_channel', 'kernel_signature': signature,
    'has_net_device_argument': has_netdev, 'method': 'inspect actual kernel header, not a version-number guess',
    'driver_source_commit': '84ca65c9ff935d7f2999af100a82531c22c65234', 'patched_guard_count': 2,
    'pci_device_table_export_added': True}, indent=2) + '\n')
patch = ''.join(difflib.unified_diff(original.splitlines(True), modified.splitlines(True),
                                    fromfile='a/' + relative, tofile='b/' + relative))
patch += ''.join(difflib.unified_diff(pci_original.splitlines(True), pci_modified.splitlines(True),
                                     fromfile='a/' + pci_relative, tofile='b/' + pci_relative))
(output / 'nxp-linux612-compat.patch').write_text(patch)
(output / 'nxp-cfg80211-monitor-netdev.patch').unlink(missing_ok=True)
print('NXP cfg80211 monitor callback:', signature)
