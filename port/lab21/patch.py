from pathlib import Path
import json,sys,shutil
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
def edit(path,key,val):
 f=r/path
 s=f.read_text()
 assert s.count(key)==1,(path,key)
 f.write_text(s.replace(key,val))
v=Path('www/luci-static/resources/view/q10')
for name,f in [('ppe.js',v/'ppe.js'),('ppe.lua','usr/lib/q10/q10-ppe.lua'),('ppe-control','usr/libexec/q10-ppe-control')]:
 assert not (r/f).exists()
 shutil.copyfile(src/name,r/f)
 (r/f).chmod(0o755 if name=='ppe-control' else 0o644)
edit(v/'about.js','P20-Lab18','P20-Lab21')
edit(v/'about.js','四核自动调频，','新增系统 → PPE 诊断，可分开验证 USB 和 Wi-Fi 的 IPv4 下行回包。实验绑定默认关闭。四核自动调频，')
rpc='usr/libexec/rpcd/q10'
for f in (rpc,'usr/sbin/q10-ports'): edit(f,'system_lab Lab18','system_lab Lab21')
edit(rpc,'"traffic":{}','"ppe_sample":{},"ppe_start":{},"ppe_pause":{},"traffic":{}')
edit(rpc,' traffic) exec',""" ppe_sample) exec lua /usr/lib/q10/q10-ppe.lua;;
 ppe_start) exec /usr/libexec/q10-ppe-control start;;
 ppe_pause) exec /usr/libexec/q10-ppe-control pause;;
 traffic) exec""")
assert json.loads((r/rpc).read_text().split("list) echo '")[1].split("'")[0])['ppe_start']=={}
f=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
acl=json.loads(f.read_text())
acl['luci-app-q10']['read']['ubus']['q10'].append('ppe_sample')
acl['luci-app-q10']['write']['ubus']['q10']+=['ppe_start','ppe_pause']
f.write_text(json.dumps(acl,ensure_ascii=False,indent=2))
f=r/'usr/share/luci/menu.d/luci-app-q10-ppe.json'
f.write_text(json.dumps({'admin/system/q10-ppe':dict(title='PPE 诊断',order=46,depends={'acl':['luci-app-q10']},action={'type':'view','path':'q10/ppe'})},ensure_ascii=False,indent=2))
f=v/'flow.js'
edit(f,"const summary=E('p')","const shortcut=E('a',{href:L.url('admin/system/q10-ppe')},['打开 PPE 诊断与限时测试 →']);\n const summary=E('p')")
edit(f,'[await m.render(),','[shortcut,await m.render(),')
edit(f,next(x for x in (r/f).read_text().splitlines() if "ppe.textContent='MTK PPE" in x)," ppe.textContent='这里统计 fw4 流量卸载。Lab21 的基带 PPE 绑定与硬件回包请查看「PPE 诊断」。';")

# USB controller lifetime in auto mode is owned by q10-role after boot.
import hashlib
for name in ['q10-role','q10-charge']:
 f=r/'usr/sbin'/name
 f.write_bytes((src/name).read_bytes())
 f.chmod(0o755)
for name in ['overview.js','power.js']:
 (r/v/name).write_bytes((src/name).read_bytes())
