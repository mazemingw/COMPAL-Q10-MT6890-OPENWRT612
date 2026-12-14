"""Add Q10 sensor bindings and AP peer-rate reporting to the new build tree."""
from pathlib import Path
import sys,shutil
R=Path(__file__).resolve().parents[1];K=Path(sys.argv[1]);N=R/'build/product2/nxp-mwifiex'
p=K/'drivers/i2c/busses/i2c-mt65xx.c';s=p.read_text()
marker='static const struct of_device_id mtk_i2c_of_match[] = {'
profile='''static const struct mtk_i2c_compatible q10_mt6890_compat = {
 .regs=mt_i2c_regs_v2,.auto_restart=1,.aux_len_reg=1,.timing_adjust=1,
 .dma_sync=1,.ltiming_adjust=1,.max_dma_support=36,
};
'''
if 'q10_mt6890_compat' not in s:s=s.replace(marker,profile+marker+'\n\t{ .compatible="compal,mt6890-i2c", .data=&q10_mt6890_compat },');p.write_text(s)
for relative in ['mlan/mlan_decl.h','mlan/mlan_uap_txrx.c','mlinux/moal_uap_cfg80211.c']:
 s=(R/'reference/nxp-mwifiex'/relative).read_text()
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
 (N/relative).write_text(s)
shutil.copyfile(N/'mlan/mlan_decl.h',N/'mlinux/mlan_decl.h')
shutil.copyfile(R/'port/product2/q10_nxp_station.h',N/'mlinux/q10_nxp_station.h')
print('Q10_PRODUCT2_KERNEL_PREPARED')
