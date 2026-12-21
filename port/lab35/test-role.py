"""One running role watcher, delayed enumeration, netifd retries and unplug."""
import subprocess, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    p = root / 'sys/bus/i2c/devices/4-005b/q10_power'
    p.mkdir(parents=True)
    (p/'port').write_text('role=device\nphase=data\n')
    (root/'sys/class/net/br-lan/bridge').mkdir(parents=True)
    g = root/'sys/kernel/config/usb_gadget/q10'
    g.mkdir(parents=True)
    (g/'UDC').write_text('11201000.usb\n')
    code = Path(__file__).with_name('q10-role').read_text()
    code = code.replace('/sys/', d+'/sys/').replace('/tmp/q10', d+'/tmp/q10')
    code = code.replace('/usr/sbin/q10-host-lan','host_lan')
    mock = r'''
set -eu
n=0
attempts=0
hosts=0
ip(){ test "$*" = 'link set dev usb0 up'; }
ubus(){
 test "$*" = '-t 2 call network.interface.lan add_device {"name":"usb0"}' || exit 2
 attempts=$((attempts+1))
 if [ "$attempts" = 1 ];then return 1;fi
 ln -s ../br-lan sys/class/net/usb0/master
}
host_lan(){ test -f tmp/q10/host-boot; hosts=$((hosts+1)); }
sleep(){
 n=$((n+1))
 case "$n" in
  1) test "$attempts" = 0;mkdir sys/class/net/usb0;;
  2) test "$attempts" = 1;;
  3) test "$attempts" = 2;;
  4) test "$attempts" = 2;rm sys/class/net/usb0/master;;
  5) test "$attempts" = 3;rm sys/class/net/usb0/master;ln -s ../other sys/class/net/usb0/master;;
  6) test "$attempts" = 3;printf 'role=host\nphase=host\n' >"$p/port";;
  7) test "$hosts" = 1;printf 'role=none\nphase=track\n' >"$p/port";;
  8) test ! -f tmp/q10/host-boot;test "$attempts" = 3;exit 0;;
  *) exit 1;;
 esac
}
'''
    subprocess.run(['sh','-s'], input=mock+code, cwd=d, text=True, check=True, timeout=8)
print('PASS late usb0, netifd retry, reconnect, other bridge, host and charging')