f=r/'lib/q10/q10_power.ko'
dig=lambda:hashlib.sha256(f.read_bytes()).hexdigest()
prev=dig()
f.write_bytes((src.parents[1]/'out/lab21/q10_power.ko').read_bytes())
edit('lib/q10/SHA256SUMS',prev+'  q10_power.ko',dig()+'  q10_power.ko')
edit('etc/config/q10usb',"option mode 'rndis'","option mode 'auto'")
edit(rpc,'in rndis|ncm|ecm|host)','in auto|rndis|ncm|ecm|host)')
edit(rpc,'"ppe_sample":{}','"board_trial":{},"retry9":{},"charge_trial":{"input":0,"battery":0},"ppe_sample":{}')
edit(rpc,' ppe_sample) exec',""" retry9)
  p=/sys/bus/i2c/devices/4-005b/q10_power
  if grep -qx attached=2 /sys/bus/i2c/devices/4-0047/status &&
     [ ! -e /tmp/q10/role-changing ] && [ ! -e /tmp/q10/board9 ] &&
     grep -qx fast_pending=0 "$p/telemetry" &&
     grep -qx battery_charging_confirmed=1 "$p/telemetry" &&
     cut -d. -f1 /proc/uptime >/tmp/q10/retry9;then echo '{"ok":true}';else echo '{"ok":false}';fi;;
 charge_trial)
  p=/sys/bus/i2c/devices/4-005b/q10_power
  read -r req
  json_load "$req" || { echo '{"ok":false}';exit 0; }
  json_get_var in_ma input
  json_get_var bat_ma battery
  reject(){ echo '{"ok":false}'; exit 0; }
  case "$in_ma:$bat_ma" in
   0:0) cmd=stop;;
   *[!0-9:]*|:*|*:|0*|*:*:*) reject;;
   *)
    [ "${#in_ma}" -le 4 ] && [ "${#bat_ma}" -eq 4 ] &&
    [ "$in_ma" -ge 500 ] && [ "$in_ma" -le 3000 ] && [ "$((in_ma%50))" -eq 0 ] &&
    [ "$bat_ma" -ge 1000 ] && [ "$bat_ma" -le 5000 ] && [ "$((bat_ma%100))" -eq 0 ] || reject
    [ ! -e /tmp/q10/role-changing ] && [ ! -e /tmp/q10/host-boot ] &&
    grep -qx attached=2 /sys/bus/i2c/devices/4-0047/status &&
    grep -qx 'not attached' /sys/class/udc/11201000.usb/state &&
    grep -qx 0 /sys/class/net/usb0/carrier || reject
    cmd="$in_ma $bat_ma";;
  esac
  [ -w "$p/trial" ] && echo "$cmd" >"$p/trial" || reject
  echo '{"ok":true}';;
 board_trial)
  p=/sys/bus/i2c/devices/4-005b/q10_power
  if grep -qx attached=2 /sys/bus/i2c/devices/4-0047/status &&
     grep -qx fast_pending=0 "$p/telemetry" && grep -qx ibat_ua=0 "$p/telemetry" &&
     grep -qx bypass=0 "$p/telemetry" && grep -qx adc_error=0 "$p/telemetry" &&
     cut -d. -f1 /proc/uptime >/tmp/q10/board9;then echo '{"ok":true}';else echo '{"ok":false}';fi;;
 ppe_sample) exec""")
f=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
acl=json.loads(f.read_text())
acl['luci-app-q10']['write']['ubus']['q10'].extend(['board_trial','retry9','charge_trial'])
f.write_text(json.dumps(acl,ensure_ascii=False,indent=2))
edit('usr/sbin/q10-usb-config','case "$mode" in','[ "$mode" != auto ] || mode=rndis\ncase "$mode" in')
edit('usr/sbin/q10-usb-up','mkdir -p /tmp/q10\n',"""mkdir -p /tmp/q10
if [ -f /tmp/q10/usb-boot ] && [ "$(cat /tmp/q10/usb-boot)" = auto ] && [ -e /sys/kernel/config/usb_gadget/q10/UDC ];then exit 0;fi
""")
edit('etc/init.d/q10-services',' if [ -e /tmp/q10/host-boot ] ||',""" if [ "$(cat /tmp/q10/usb-boot 2>/dev/null)" = auto ];then
  procd_open_instance role
  procd_set_param command /usr/sbin/q10-role
  procd_set_param respawn 3600 5 3
  procd_set_param stderr 1
  procd_close_instance
 elif [ -e /tmp/q10/host-boot ] ||""")
edit('usr/sbin/q10-ports','json_add_string saved "$mode"',"""json_add_string saved "$mode"
json_add_string role_mode "$(cat /tmp/q10/usb-boot 2>/dev/null)"
json_add_string role_state "$(cat /tmp/q10/role-state 2>/dev/null)"
json_add_string charge_state "$(cat /tmp/q10/charge-state 2>/dev/null)" """)
edit(v/'about.js','新增系统 → PPE 诊断','USB-C 默认自动识别电脑与网卡。墙充优先尝试 9 V，新增单板供电测试。新增系统 → PPE 诊断')
radio='usr/lib/q10/q10-radio.lua'
edit(radio," if r.fastcharging then return", """ if r.board_verified==1 then return '单板 9 V 输入 · 已实测' end
 if r.board_mode==1 then return '单板供电测试中' end
 if r.fastcharging then return""")
edit(radio," if r.battery_charging_confirmed~=1", """ if r.source_type==2 or r.source_type==5 then return '已识别 USB 数据口，保持 5 V' end
 if r.source_type==3 then return '非标准 USB 口 · 等待协商或保持 5 V' end
 if r.battery_charging_confirmed~=1""")
edit(radio,"'disabled or host'","'disabled or changing role'")
edit(radio,"USB 主机模式或快充已关闭","正在切换 USB 角色或快充已关闭")
edit(radio,' r.fastcharge_note=fastcharge(r)',""" r.charge_trace=trim(read('/tmp/q10/charge-state'))
 r.fastcharge_note=fastcharge(r)""")

edit(radio," if r.ref_fault==1 then return", """ if r.vbus_uv>=8100000 and r.vbus_uv<=9900000 then return '已测得 9 V 输入 · 快充尚未确认' end
 if r.ref_fault==1 then return""")
