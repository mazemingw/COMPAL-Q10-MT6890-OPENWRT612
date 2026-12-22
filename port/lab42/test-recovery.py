"""Replay Lab41's CCCI state transitions in a fake filesystem. No device I/O."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, textwrap

src = Path(__file__).resolve().parent
base = (src/'q10-md-recover').read_text()
assert 'PROTECTED' not in base and 'q10-cell/' not in base
assert '/sbin/reboot' in base and 'reboot -f' not in base
watch = (src/'q10-fsd-watch').read_text()
assert 'sha256sum -c PROTECTED.SHA256SUMS' in watch
assert watch.index('integrity-failed') < watch.index('chroot "$R"')
assert (src/'q10-services').read_text().count('/usr/libexec/q10-md-recover') == 1

boot = [(55,4),(70,4)]
crash = boot + [(4868,5),(4885,2),(4886,3),(4928,5),(4957,5),(4958,5)]
cases = {
 'lab41': (crash, ['reboot']),
 'boot_failure': ([(0,0),(40,5),(300,5)], []),
 'guard': (crash, []), 'optout': (crash, []), 'upgrade': (crash, []),
 'flash': (crash, []), 'no_fsd': (crash, []),
 'too_early': (crash[:-1], []),
 'no_sim': (boot + [(600,4),(7200,4)], []),
 'handshake': (crash[:-1]+[(4958,3)], []),
 'recovered': (crash[:-1]+[(4958,4),(4971,4),(4988,4)], ['down cellular6','down cellular','up cellular','up cellular6']),
 'disabled': (crash[:-1]+[(4958,4),(4971,4)], []),
 'rearm': (boot+[(21656,4)], []),
}
for case,(states,expected) in cases.items():
 with TemporaryDirectory() as tmp:
  d=Path(tmp)
  for path in ('etc/q10','sys/kernel/ccci','tmp/q10','proc','var/lock'):
   (d/path).mkdir(parents=True)
  guard=d/'etc/q10/md-reboot.used'
  if case in ('guard','rearm'):guard.write_text('previous\n')
  if case=='optout':(d/'etc/q10/no-md-reboot').touch()
  if case=='upgrade':(d/'tmp/q10-update/lock').mkdir(parents=True)
  (d/'tmp/q10/modem-timeline').write_text('4886.03 fsd integrity-failed attempt=1\n')
  body=base.replace('/sbin/reboot','mock_restart').replace('/usr/sbin/q10-data','mock_data')
  for path in ['/tmp/','/var/','/proc/','/sys/','/etc/']:
   body=body.replace(path,tmp+path)
  assert '/sbin/' not in body
  mocks=r'''
log(){ echo "$*" >>events; }
sync(){ :; }
mock_restart(){ log reboot; }
logger(){ :; }
mock_data(){ [ "$case" != disabled ]; }
ifdown(){ log down "$1"; }
ifup(){ log up "$1"; }
uci(){ case "$3" in network.cellular.proto) echo q10cell;; esac; }
pidof(){
 case "$1" in
  ccci_mdinit|ccci_fsd) [ "$case" != no_fsd ];;
  nandwrite) [ "$case" = flash ];;
  *) return 1;;
 esac
}
dmesg(){
 echo '[ 1.22] [ccci1/fsm]fatal error code 1,2,3 = [0x0000001D, 0xdead, 0xbeef]'
 echo 'other private data'
}
sleep(){
 [ "$1" = 3 ] || return 0
 read -r t s || return 1
 echo "md1:$s | md2:n/a" >sys/kernel/ccci/boot
 echo "$t.00 99" >proc/uptime
}
'''
  (d/'events').touch()
  script='case='+case+'\n'+mocks+body
  result=subprocess.run(['sh','-c',script],input=''.join('%s %s\n'%v for v in states),
                        cwd=d,text=True,capture_output=True,timeout=5)
  events=(d/'events').read_text().splitlines()
  assert result.returncode==0 and expected==events,(case,events,result.stderr)
  if case=='lab41':
   data=guard.read_text()
   assert '0x0000001D' in data and 'dead' not in data and 'private' not in data and 'integrity-failed' in data
  if case=='rearm':assert not guard.exists() and (d/'etc/q10/md-last-failure').is_file()
  if case=='guard':assert guard.read_text()=='previous\n'
  print("PASS",case)
