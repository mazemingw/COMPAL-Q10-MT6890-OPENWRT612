from pathlib import Path
import sys,hashlib
r=Path(sys.argv[1])
def edit(f,a,b):
 p=r/f
 s=p.read_text()
 assert s.count(a)==1,(f,a)
 p.write_text(s.replace(a,b))
edit('usr/libexec/rpcd/q10','system_lab Lab11','system_lab Lab15')
edit('usr/sbin/q10-ports','json_add_array devices',"""json_add_string system_lab Lab15
json_add_object otg_diag
while IFS='=' read -r k v; do
 case "$k" in
  trip_reason) json_add_string "$k" "$v";;
  lbp_mv|last_adc_ch|last_adc_ctl|last_adc_errno|pin_available|gpio41|trip_early_ctrl|trip_gpio41|target_uv|olp_ma|cutoff_uv|trip_count|trip_uptime_s|trip_prev_uv|trip_adc_raw|trip_sample_uv|trip_ctrl|trip_stat|trip_fault|trip_irq|trip_vbat_uv|trip_ntc_mc|trip_tj_decic|trip_refresh_err)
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
edit(a,'P20-Lab11','P20-Lab15')
edit(a,"q.panel('本版更新',","""q.panel('本版更新',[E('div',{},'USB 诊断新增升压启动时的控制寄存器读数，可区分电池欠压、过载和内部过压。通话页自动准备语音，来电全屏显示。主机模式调整采样时序，硬件欠压档最低 3.2 V，沿用 5.05 V 输出目标和 0.7 A 过载保护档。')]),
  q.panel('Lab11 更新',""")
edit(o,'Q10-USB-Lab11-','Q10-USB-Lab15-')
edit(o,'主机模式下可直插低功耗 USB 网卡。','主机模式不协商 9 V 快充。OTG 目标为 5.05 V、0.7 A 过载保护档。电池达到 3.70 V 才允许启动，低于 3.50 V 或输出达到 5.25 V 时停供。拔下网卡后仍可导出最近一次故障，重启后清除。')
for f in (o,p):
 line=next(l for l in (r/f).read_text().splitlines() if 'OTG 反向供电' in l)
 states=line[line.index("({'waiting'"):line.index('}[r.otg_state]')+1]
 states=states.replace("({'waiting'","{'battery-low-start':'电池电压不足 3.70 V，未启动','battery-low-run':'电池电压低于 3.50 V，已停止','gpio-missing':'未获取 GPIO41，请核对 Lab15 启动镜像','gpio-not-low':'GPIO41 低电平确认失败','gpio-not-high':'GPIO41 高电平确认失败','pin-mode-lost':'硬件控制位已清除','adc-error':'VBUS 采样失败','vbus-high':'输出电压过高','vbus-low':'输出电压过低','boost-overload':'芯片报告过载','boost-mid-ov':'VMID 过压','boost-bat-uv':'电池欠压，请先拔下网卡并充电','charger-fault':'充电芯片故障','thermal-regulation':'触发热调节','boost-off':'升压使能已关闭','telemetry-error':'电池采样失败','waiting'")
 line2=line[:line.index("({'waiting'")]+"(otgNames"+line[line.index('[r.otg_state]'):]
 trip="""   var trip=r.otg_diag||{};
   if(r.mode==='host' && trip.pin_available!=null){
    var pin=!trip.pin_available?'不可用，请核对启动镜像':trip.gpio41===1?'高电平':trip.gpio41===0?'低电平':'读取失败';
    """+("lines.push('GPIO41 · '+pin);" if f==o else "row('GPIO41',pin);")+"""
   }
   if(trip.last_adc_errno<0){
    var adcMsg='通道 '+trip.last_adc_ch+' · 错误 '+trip.last_adc_errno+' · 控制寄存器 '+trip.last_adc_ctl;
    """+("lines.push('最近一次采样失败 · '+adcMsg);" if f==o else "row('最近一次采样失败',adcMsg);")+"""
   }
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

dial=r/v/'q10/dial.js'
assert hashlib.sha256(dial.read_bytes()).hexdigest()=='01560d5d0152590cbcdfec8a251cf4ac487a1b5910707a5dd1429cd643dbc33f'
dial.write_bytes(Path(__file__).with_name('dial.js').read_bytes())
rpc='usr/libexec/rpcd/q10'
edit(rpc,'"call_status":{}','"call_status":{"mode":"String"}')
edit(rpc,'call_status) exec lua /usr/lib/q10/q10-call.lua status;;',"""call_status)
  mode=''
  read -r request
  if json_load "$request";then json_get_var mode mode;fi
  exec lua /usr/lib/q10/q10-call.lua status "$mode";;""")
call='usr/lib/q10/q10-call.lua'
edit(call,"function S.status()\n local current=dofile('/usr/lib/q10/q10-call-state.lua').read()", """function S.status()
 local mode=arg[2]
 local current=mode=='radio' and {} or dofile('/usr/lib/q10/q10-call-state.lua').read()
 if mode=='quick' then return current end""")
for var in ('ims','sample'):
 edit(call,"local "+var+"=run('timeout 20 '","local "+var+"=run('Q10_MIPC_TIMEOUT=3 timeout 4 '")
edit('usr/lib/q10/q10-call-state.lua','then result.ringing=true end','then result.ringing=true;result.incoming_number=num or result.incoming_number end')
edit(rpc,'json_add_string modem "$modem";',"""json_add_string modem "$modem"
  case "$modem" in
   md1:5*)
    sig=$(dmesg | awk '
     /nr_slm_rpt_hndlr[.]c:8013/ {print "nr_slm_rpt_hndlr"}
     /ccismcore_ccci[.]c:2031/ {print "ccismcore_ccci"}
     /ccci1.fsm.filename = / {f=$NF; seen=NR}
     /ccci1.fsm.line = / {
      if (NR-seen<=8 && f ~ /nr_slm_rpt_hndlr[.]c$/ && $NF==8013) print "nr_slm_rpt_hndlr"
      if (NR-seen<=8 && f ~ /ccismcore_ccci[.]c$/ && $NF==2031) print "ccismcore_ccci"
      f=""
     }')
    case "$sig" in *nr_slm_rpt_hndlr*) json_add_boolean md_nr_assert 1;; esac
    case "$sig" in *ccismcore_ccci*) json_add_boolean md_ccci_assert 1;; esac
    ;;
  esac
  """)
edit(o,"   setEnabled(s.data_enabled);","""   if(/^md1:5(?:\\D|$)/.test(s.modem||'')){
    s.modem+=' · 基带异常'+(s.md_nr_assert?' · 日志出现 NR SLM 8013':'')+(s.md_ccci_assert?' · 日志出现 CCCI 2031':'')+'。请在重启前导出内核和系统日志。';
   }
   setEnabled(s.data_enabled);""")

# Remove Lab9 negotiation service and avoid claiming 9 V on this image.
legacy=r/'usr/sbin/q10-charge'
assert hashlib.sha256(legacy.read_bytes()).hexdigest()=='e70431accbbe6bd98d764d7a3da017daa6b19e91274e0348afd194deaab1da18'
legacy.write_bytes(Path(__file__).with_name('q10-charge').read_bytes())
radio='usr/lib/q10/q10-radio.lua'
s=(r/radio).read_text()
edit(radio,s[s.index('local function fastcharge(r)'):s.index('function M.power()')],"""local function fastcharge(r)
 if r.ref_fault==1 then return '参考版配置异常，请检查输入和采样，拔线后重试' end
 if r.ref_active==1 then return '参考版供电 · 未主动请求 9 V' end
 if not r.vbus_uv or r.vbus_uv<4000000 then return '未检测到外部供电' end
 return '原输入配置 · 等待确认 5 V 专用充电口'
end
""")
bat=v/'status/include/16_q10_battery.js'
edit(bat," if(!r.available){",""" if(r.ref_active===1||r.ref_fault===1||r.vbus_uv>4000000){
  row('RT9467',r.fastcharge_note||'读取中');
  if(r.iin_sel!=null)row('输入限流',(['3.25 A 档','端口检测','IAICR','取最低值'][r.iin_sel]||'未知')+' · ILIM '+(r.ilim_en?'开':'关')+' · 电感过流'+(r.ocp_high?'高档':'常规档'));
  if(r.te_en!=null)row('充电终止',(r.te_en?'开启':'关闭')+' · 快充计时档 '+(4+2*r.wt_fc)+' h');
  if(r.sys_uv||r.mivr_active)row('供电告警',r.sys_uv?'系统电压偏低':'输入电压受限');
  if(r.ref_active===1&&r.ref_te===0)row('电池检测','电池侧电流过低，无法确认是否装有电池');
 }
 if(!r.available){""")
edit(bat," row('快充状态',r.fastcharge_note||'等待检测');"," if(!(r.ref_active===1||r.ref_fault===1||r.vbus_uv>4000000))row('快充状态',r.fastcharge_note||'等待检测');")
edit(a,'通话页自动准备语音','充电改为参考内核的 5 V 专用充电口策略，不主动请求 9 V。通话页自动准备语音')
