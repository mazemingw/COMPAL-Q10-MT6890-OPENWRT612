from pathlib import Path as P
from tempfile import TemporaryDirectory
import subprocess
src=P(__file__).with_name('q10-charge').read_text()
for case in ['host','pc','dcp','nstd','unplug','cold']:
 with TemporaryDirectory() as tmp:
  t=P(tmp)
  for prefix in ['/sys/bus/i2c/devices/4-005b/q10_power','/sys/bus/i2c/devices/4-0047','/sys/class/udc/11201000.usb','/sys/class/net/usb0']:
   (t/prefix[1:]).mkdir(parents=True)
  p=t/'sys/bus/i2c/devices/4-005b/q10_power'
  u=t/'sys/class/udc/11201000.usb'
  (p/'negotiate').touch();(u/'soft_connect').touch()
  (p/'telemetry').write_text('vbus_uv=9100000\nntc_mc=25000\ncharger_junction_decic=300\nstatus=1\nbypass=0\n')
  prelude="""mode=%s
uci(){ if [ "$3" = q10usb.main.mode ];then echo rndis;else echo 1;fi; }
testcase=%s
logger(){ :; }
count=0
sleep(){
 [ "$1" = 1 ] || return 0
 count=$((count+1))
 [ "$count" -lt 15 ] || return 1
 a=2;s=4;state='not attached';carrier=0
 if [ "$count" = 1 ] && [ "$testcase" != host ] && [ "$testcase" != cold ];then a=0;s=0
 elif [ "$testcase" = pc ] || [ "$testcase" = host ];then s=2
 elif [ "$testcase" = nstd ] || [ "$testcase" = cold ];then s=3
 fi
 if [ "$testcase" = host ] || { [ "$testcase" = pc ] && [ "$count" -gt 2 ]; };then state=configured;carrier=1;fi
 if [ "$testcase" = unplug ] && [ "$count" -gt 5 ];then a=0;s=0;fi
 echo attached=$a >"$cc"; echo "$state" > "$u/state";echo "$s" >"$p/source"
 echo "$carrier" >/sys/class/net/usb0/carrier
 return 0
}
"""%(case,case)
  # use a dedicated wrapper to keep the production conditions identical.
  script=(prelude+src.replace('echo request9','request').replace('set -u','set -u\nrequest(){ echo request9 >> '+tmp+'/history; echo request9; }')).replace('/sys/',tmp+'/sys/')
  subprocess.run(['/bin/sh','-c',script],check=True,timeout=5)
  assert (t/'history').exists()==(case in ['dcp','unplug']),case
  assert (u/'soft_connect').read_text().strip()==('' if case=='host' else 'connect'),case
  print(case,'OK')
