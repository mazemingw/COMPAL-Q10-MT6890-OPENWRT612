import tempfile,subprocess,json
from pathlib import Path
s=Path('port/lab27/ppe-control').read_text()
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'status'; c=Path(tmp)/'control'
 s=s.replace('/proc/q10_ppe_status',str(p)).replace('/proc/q10_ppe_enable',str(c))
 for lab,stage,flow,ft,op,result in [(26,2,0,1,'start','kernel'),(27,4,0,1,'start','1'),(6,2,0,1,'start','kernel'),(27,2,1,1,'start','software'),(27,2,0,0,'start','software'),(27,1,0,1,'start','state'),(27,2,0,1,'start','1'),(27,4,1,0,'pause','0'),(27,2,0,1,'xx','argument')]:
  p.write_text(f'stage={stage} errno=0 med_ready=1 bridge_ifindex=10 binding_enabled=0\nlab={lab} \n')
  c.write_text('')
  r=subprocess.run(['sh','-s','--',op],input=f'uci(){{ echo {flow}; }}\nnft(){{ return {ft}; }}\n'+s,capture_output=True,text=True,check=True)
  j=json.loads(r.stdout)
  assert (c.read_text().strip() if j['ok'] else j['reason'])==result,(op,r)
  if not j['ok']:assert not c.read_text()
 print('9 control scenarios OK')
