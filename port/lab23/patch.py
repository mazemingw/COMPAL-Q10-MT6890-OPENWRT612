from pathlib import Path
import hashlib,json,sys,shutil
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
out=src.parents[1]/'out/lab23'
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
 (r/'usr/sbin'/name).write_text('#!/bin/sh\n# Obsolete userspace command. Read-only on Lab23.\nexec cat /sys/bus/i2c/devices/4-005b/q10_power/port\n')
wait=r/'usr/sbin/q10-wait-power'
assert not wait.exists()
shutil.copyfile(src/wait.name,wait)
wait.chmod(0o755)
for name in ['q10_power.ko','q10_sgm7220.ko','q10_impe_clock.ko','q10_i2c_sdk.ko']:
 f=r/'lib/q10'/name
 link=r/'lib/modules/6.12.118-q10-openwrt-nvmex-P20'/name
 assert link.is_symlink() and link.samefile(f) and not f.is_symlink()
 edit('lib/q10/SHA256SUMS',hashlib.sha256(f.read_bytes()).hexdigest()+'  '+name+'\n','')
 link.unlink()
 f.unlink()
for name in ['mtu3.ko']:
 f=r/'lib/q10'/name
 h=lambda:hashlib.sha256(f.read_bytes()).hexdigest()
 old=h()
 shutil.copyfile(out/name,f)
 edit('lib/q10/SHA256SUMS',old+'  '+name,h()+'  '+name)
 assert (r/'lib/modules/6.12.118-q10-openwrt-nvmex-P20'/name).samefile(f)
install('ppe.lua','usr/lib/q10/q10-ppe.lua')
install('ppe-control','usr/libexec/q10-ppe-control')
v=Path('www/luci-static/resources/view/q10')
for n in ['power.js','overview.js','ppe.js']:install(n,v/n)
for n in ['about.js','flow.js']:
 f=r/v/n
 f.write_text(f.read_text().replace('Lab22','Lab23'))
assert not (r/'usr/lib/q10/.coremark-P20-Lab23').exists()
methods=json.loads((r/'usr/libexec/rpcd/q10').read_text().split("list) echo '")[1].split("'")[0])
assert {'retry9','board_trial','charge_trial','bench','ports'}<=set(methods)

