"""Patch a private build copy of NXP mwifiex and select only PCIe 9098."""
from pathlib import Path
import shutil, re, sys
ROOT = Path(__file__).resolve().parents[2]
driver, kernel = map(Path, sys.argv[1:])

relative = 'mlinux/moal_sta_cfg80211.c'
original = (driver / relative).read_text()
old = '#if CFG80211_VERSION_CODE >= KERNEL_VERSION(6, 13, 0)'
new = '#if defined(Q10_CFG80211_MONITOR_NETDEV) || (CFG80211_VERSION_CODE >= KERNEL_VERSION(6, 13, 0))'
assert original.count(old) == 2, 'Pinned NXP callback guards changed; review before adapting'
modified = original.replace(old, new)
(driver / relative).write_text(modified)
pci_relative = 'mlinux/moal_pcie.c'
pci_original = (driver / pci_relative).read_text()
pci_marker = '};\n/* moal interface ops */'
assert pci_original.count(pci_marker) == 1
pci_modified = pci_original.replace(pci_marker, '};\nMODULE_DEVICE_TABLE(pci, wlan_ids);\n/* moal interface ops */')
(driver / pci_relative).write_text(pci_modified)
for relative in ['mlan/mlan_decl.h','mlan/mlan_uap_txrx.c','mlinux/moal_uap_cfg80211.c']:
 s=(driver/relative).read_text()
 if relative.endswith('mlan_decl.h'):
  marker='typedef struct _sta_stats {';assert marker in s
  s=s.replace(marker,marker+'\n\tt_u8 q10_rx_rate, q10_rx_info, q10_rx_ext, q10_rx_valid;')
 elif relative.endswith('mlan_uap_txrx.c'):
  marker='sta_ptr->stats.rx_packets++;';assert marker in s
  s=s.replace(marker,marker+'\n\t\t\tsta_ptr->stats.q10_rx_rate=prx_pd->rx_rate;\n\t\t\tsta_ptr->stats.q10_rx_info=prx_pd->rate_info;\n\t\t\tsta_ptr->stats.q10_rx_ext=(t_u8)(prx_pd->rx_info>>16);\n\t\t\tsta_ptr->stats.q10_rx_valid=1;')
 else:
  marker='int woal_uap_cfg80211_get_station(';assert marker in s
  s=s.replace(marker,'#include "q10_nxp_station.h"\n'+marker)
  marker='stainfo->signal = info->param.sta_list.info[i].rssi;';assert marker in s
  s=s.replace(marker,marker+'\n\t\t\tq10_fill_peer_rates(priv,mac,&info->param.sta_list.info[i].stats,stainfo);')
  marker='sinfo->signal = info->param.sta_list.info[idx].rssi;';assert marker in s
  s=s.replace(marker,marker+'\n\tq10_fill_peer_rates(priv,mac,&info->param.sta_list.info[idx].stats,sinfo);')
 (driver/relative).write_text(s)
shutil.copyfile(driver/'mlan/mlan_decl.h',driver/'mlinux/mlan_decl.h')
shutil.copyfile(ROOT/'port/product2/q10_nxp_station.h',driver/'mlinux/q10_nxp_station.h')
header = (kernel / 'include/net/cfg80211.h').read_text()
match = re.search(r'int\s*\(\*set_monitor_channel\)\s*\((.*?)\);', header, re.S)
assert match, 'cfg80211 callback declaration not found'
signature = ' '.join(match[1].split())
has_netdev = 'struct net_device' in signature
flag = 'KCFLAGS=-DQ10_CFG80211_MONITOR_NETDEV=1' if has_netdev else 'KCFLAGS='
print(flag)
s=(driver/'Makefile').read_text().partition('# Debug Option')[0]
names=re.findall(r'^(CONFIG_(?:SD|USB|PCIE)[A-Z0-9]+)=[yn]',s,re.M)
assert 'CONFIG_PCIE9098' in names
for name in names:
    print(name+'='+('y' if name=='CONFIG_PCIE9098' else 'n'))
