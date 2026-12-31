"""Lab91 device-free regression tests. No active network or real AP writes."""
from pathlib import Path
import subprocess,tempfile,os,time,sys,json
src=Path(__file__).resolve().parent
def run(*args,**kw):
 return subprocess.run(args,check=True,text=True,**kw)

with tempfile.TemporaryDirectory() as temp:
 t=Path(temp)
 # Compile real code, changing only the three roots for the simulation.
 for p in ['ram','proc']: (t/p).mkdir()
 (t/'ram/timeline').write_text('ap_tx=666 ap_errors=8\n'*1300)
 (t/'proc/q10_ppe_status').write_text('secret=1234 hard_drop=12 wifi_busy=4 recent6=77 retired6=6 usb_sw=42\n')
 (t/'proc/uptime').write_text('444.44 800.00\n')
 (t/'proc/q10_ppe_faults').write_text('event age_ms code\n1 1023 11\n')
 exe=t/'diag'
 run('aarch64-linux-gnu-gcc','-Os','-static',src/'diag.c','-o',exe,*[
  '-D'+a+'="'+str(t/b)+'"' for a,b in [('STORE','logs'),('RAM','ram'),('PROC','proc'),('POWER','ram')]])
 def check(op,rc=0):
  v=subprocess.run(['qemu-aarch64',exe,op],capture_output=True,text=True)
  assert v.returncode==rc,(op,v)
  return v.stdout
 assert 'flash_active=1' in check('init')
 log=t/'logs'
 started=(log/'start').read_text()
 (t/'ram/port').write_text('profile=p16\nstrategy=official54\nbase_ok=1\nqc_verified=0\nvsys_mv=4030\n')
 (t/'ram/telemetry').write_text('vbus_uv=5000000\nsecret=1234\n')
 check('power')
 data=(log/'power.csv').read_text()
 assert 'official54,1' in data and '4030' in data and '5000000' in data and 'secret' not in data
 with (log/'power.csv').open('a') as f:f.write('broken')
 check('power')
 assert 'broken' not in (log/'power.csv').read_text()
 check('init')
 assert started==(log/'start').read_text()
 for kind in ['ppe','wifi','load','usb','cell']:
  for _ in range(6):check(kind)
  assert len(list(log.glob(kind+'-*.log')))==4
 for p in log.glob('*.log'):
  data=p.read_text()
  assert 0<p.stat().st_size<=32768 and (p.stat().st_mode&0o777)==0o600
  assert 'secret' not in data and 'hard_drop 12' in data and '1 1023 11' in data
  assert 'ap_tx=666' in data and 'recent6 77' in data and 'retired6 6' in data and 'usb_sw 42' in data
 (log/'start').write_text(str(int(time.time())-86401))
 assert 'flash_active=0' in check('init')
 check('ppe',2);check('power',2)
 check('on');check('load');check('off');check('wifi',2)
 assert 'flash_active=0' in check('init')
 (log/'start').write_text(str(int(time.time())+900))
 check('load',2)
 if len(sys.argv)>1:
  root=Path(sys.argv[1]).resolve()
  f=t/'diag.lua'
  f.write_text((root/'usr/lib/q10/diag.lua').read_text().replace('/etc/q10/lab91-diag/',str(log)+'/'))
  def read(part):
   env=dict(os.environ,LUA_CPATH=str(root)+'/usr/lib/lua/?.so;;')
   return json.loads(subprocess.check_output(['qemu-aarch64','-L',root,root/'usr/bin/lua5.1',f],text=True,input=json.dumps(dict(part=part)),env=env))
  assert read(33)['error'] and read(-1)['error'] and read(32)['waiting']
  assert read(16)['data']==(log/'power.csv').read_text()
  check('on');assert 86380<=read(32)['remaining']<=86400
  check('off');assert read(32)['remaining']==0
 print('PASS Lab91 storage ARM64, rotation, mode, filter, expiry, rollback, reboot, off')
