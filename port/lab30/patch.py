from pathlib import Path
import hashlib,json,sys,shutil
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
out=src.parents[1]/'out/lab30'
def edit(name,k,v):
 f=r/name
 raw=f.read_text()
 assert raw.count(k)==1,(name,k)
 f.write_text(raw.replace(k,v))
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
 (r/'usr/sbin'/name).write_text('#!/bin/sh\n# Obsolete userspace command. Read-only on Lab30.\nexec cat /sys/bus/i2c/devices/4-005b/q10_power/port\n')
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
 f.write_text(f.read_text().replace('Lab28','Lab30'))
assert not (r/'usr/lib/q10/.coremark-P20-Lab30').exists()
methods=json.loads((r/'usr/libexec/rpcd/q10').read_text().split("list) echo '")[1].split("'")[0])
assert {'retry9','board_trial','charge_trial','bench','ports'}<=set(methods)

