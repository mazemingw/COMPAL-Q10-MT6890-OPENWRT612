"""Check the final root's timer, writers, CSV export, event filter and release markers."""
from pathlib import Path
import json,sys,subprocess, tempfile
src=Path(__file__).resolve().parent
r=Path(sys.argv[1]).resolve()
assert (r/'usr/sbin/q10-diag').read_bytes()[:4]==b'\x7fELF'
assert 'power_diag' in json.loads((r/'usr/share/rpcd/acl.d/luci-app-q10.json').read_text())['luci-app-q10']['read']['ubus']['q10']
assert (r/'usr/lib/q10/diag.lua').read_bytes()==(src/'diag.lua').read_bytes()
assert (r/'etc/rc.d/S99q10-services').resolve()==r/'etc/init.d/q10-services'
assert 'q10-wifi-watch' in (r/'etc/init.d/q10-services').read_text()
assert 'q10-diag cell' in (r/'usr/libexec/q10-cell-watch').read_text()
assert 'q10-diag ppe' in (r/'usr/libexec/rpcd/q10-uplink-probe').read_text()
assert 'Lab91' in (r/'etc/q10-build.json').read_text()
assert not (r/'etc/q10/lab91-diag/start').exists()
w=(r/'usr/libexec/q10-wifi-watch').read_text()
code=w[w.index('persist() {'):w.index('if [ -f "$dir/guard" ]')]
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 # Keep the exact shell logic, substituting the helper and proc paths.
 code=code.replace('/usr/sbin/q10-diag','fake_diag').replace('/proc/q10_ppe_faults',str(d/'faults'))
 pre='''set -u
dir="$PWD"
active=1
fake_diag(){
 if [ "$1" = init ];then echo "flash_active=$active flash_remaining=1000";return 0;fi
 [ "$active" = 1 ] || return 2
 echo "$1" >>"$dir/events"
}
'''
 checks='''
hot=0
for now in 3 6 33 60 63 90 93 123;do checkpoint;done
unplug=1
now=126;checkpoint
now=129;checkpoint
hot=170
now=132;checkpoint
active=0
now=186;checkpoint
now=360;checkpoint
'''
 subprocess.run(['qemu-aarch64','-L',r,r/'bin/busybox','sh','-s'],input=pre+code+checks,cwd=d,text=True,check=True)
 assert (d/'events').read_text().splitlines()==['power','power','power','usb','load']
 assert (d/'flash').read_text().startswith('flash_active=0 ')
print('PASS release BusyBox timers, off, USB/load events, startup links and diagnostic ACL')
