from pathlib import Path
import hashlib,json,sys,shutil,os
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
out=src.parents[1]/'out/lab45'
def edit(name,k,v):
 f=r/name
 raw=f.read_text()
 assert raw.count(k)==1,(name,k)
 f.write_text(raw.replace(k,v))
# Both profiles use the same rootfs. Respect later LuCI changes on reboot.
wifi=r/'etc/config/wireless'
wifi5,wifi2=wifi.read_text().split("config wifi-device 'radio1'")
assert "option band '5g'" in wifi5 and "option disabled '0'" in wifi5
assert "option band '2g'" in wifi2 and "option dev_ifname 'muap0'" in wifi2
assert wifi2.count("option disabled '0'")==1 and "config wifi-device" not in wifi2
wifi.write_text(wifi5+"config wifi-device 'radio1'"+wifi2.replace("option disabled '0'","option disabled '1'"))
def install(name,dst):
 target=r/dst
 assert target.is_file() and not target.is_symlink(),target
 shutil.copyfile(src/name,target)
for name in ['q10-autostart','q10-usb-up','q10-role','q10-bench','q10-ports']:
 install(name,'usr/sbin/'+name)
for name in ['q10-services','q10-hardware']:
 install(name,'etc/init.d/'+name)
install('q10-rpc','usr/libexec/rpcd/q10')
for new,dest in [('rpcd','sbin/rpcd'),('q10-tc','usr/libexec/q10-tc')]:
 target=r/dest
 assert not target.is_symlink()
 shutil.copyfile(out/new,target)
 target.chmod(0o755)
# BusyBox tr does not implement bracketed character classes.
edit('usr/sbin/q10-sim-watch',"tr -d '[:space:]'",r"tr -d ' \t\r\n'")
edit("usr/sbin/q10-sim-watch",'*result:0,count:0*|*\'"count":0\'*','result:0,count:0|\'{"result":0,"count":0}\'')
install('q10-imei','usr/sbin/q10-imei')
install('imei.js','www/luci-static/resources/view/q10/imei.js')
# The ordinary driver owns the time history. Never fall back to instantaneous
# voltage for one missed sample. Preserve P16's independent telemetry.
radio='usr/lib/q10/q10-radio.lua'
edit(radio,"function M.power()", (src/'eta.lua').read_text()+"\nfunction M.power()")
edit(radio,"r.fastcharge_note=fastcharge(r)","r.fastcharge_note=fastcharge(r); M.eta(r)")
edit(radio,"elseif arg and arg[1]=='--power' then", """elseif arg and arg[1]=='--history' then print(json.stringify({samples=read('/sys/bus/i2c/devices/4-005b/q10_power/history')}))
elseif arg and arg[1]=='--power' then""")
edit(radio,'if r.vbat_uv and r.vbat_uv>2500000',
 "if r.board_mode~=1 and (r.cell_50e~=1 or r.soc_50e or r.gauge_soc) and r.vbat_uv and r.vbat_uv>2500000")
edit(radio,'r.percent_estimated=true; if r.gauge_soc',
 """if r.cell_50e==1 then r.percent=r.soc_50e end
  r.percent_estimated=true; if r.gauge_soc""")
edit(radio,'if not r.vbus_uv then return',"""if r.cv_fault==1 then return '恒压校验失败，请断开外部电源并检查硬件' end
 if not r.vbus_uv then return""")
edit('usr/lib/q10/q10-power.lua','{90,4110},{100,4200}', '{90,4100},{100,4150}')
for name in ['q10-otg','q10-charge']:
 (r/'usr/sbin'/name).write_text('#!/bin/sh\n# Obsolete userspace command. Read-only on Lab45.\nexec cat /sys/bus/i2c/devices/4-005b/q10_power/port\n')
install('q10-wait-power','usr/sbin/q10-wait-power')
install('q10-dvfs','usr/sbin/q10-dvfs')
assert (r/'etc/rc.d/K12q10-services').is_symlink()
for name in ['10_system.js','16_q10_battery.js','29_ports.js']:
 install(name,'www/luci-static/resources/view/status/include/'+name)
