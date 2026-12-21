from pathlib import Path
import sys,hashlib
r=Path(sys.argv[1])
def edit(f,a,b):
 p=r/f
 s=p.read_text()
 assert s.count(a)==1,(f,a)
 p.write_text(s.replace(a,b))
edit('usr/libexec/rpcd/q10','system_lab Lab11','system_lab Lab12')
edit('usr/sbin/q10-ports','json_add_array devices',"""json_add_string system_lab Lab12
json_add_object otg_diag
while IFS='=' read -r k v; do
 case "$k" in
  trip_reason) json_add_string "$k" "$v";;
  target_uv|olp_ma|cutoff_uv|trip_count|trip_uptime_s|trip_prev_uv|trip_adc_raw|trip_sample_uv|trip_ctrl|trip_stat|trip_fault|trip_irq|trip_vbat_uv|trip_ntc_mc|trip_tj_decic|trip_refresh_err)
   case "$v" in ''|-9999) continue;; esac
   json_add_int "$k" "$v";;
 esac
done <<OTG_DATA
$otg
OTG_DATA
json_close_object
json_add_array devices""")
v=Path('www/luci-static/resources/view')
o=v/'q10/overview.js'
a=v/'q10/about.js'
p=v/'status/include/29_ports.js'
edit(a,'P20-Lab11','P20-Lab12')
edit(a,"q.panel('本版更新',","""q.panel('本版更新',[E('div',{},'主机模式试用 5.20 V 输出和 1.1 A 过载保护档。读到 5.25 V 即停供。USB 诊断会保留本次开机最近一次故障的电压、温度和寄存器读数。')]),
  q.panel('Lab11 更新',""")
edit(o,'Q10-USB-Lab11-','Q10-USB-Lab12-')
edit(o,'主机模式下可直插低功耗 USB 网卡。','主机模式试验参数为 5.20 V、1.1 A 过载保护档。达到 5.25 V 时停供。拔下网卡后仍可导出最近一次故障，重启后清除。')
for f in (o,p):
 line=next(l for l in (r/f).read_text().splitlines() if 'OTG 反向供电' in l)
 states=line[line.index("({'waiting'"):line.index('}[r.otg_state]')+1]
 states=states.replace("({'waiting'","{'adc-error':'VBUS 采样失败','vbus-high':'输出电压过高','vbus-low':'输出电压过低','boost-overload':'芯片报告过载','boost-mid-ov':'VMID 过压','boost-bat-uv':'电池欠压','charger-fault':'充电芯片故障','thermal-regulation':'触发热调节','boost-off':'升压使能已关闭','telemetry-error':'电池采样失败','waiting'")
 line2=line[:line.index("({'waiting'")]+"(otgNames"+line[line.index('[r.otg_state]'):]
 trip="""   var trip=r.otg_diag||{};
   if(trip.trip_reason){
    var desc=(otgNames[trip.trip_reason]||trip.trip_reason)+' · 开机后 '+trip.trip_uptime_s+' 秒';
    if(trip.trip_sample_uv>=0)desc+=' · 采样 '+(trip.trip_sample_uv/1e6).toFixed(3)+' V';
    else if(trip.trip_adc_raw<0)desc+=' · ADC 错误 '+trip.trip_adc_raw;
    if(trip.trip_prev_uv>0)desc+=' · 上次有效值 '+(trip.trip_prev_uv/1e6).toFixed(3)+' V';
    """+("lines.push('最近一次 OTG 故障 · '+desc);" if f==o else "row('最近一次 OTG 故障',desc);")+"""
   }"""
 edit(f,line,"   var otgNames="+states+";\n"+line2+"\n"+trip)
for f in ['q10_power.ko','host/mtu3.ko']:
 sums=Path('lib/q10/SHA256SUMS')
 old=next(l for l in (r/sums).read_text().splitlines() if l.endswith('  '+f))
 edit(sums,old,hashlib.sha256((r/'lib/q10'/f).read_bytes()).hexdigest()+'  '+f)
