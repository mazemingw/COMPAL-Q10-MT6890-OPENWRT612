from pathlib import Path
import hashlib,json,sys,shutil
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
out=src.parents[1]/'out/lab35'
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
for name in ['q10-otg','q10-charge']:
 (r/'usr/sbin'/name).write_text('#!/bin/sh\n# Obsolete userspace command. Read-only on Lab35.\nexec cat /sys/bus/i2c/devices/4-005b/q10_power/port\n')
install('q10-wait-power','usr/sbin/q10-wait-power')
install('q10-dvfs','usr/sbin/q10-dvfs')
assert (r/'etc/rc.d/K12q10-services').is_symlink()
for name in ['10_system.js','16_q10_battery.js','29_ports.js']:
 install(name,'www/luci-static/resources/view/status/include/'+name)
install('ppe.lua','usr/lib/q10/q10-ppe.lua')
install('ppe-control','usr/libexec/q10-ppe-control')
v=Path('www/luci-static/resources/view/q10')
for n in ['power.js','overview.js','ppe.js']:install(n,v/n)
install('flow.js',v/'flow.js')
install('q10-flow','usr/libexec/q10-flow')
for n in ['about.js']:
 f=r/v/n
 f.write_text(f.read_text().replace('Lab28','Lab35'))
assert not (r/'usr/lib/q10/.coremark-P20-Lab35').exists()
methods=json.loads((r/'usr/libexec/rpcd/q10').read_text().split("list) echo '")[1].split("'")[0])
assert {'retry9','board_trial','charge_trial','bench','ports'}<=set(methods)


for name,target in [('q10-charge-p16','usr/sbin/q10-charge-p16'),('q10-fsd-watch','usr/libexec/q10-fsd-watch'),('q10-taier','usr/libexec/q10-taier'),('taierspeedtest','usr/bin/taierspeedtest')]:
 t=r/target
 assert not t.exists()
 shutil.copyfile((src.parent/"lab34" if name=="taierspeedtest" else src)/name,t);t.chmod(0o755)
assert hashlib.sha256((r/'usr/bin/taierspeedtest').read_bytes()).hexdigest()=='7ce6b5be38d42ba4214ba1ea0bfe1693997e864a2093d532dd4e45854f264009'
shutil.copyfile(src/'taier.js',r/v/'taier.js')
acl=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
ac=json.loads(acl.read_bytes())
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
render(r,src.parent/"lab34"/"q10-taier-meter")
assert (r/"usr/libexec/q10-taier-meter").stat().st_mode & 0o111