install('index.js','www/luci-static/resources/view/status/index.js')
summary=r/'www/luci-static/resources/q10summary.js'
assert not summary.exists()
summary.write_bytes((src/'q10summary.js').read_bytes())
summary.chmod(0o644)
edit('etc/config/nlbwmon','option netlink_buffer_size 524288','option netlink_buffer_size 2097152')
edit('etc/sysctl.d/92-q10-traffic.conf','net.netfilter.nf_conntrack_acct=1','net.netfilter.nf_conntrack_acct=1\nnet.core.rmem_max=2097152')
# Software-only release. Remove legacy controls, including the generic
# firewall page's hardware selector. Preserve the user's off vs software choice.
fw=(r/'etc/config/firewall').read_text()
assert "option flow_offloading '1'" in fw and "option flow_offloading_hw '0'" in fw and 'q10ppe' not in fw
for path in ['usr/lib/q10/q10-ppe.lua','usr/libexec/q10-ppe-control','usr/share/luci/menu.d/luci-app-q10-ppe.json','www/luci-static/resources/view/q10/ppe.js']:
 assert (r/path).is_file() and not (r/path).is_symlink()
zones='www/luci-static/resources/view/firewall/zones.js'
edit(zones,"o.value('2',_(\"Hardware flow offloading\"),_('Hardware based offloading for routing with/without NAT.')+' '+_(' Requires hardware NAT support.'));",'')
edit(zones,"(flow_offloading_hw==='1'?'2':'1')","'1'")
edit(zones,"value==='2'?'1':null","'0'")
install('q10-sms.lua','usr/lib/q10/q10-sms.lua')
install('q10-history.lua','usr/lib/q10/q10-history.lua')
shutil.copyfile(out/'q10-history',r/'usr/sbin/q10-history')
v=Path('www/luci-static/resources/view/q10')
install('q10-voice.lua','usr/lib/q10/q10-voice.lua')
shutil.copyfile(out/'q10-voice',r/'usr/sbin/q10-voice')
for n in ['dial.js','power.js','overview.js','sms.js']:install(n,v/n)
install('flow.js',v/'flow.js')
install('q10-flow','usr/libexec/q10-flow')
for source,dest in [(src/'q10-sqm','q10-sqm'),(src/'q10-ui-watch','q10-ui-watch'),(src.parents[1]/'scripts/q10_ppe_delta.sh','q10-ppe-delta'),(src/'q10-md-recover','q10-md-recover'),(src.parents[1]/'scripts/q10_forward_preflight.sh','q10-forward-check')]:
 target=r/'usr/libexec'/dest
 assert not target.exists()
 shutil.copyfile(source,target)
 target.chmod(0o755)
install('ppe-control','usr/libexec/q10-ppe-control')
install('ppe.js',v/'ppe.js')
install('ppe.lua','usr/lib/q10/q10-ppe.lua')
edit('etc/init.d/q10-services',' procd_open_instance simwatch',
     ' procd_open_instance ppe\n procd_set_param command /usr/libexec/q10-ppe-control daemon\n procd_set_param respawn 3600 5 5\n procd_close_instance\n procd_open_instance simwatch')
edit('usr/libexec/rpcd/q10','"status":{}','"flow_summary":{},"ppe_sample":{},"status":{}')
edit('usr/libexec/rpcd/q10',' traffic) exec',' flow_summary) exec timeout -k 1 4 /usr/libexec/q10-flow;;\n ppe_sample) exec timeout -k 1 4 lua /usr/lib/q10/q10-ppe.lua;;\n traffic) exec timeout -k 1 4')

for n in ['about.js']:
 f=r/v/n
 f.write_text(f.read_text().replace('Lab28','Lab45'))
 edit(v/n,'新增系统 → PPE 诊断，可分开验证 USB 和 Wi-Fi 的 IPv4 下行回包。实验绑定默认关闭。','Lab45 实验版默认使用 FW4 软件卸载。可在网络 → 流量加速开启 PPE，下行绑定测试见系统 → PPE 诊断。')
assert not (r/'usr/lib/q10/.coremark-P20-Lab45').exists()
methods=json.loads((r/'usr/libexec/rpcd/q10').read_text().split("list) echo '")[1].split("'")[0])
assert {'retry9','board_trial','bench','ports','port_summary','battery_summary','usb_status'}<=set(methods)


