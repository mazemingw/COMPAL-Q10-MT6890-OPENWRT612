"""Run the role loop against a temporary filesystem and simulated modules."""
from pathlib import Path
import tempfile,subprocess
src=Path(__file__).with_name('q10-role').read_text()
def check(label,states,want,pending=0,busy=False,fail='',usb2=False):
 with tempfile.TemporaryDirectory() as tmp:
  r=Path(tmp)
  def put(path,content=''):
   f=r/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(str(content)+'\n')
  put('tmp/q10/usb-boot','auto')
  put('sys/kernel/config/usb_gadget/q10/UDC','11201000.usb')
  put('sys/class/udc/11201000.usb/state','configured' if busy else 'not attached')
  put('sys/class/net/usb0/carrier',int(busy))
  put('sys/module/mtu3/parameters/q10_usb2','Y' if usb2 else 'N')
  put('sys/bus/i2c/devices/4-0047/status')
  put('sys/bus/i2c/devices/4-005b/q10_power/otg','state=disabled')
  put('sys/bus/i2c/devices/4-005b/q10_power/telemetry','fast_pending='+str(pending))
  put('sys/devices/11201000.usb/11200000.xhci/usb1/idVendor','1d6b')
  (r/'sys/bus/platform/devices/11201000.usb').mkdir(parents=True)
  (r/'sys/bus/platform/devices/11201000.usb/driver').symlink_to(r)
  (r/'sys/bus/usb/devices').mkdir(parents=True)
  mock=r"""
set -- STATES
fail=FAIL
sleep(){ :; }
logger(){ echo "$3"; }
ubus(){ :; }
ip(){ :; }
insmod(){
 case "$1" in
  *host*) [ "$fail" != host ] || return 1;mkdir /sys/module/mtu3;;
  *xhci*) [ "$fail" != xhci ] || return 1
   mkdir /sys/module/xhci_mtk_hcd
   ln -s /sys/devices/11201000.usb/11200000.xhci/usb1 /sys/bus/usb/devices/usb1;;
  *) mkdir -p /sys/module/mtu3/parameters "$u"
   echo 'not attached' >"$u/state"
   echo "$*" >"$dir/reloaded"
   echo N >/sys/module/mtu3/parameters/q10_usb2;;
 esac
}
rmmod(){
 case "$1" in
  xhci_mtk_hcd) grep -qx state=disabled "$p/otg" || exit 31
   unlink /sys/bus/usb/devices/usb1;rmdir /sys/module/xhci_mtk_hcd;;
  mtu3) [ -z "$(cat "$g")" ] || exit 32
   rm -f "$u/state" /sys/module/mtu3/parameters/q10_usb2
   rmdir "$u" /sys/module/mtu3/parameters 2>/dev/null || :
   rmdir /sys/module/mtu3;;
 esac
}
switch_otg(){
 if [ "$1" = host ];then host_ready || exit 33;echo state=host >"$p/otg"
 else echo state=disabled >"$p/otg";fi
}
"""
  s=src.replace('set -u','set -u\n'+mock.replace('STATES',' '.join(states)).replace('FAIL',fail))
  s=s.replace('while sleep 1;do','while [ "$#" -gt 0 ];do\n echo attached="$1" >"$cc";shift')
  s=s.replace('echo off >"$p/otg"','switch_otg off').replace('echo host >"$p/otg"','switch_otg host')
  s=s.replace('/usr/sbin/q10-host-lan',':').replace('/sys/',tmp+'/sys/').replace('/tmp/q10',tmp+'/tmp/q10')
  assert 'while sleep' not in s and 'rmmod(){' in s and 'insmod(){' in s
  val=subprocess.run(['/bin/sh','-s'],input=s,text=True,capture_output=True,timeout=5)
  assert val.returncode==0 and val.stdout.splitlines()==want and not val.stderr,(label,val)
  assert not (r/'tmp/q10/role-changing').exists() and not (r/'tmp/q10/host-boot').exists()
  assert (r/'sys/kernel/config/usb_gadget/q10/UDC').read_text().strip()=='11201000.usb'
  if usb2:assert 'q10_usb2=1' in (r/'tmp/q10/reloaded').read_text()
  print(label,'ok')
check('cable swap','11122001100',['host','device']*2)
check('usb2 restore','1100',['host','device'],usb2=True)
check('host load failure','1111',['device','host-failed'],fail='host')
check('xhci load failure','1111',['device','host-failed'],fail='xhci')
check('charge negotiation','1111',[],pending=1)
check('pc connected','221122',['device','host-failed'],busy=True)
check('bouncing cc','1210200',[])
check('unknown cc','1x100',[])
