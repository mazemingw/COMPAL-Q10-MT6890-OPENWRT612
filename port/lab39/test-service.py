"""Exercise the production procd helper under a fake root. No hardware used."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, subprocess, os
src=Path(__file__).with_name('q10-dvfs').read_text()
for case,expected in dict(orderly='running',stale='running',a='ready',b='ready',unknown='firmware',wrong='firmware',
 missing='platform',disabled='disabled',dirty='recovery',hot='warm',bad_rate='clock',
 load_failure='failed',stall='failed',interrupted='starting',other='occupied').items():
 with TemporaryDirectory() as tmp:
  root=Path(tmp)
  def put(file,data):
   p=root/file.lstrip('/')
   p.parent.mkdir(parents=True,exist_ok=True)
   p.write_text(str(data)+'\n')
   return p
  cfg='/etc/q10/'
  p='/sys/devices/system/cpu/cpufreq/policy0'
  m='/sys/module/q10_dvfs/parameters'
  (root/'etc/q10').mkdir(parents=True)
  slot=case if case in ('b','unknown') else 'a'
  put('/proc/sys/kernel/random/boot_id','boot1')
  put('/proc/cmdline','console=test bootslot='+slot+' panic=3')
  put('/proc/mtd','mtd22: 00100000 00040000 "mcupm_a"\nmtd34: 00100000 00040000 "mcupm_b"')
  good=b'validated\n'
  put('/dev/mtd'+('34' if slot=='b' else '22')+'ro','invalid' if case=='wrong' else 'validated')
  put('/sys/devices/system/cpu/online','0-2' if case=='missing' else '0-3')
  put('/sys/module/q10_rate/parameters/active_khz',500000 if case=='bad_rate' else 998000)
  for z in [0,1]:put('/sys/class/thermal/thermal_zone%d/temp'%z,50000 if case=='hot' and z else 30000)
  if case=='disabled':put(cfg+'dvfs-off','')
  if case=='dirty':put(cfg+'dvfs-pending','Lab18')
  if case=='other':put(p+'/scaling_driver','other')
  preamble="""
logger(){ :; }
sync(){ :; }
sleep(){
 if [ "$1" = 5 ];then case "$scenario" in orderly|stale) exit 0;;esac;fi
 if [ "$1" = 5 ] && [ "$scenario" = stall ];then echo -34 >"$params/error";fi
}
insmod(){
 [ -f "$flag" ] && [ "$2" = ceiling=15 ] || exit 22
 echo "$*" >> "$dir/calls"
 [ "$scenario" != interrupted ] || exit 0
 [ "$scenario" != load_failure ] || return 1
 mkdir -p "$params" "$policy"
 echo q10-mcupm >"$policy/scaling_driver"
 echo Y >"$params/ready"
 echo 0 >"$params/error"
 echo 3 >"$params/confirmed"
}
"""
  s=src.replace('6fcce925ff50cf8b6473f1c2f1236e479c3a2ecf18e487f12863673ab01236a8',hashlib.sha256(good).hexdigest())
  for folder in ['etc/','proc/','dev/mtd','lib/q10','tmp/q10']:
   s=s.replace('/'+folder,str(root)+'/'+folder)
  s=s.replace(' /sys/', ' '+str(root)+'/sys/').replace('=/sys/','='+str(root)+'/sys/').replace('"/sys/','"'+str(root)+'/sys/')
  f=put('run.sh',preamble+s)
  def run(*cmd):
   return subprocess.check_output(['sh',str(f),*cmd],env=dict(os.environ,scenario=case),text=True,timeout=6)
  run('auto')
  run('auto')
  res=run('status').splitlines()[0]
  assert res==expected,(case,res,expected)
  calls=root/'tmp/q10/calls'
  assert (len(calls.read_text().splitlines()) if calls.exists() else 0)==int(expected in ('ready','failed','starting','running'))
  assert (root/'etc/q10/dvfs-pending').exists()==(expected in ('recovery','failed','starting','running'))
  if case=='stale':put('/proc/sys/kernel/random/boot_id','boot2')
  run('clean-stop')
  assert (root/'etc/q10/dvfs-pending').exists()==(case=='stale' or expected in ('recovery','failed','starting'))
  if case=='interrupted':
   (root/'tmp/q10/dvfs-once').rmdir()
   run('auto')
   assert run('status').splitlines()[0]=='recovery'
   assert len(calls.read_text().splitlines())==1
  print('PASS',case,res)
