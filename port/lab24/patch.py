from pathlib import Path
import hashlib,json,sys,shutil
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
out=src.parents[1]/'out/lab24'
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
 (r/'usr/sbin'/name).write_text('#!/bin/sh\n# Obsolete userspace command. Read-only on Lab24.\nexec cat /sys/bus/i2c/devices/4-005b/q10_power/port\n')
install('q10-wait-power','usr/sbin/q10-wait-power')
edit('usr/sbin/q10-modem-pmic-probe','[ -d /sys/module/spmi_mtk_pmif ] || insmod /lib/q10/spmi-mtk-pmif.ko',
     'set -- /sys/bus/spmi/devices/*\n[ -e "$1" ] || { echo "Missing built-in PMIF";exit 1; }')
edit('usr/sbin/q10-usb-config','if [ "$(cat /sys/module/mtu3/parameters/q10_usb2', 'if [ -e /etc/q10/usb2-recovery ] || [ "$(cat /sys/module/mtu3/parameters/q10_usb2')
for name in ['mtu3.ko','q10_tphy_sdk.ko','q10_usb_guard.ko','q10_usb_switch.ko','q10_vusb.ko','xhci-mtk-hcd.ko','spmi-mtk-pmif.ko','host/mtu3.ko']:
 f=r/'lib/q10'/name
 assert f.is_file() and not f.is_symlink()
 edit('lib/q10/SHA256SUMS',hashlib.sha256(f.read_bytes()).hexdigest()+'  '+name+'\n','')
 if '/' not in name:
  link=r/'lib/modules/6.12.118-q10-openwrt-nvmex-P20'/name
  assert link.is_symlink() and link.samefile(f)
  link.unlink()
 f.unlink()
install('ppe.lua','usr/lib/q10/q10-ppe.lua')
install('ppe-control','usr/libexec/q10-ppe-control')
v=Path('www/luci-static/resources/view/q10')
for n in ['power.js','overview.js','ppe.js']:install(n,v/n)
for n in ['about.js','flow.js']:
 f=r/v/n
 f.write_text(f.read_text().replace('Lab23','Lab24'))
assert not (r/'usr/lib/q10/.coremark-P20-Lab24').exists()
methods=json.loads((r/'usr/libexec/rpcd/q10').read_text().split("list) echo '")[1].split("'")[0])
assert {'retry9','board_trial','charge_trial','bench','ports'}<=set(methods)

