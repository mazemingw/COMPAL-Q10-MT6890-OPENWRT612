import tempfile,subprocess
from pathlib import Path
auto=Path('q10-autostart').read_text()
assert auto.index('timeout -s KILL 30')<auto.index('q10-modem-pmic-probe')<auto.index('q10-modem-ram-start')
init=Path('init').read_text()
assert init.index('fail board')<init.index('ubifs_mount')<init.index('echo defer')<init.index('exec switch_root')
assert 'q10_power.ko' not in Path('q10-hardware').read_text()
with tempfile.TemporaryDirectory() as tmp:
 f=Path(tmp)/'port'
 script=Path('q10-wait-power').read_text().replace('/sys/bus/i2c/devices/4-005b/q10_power/port',str(f))
 for presence,ok,wanted,wait in [(1,0,'battery',0),(0,1,'verified-9v',0),(0,0,'timeout',30),(-1,0,'unknown',2),(0,2,'verified-9v',4)]:
  f.write_text('presence=%s\nsupply_ok=%s\nevent=foo\n'%(presence,ok))
  mock='sleep(){ echo tick >&2; if [ "$n" = 4 ] && [ "%s" = 2 ];then printf "presence=0\\nsupply_ok=1\\n" >"$p";fi; }\n'%ok
  r=subprocess.run(['sh','-s'],input=mock+script,capture_output=True,text=True,check=True)
  assert r.stdout.strip()==wanted and len(r.stderr.splitlines())==wait,(r,wanted,wait)
print('Lab26 modem power tests passed')

