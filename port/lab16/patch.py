from pathlib import Path
import sys,hashlib
r=Path(sys.argv[1])
def edit(f,a,b):
 p=r/f
 s=p.read_text()
 assert s.count(a)==1,(f,a)
 p.write_text(s.replace(a,b))
edit('usr/libexec/rpcd/q10','system_lab Lab11','system_lab Lab16')
edit('usr/sbin/q10-ports','json_add_array devices',"""json_add_string system_lab Lab16
json_add_object otg_diag
while IFS='=' read -r k v; do
 case "$k" in
  trip_reason) json_add_string "$k" "$v";;
  trip_prior_ch|trip_prior_raw|trip_vbus_polls|trip_post_irq|trip_post_fault|lbp_mv|last_adc_ch|last_adc_ctl|last_adc_errno|pin_available|gpio41|trip_early_ctrl|trip_gpio41|target_uv|olp_ma|cutoff_uv|trip_count|trip_uptime_s|trip_prev_uv|trip_adc_raw|trip_sample_uv|trip_ctrl|trip_stat|trip_fault|trip_irq|trip_vbat_uv|trip_ntc_mc|trip_tj_decic|trip_refresh_err)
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
edit(a,'P20-Lab11','P20-Lab16')
edit(a,"q.panel('本版更新',","""q.panel('本版更新',[E('div',{},'电池充电条件满足时自动尝试 9 V，实测快充后电池图标变紫。供电详情移至系统 → 供电管理。基带与USB 支持保存模式后立即重启。优化 OTG 采样并补充掉线诊断。')]),
  q.panel('Lab11 更新',""")
for f in (p,):
 line=next(l for l in (r/f).read_text().splitlines() if 'OTG 反向供电' in l)
 states=line[line.index("({'waiting'"):line.index('}[r.otg_state]')+1]
 states=states.replace("({'waiting'","{'battery-low-start':'电池电压不足 3.70 V，未启动','battery-low-run':'电池电压低于 3.50 V，已停止','gpio-missing':'未获取 GPIO41，请核对 Lab16 启动镜像','gpio-not-low':'GPIO41 低电平确认失败','gpio-not-high':'GPIO41 高电平确认失败','pin-mode-lost':'硬件控制位已清除','adc-error':'VBUS 采样失败','vbus-high':'输出电压过高','vbus-low':'输出电压过低','boost-overload':'芯片报告过载','boost-mid-ov':'VMID 过压','boost-bat-uv':'电池欠压，请先拔下网卡并充电','charger-fault':'充电芯片故障','thermal-regulation':'触发热调节','boost-off':'升压使能已关闭','telemetry-error':'电池采样失败','waiting'")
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
# Remove Lab9 negotiation service and avoid claiming 9 V on this image.
legacy=r/'usr/sbin/q10-charge'
assert hashlib.sha256(legacy.read_bytes()).hexdigest()=='e70431accbbe6bd98d764d7a3da017daa6b19e91274e0348afd194deaab1da18'
legacy.write_bytes(Path(__file__).with_name('q10-charge').read_bytes())
radio='usr/lib/q10/q10-radio.lua'
s=(r/radio).read_text()
edit(radio,s[s.index('local function fastcharge(r)'):s.index('function M.power()')],"""local function fastcharge(r)
 if not r.vbus_uv then return '等待有效采样' end
 if r.vbus_uv<4000000 then return '未检测到外部供电' end
 if r.fastcharging then return '9 V 快充 · 已实测' end
 if r.ref_fault==1 then return '供电检测异常，请拔线后检查' end
 if r.fast_pending==1 then return '正在确认充电口和输入电压' end
 if r.bypass==1 or r.verifying==1 then return '充电策略暂停' end
 if r.status==4 then return '电池已充满' end
 if r.adc_error~=0 then return '电源采样无效' end
 if r.battery_charging_confirmed~=1 then return r.ref_active==1 and '参考版 5 V 供电 · 未确认电池充电' or '未确认电池充电，保持普通供电' end
 if not r.ntc_mc or r.ntc_mc<10000 or r.ntc_mc>40000 or not r.charger_junction_decic or r.charger_junction_decic<0 or r.charger_junction_decic>700 then return '温度未满足快充条件' end
 if r.vbat_uv<3300000 or r.vbat_uv>4250000 then return '电池电压未满足快充条件' end
 local log=trim(read('/tmp/q10/charge-state'))
 if log:find('disabled or host',1,true) then return 'USB 主机模式或快充已关闭' end
 if log:find('retry budget',1,true) then return '未确认 9 V，保持普通充电' end
 if log:find('skip attached',1,true) then return 'USB 数据接口忙' end
 return r.ref_active==1 and '参考版 5 V 供电 · 等待快充' or '等待专用充电口确认'
end
""")
edit(radio,' r.fastcharge_note=fastcharge(r)',""" r.fastcharging=r.available and r.charging and r.fast_verified==1 and r.battery_charging_confirmed==1 and r.adc_error==0 and r.bypass==0 and r.vbus_uv>=8100000 and r.vbus_uv<=9900000
 r.fastcharge_note=fastcharge(r)""")
edit('usr/lib/q10/q10-phone.lua','charging=power.charging,','charging=power.charging,fastcharging=power.fastcharging,')
edit('usr/share/luci/menu.d/luci-app-q10.json','Q10 基带状态','基带与USB')
src=Path(__file__).resolve().parent
for name in [o,v/'q10/power.js',v.parent/'q10-phone-header.js',v/'status/include/16_q10_battery.js']:
 (r/name).write_bytes((src/name.name).read_bytes())
# Exclude the obsolete menu, view and static bundle only from this build tree.
import shutil
assert r.name=='root' and r.parent.name.startswith('build.') and r.parent.parent.name=='lab16'
for name in [Path('usr/share/luci/menu.d/luci-app-q10-air6.json'),v/'q10/air6.js',v.parent/'air6']:
 f=r/name
 assert f.resolve().is_relative_to(r.resolve()) and not f.is_symlink()
 if f.is_dir():shutil.rmtree(f)
 else:f.unlink()