for name,target in [('q10-summary','usr/libexec/q10-summary'),('q10-charge-p16','usr/sbin/q10-charge-p16'),('q10-fsd-watch','usr/libexec/q10-fsd-watch'),('q10-taier','usr/libexec/q10-taier'),('taierspeedtest','usr/bin/taierspeedtest')]:
 t=r/target
 assert not t.exists()
 shutil.copyfile((src.parent/"lab34" if name=="taierspeedtest" else src)/name,t);t.chmod(0o755)
assert hashlib.sha256((r/'usr/bin/taierspeedtest').read_bytes()).hexdigest()=='7ce6b5be38d42ba4214ba1ea0bfe1693997e864a2093d532dd4e45854f264009'
shutil.copyfile(src/'taier.js',r/v/'taier.js')
acl=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
ac=json.loads(acl.read_bytes())
read=ac['luci-app-q10']['read']['ubus']['q10']
write=ac['luci-app-q10']['write']['ubus']['q10']
for n in ['ppe_start','ppe_pause','sms_delete','charge_trial']:write.remove(n)
read.extend(['sms_page','power_history','flow_summary'])
write.append('sms_sync')
assert 'sms_sync' not in read and {'sms_sync','sms_page','records'} <= set(methods)
ac['luci-app-q10']['read']['ubus']['q10'].extend(['port_summary','battery_summary','usb_status'])
for section,method in [('read','taier_status'),('write','taier_start')]:
 ac['luci-app-q10'][section]['ubus']['q10'].append(method)
acl.write_text(json.dumps(ac,ensure_ascii=False,indent=2))
menu={'admin/services/q10-taier':{'title':'泰尔测速','order':69,'depends':{'acl':['luci-app-q10']},'action':{'type':'view','path':'q10/taier'}}}
(r/'usr/share/luci/menu.d/luci-app-q10-taier.json').write_text(json.dumps(menu,ensure_ascii=False))
edit('www/luci-static/resources/q10-phone-header.js','return baseclass.extend({});',(src/'incoming.js').read_text()+'\nreturn baseclass.extend({});')
edit(v/'dial.js',"  return E('div',{},[E('style',{},css),E('h2',{},'拨号盘'),panel,incoming]);",(src/'notify-toggle.js').read_text()+"  return E('div',{},[E('style',{},css),E('h2',{},'拨号盘'),ringOpt,panel,incoming]);")
edit('usr/sbin/q10-modem-ram-start','setsid chroot "$R" /usr/bin/ccci_fsd 0 2 0','setsid /usr/libexec/q10-fsd-watch')
edit('usr/sbin/q10-modem-ram-start','setsid chroot "$R" /usr/bin/ccci_mdinit 0','read -r ts _ </proc/uptime; echo "$ts mdinit launch" >>/tmp/q10/modem-timeline\nsetsid chroot "$R" /usr/bin/ccci_mdinit 0')

from menus import render
render(r,out/'q10-taier-meter')
assert (r/"usr/libexec/q10-taier-meter").stat().st_mode & 0o111

from overview_patch import apply
apply(r)
# Both defaults run after installation. Do not allow either to leave
# CGI/ubus requests running for one hour or 50 simultaneous workers.
edit('etc/uci-defaults/luci-openclash','@uhttpd[0].max_requests=50','@uhttpd[0].max_requests=12')
edit('etc/uci-defaults/luci-openclash','@uhttpd[0].script_timeout=3600','@uhttpd[0].script_timeout=60')
edit('etc/uci-defaults/luci-app-passwall','uhttpd.main.max_requests=50','uhttpd.main.max_requests=12')
# Visibility changes only require invalidating LuCI's menu cache.
pw=r/'usr/lib/lua/luci/controller/passwall.lua'
raw=pw.read_text()
restart='luci.sys.call("/etc/init.d/rpcd restart >/dev/null")'
assert raw.count(restart)==2 and raw.count('api.remove("/tmp/luci-*")')==2
pw.write_text(raw.replace('api.remove("/tmp/luci-*")','api.remove("/tmp/luci-indexcache.*")').replace(restart,'-- Keep active rpcd sessions.'))
header='www/luci-static/resources/q10-phone-header.js'
edit(header,' function traffic(){',' function traffic(){\n  if(document.hidden){prev=null;return;}')
edit(header,'poll.add(function(){return phone()', 'poll.add(function(){if(document.hidden)return;return phone()')
