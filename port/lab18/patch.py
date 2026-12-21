from pathlib import Path
import sys,hashlib
r=Path(sys.argv[1])
def edit(f,a,b):
 p=r/f
 s=p.read_text()
 assert s.count(a)==1,(f,a)
 p.write_text(s.replace(a,b))
edit('usr/libexec/rpcd/q10','system_lab Lab11','system_lab Lab18')
edit('usr/sbin/q10-ports','json_add_array devices',"""json_add_string system_lab Lab18
json_add_object otg_diag
while IFS='=' read -r k v; do
 case "$k" in
  control) json_add_string "$k" "$v";;
  ctrl|limit|cv|lbp_mv|target_uv|olp_ma)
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
edit(a,'P20-Lab11','P20-Lab18')
edit(a,"q.panel('本版更新',","""q.panel('本版更新',[E('div',{},'电池充电条件满足时自动尝试 9 V，实测快充后电池图标变紫。供电详情移至系统 → 供电管理。基带与USB 支持保存模式后立即重启。OTG 改由 Type-C 角色控制，移除额外的采样停供和 GPIO41 控制。')]),
  q.panel('Lab11 更新',""")
line=next(l for l in (r/p).read_text().splitlines() if 'OTG 反向供电' in l)
edit(p,line,"   var otgNames={'waiting':'等待网卡','disabled':'未启用','sink':'已接电源，禁止输出','cc-error':'Type-C 检测异常','accessory':'附件模式','input-or-busy':'外部供电或充电协商中','shutdown-error':'关闭异常，请立即拔线','config-error':'配置失败','enable-error':'升压失败','i2c-error':'通信异常','role-changed':'接口状态改变','on':'升压已启用','boost-off':'升压已关闭，请拔下网卡检查'};\n   row('OTG 反向供电',otgNames[r.otg_state]||r.otg_state||'等待驱动');")
edit(p,"(r.vbus?","(+r.vbus>0?")
ports='usr/sbin/q10-ports'
for key in ['otg_latched','otg_uv','vbus']:
 line=next(l for l in (r/ports).read_text().splitlines() if l.startswith('json_add_string '+key+' '))
 edit(ports,line,('if [ "$current" != host ];then '+line+';fi') if key=='vbus' else '')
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
assert r.name=='root' and r.parent.name.startswith('build.') and r.parent.parent.name=='lab18'
for name in [Path('usr/share/luci/menu.d/luci-app-q10-air6.json'),v/'q10/air6.js',v.parent/'air6']:
 f=r/name
 assert f.resolve().is_relative_to(r.resolve()) and not f.is_symlink()
 if f.is_dir():shutil.rmtree(f)
 else:f.unlink()

# PMU sample at view refresh. The cpufreq request and PLL are not measured rates.
rate="lib/q10/q10_rate.ko"
f=r/rate
assert not f.exists()
f.write_bytes((src.parents[1]/"out/lab18/q10_rate.ko").read_bytes())
with (r/sums).open("a") as fp:fp.write(hashlib.sha256(f.read_bytes()).hexdigest()+"  q10_rate.ko\n")
edit("etc/init.d/q10-hardware"," insmod /lib/q10/q10_cpu_clock.ko 2>/dev/null || true"," insmod /lib/q10/q10_cpu_clock.ko 2>/dev/null || true\n insmod /lib/q10/q10_rate.ko 2>/dev/null || logger -t q10 'CPU rate unavailable'")
edit(radio,"/sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq","/sys/module/q10_rate/parameters/active_khz")
system=v/'status/include/10_system.js'
edit(system,"'当前频率',cpu.current_mhz.toFixed(0)","'CPU 实测频率',cpu.current_mhz.toFixed(0)")
edit(a,"OTG 改由 Type-C","概览显示 CPU 活动频率采样。OTG 改由 Type-C")

# Production CPUFreq module only. Procd starts it independently of CoreMark.
dvfs=r/'lib/q10/q10_dvfs.ko'
assert not dvfs.exists()
dvfs.write_bytes((src.parents[1]/'out/lab18/q10_dvfs.ko').read_bytes())
digest=hashlib.sha256(dvfs.read_bytes()).hexdigest()
assert digest=='87becb37c5acaf85d6e16c648a5dd9bf1a5f5742df613c24049303ea37c2356e'
with (r/sums).open('a') as fp:fp.write(digest+'  q10_dvfs.ko\n')
moddir=r/'lib/modules/6.12.118-q10-openwrt-nvmex-P20'
for obj in ('q10_dvfs.ko','q10_rate.ko'):
 link=moddir/obj
 link.symlink_to('../../q10/'+obj)
 assert link.resolve(strict=True)==(r/'lib/q10'/obj).resolve()
svc=r/'usr/sbin/q10-dvfs'
svc.write_bytes((src/'q10-dvfs').read_bytes())
svc.chmod(0o755)
edit('etc/init.d/q10-services',' procd_open_instance coremark',""" procd_open_instance dvfs
 procd_set_param command /usr/sbin/q10-dvfs auto
 procd_set_param stderr 1
 procd_close_instance
 procd_open_instance coremark""")
sample=' if khz and khz>0 then result.current_mhz=khz/1000 end'
edit(radio,sample,sample+"""
 local state=trim(read('/tmp/q10/dvfs-status'))
 local pol='/sys/devices/system/cpu/cpufreq/policy0/'
 local pm='/sys/module/q10_dvfs/parameters/'
 local err=tonumber(read(pm..'error'))
 if err and err~=0 then
  state='failed'
  result.dvfs_error=err
 elseif trim(read(pol..'scaling_driver'))=='q10-mcupm' and trim(read(pm..'ready'))=='Y' then
  state='active'
  result.governor=trim(read(pol..'scaling_governor'))
  result.minimum_khz=tonumber(read(pol..'scaling_min_freq'))
  result.maximum_khz=tonumber(read(pol..'scaling_max_freq'))
  result.confirmed=tonumber(read(pm..'confirmed'))
 elseif state=='running' or state=='ready' then state='failed' end
 result.dvfs=state~='' and state or 'waiting'""")
sample="'CPU 实测频率',cpu.current_mhz.toFixed(0)+' MHz');"
edit(system,sample,sample+"""
var modes={waiting:'等待启动',starting:'校验中',disabled:'已手动关闭',recovery:'上次启动校验中断，已暂停',firmware:'MCUPM 固件不匹配',platform:'核心未就绪',sensor:'温度读数无效',warm:'启动温度过高',clock:'初始频率未通过校验',occupied:'已有调频驱动',guard:'无法更新启动保护标记',failed:'调频停止，请检查日志并重启'};
if(cpu.dvfs){
 var label=modes[cpu.dvfs]||'状态未知';
 if(cpu.dvfs==='active'){
  label=cpu.governor==='schedutil'?'自动 · schedutil':cpu.governor||'已启用';
  if(cpu.minimum_khz>0&&cpu.maximum_khz>=cpu.minimum_khz)label+=' · '+Math.round(cpu.minimum_khz/1000)+'–'+Math.round(cpu.maximum_khz/1000)+' MHz';
 }else if(cpu.dvfs_error)label+=' ('+cpu.dvfs_error+')';
 fields.splice(cpu.current_mhz?10:8,0,'CPU 调频',label);
}
""")
edit(a,"电池充电条件满足时自动尝试 9 V，","四核自动调频，支持 500–2000 MHz 共 16 档。概览显示实测频率、当前调频范围和四线程跑分。电池充电条件满足时自动尝试 9 V，")
edit(a,"概览显示 CPU 活动频率采样。OTG 改由 Type-C","OTG 改由 Type-C")
