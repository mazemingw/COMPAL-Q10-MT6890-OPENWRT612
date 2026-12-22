from pathlib import Path
import subprocess,tempfile,os,json
out=Path('out/lab43').resolve()
src=Path('port/lab43').resolve()
r=Path((out/'last').read_text().strip())/'root'
q=['qemu-aarch64','-L',r]
env=dict(os.environ,LUA_PATH=str(r/'usr/lib/lua/?.lua'),LUA_CPATH=str(r/'usr/lib/lua/?.so'))
cmd=q+[r/'usr/bin/lua5.1']
subprocess.run(cmd+[src/'test-sms.lua',r/'usr/lib/q10/q10-sms.lua'],env=env,check=True)
subprocess.run(cmd+['-e','assert(loadfile("'+str(r/'usr/lib/q10/q10-history.lua')+'"))'],env=env,check=True)
acl=json.loads((r/'usr/share/rpcd/acl.d/luci-app-q10.json').read_bytes())['luci-app-q10']
assert 'sms_sync' not in acl['read']['ubus']['q10'] and 'sms_sync' in acl['write']['ubus']['q10']
assert 'sms_delete' not in acl['write']['ubus']['q10']
assert 'sms_page' in acl['read']['ubus']['q10']
assert 'command /usr/libexec/q10-ppe-control daemon' in (r/'etc/init.d/q10-services').read_text()
assert (r/'usr/libexec/q10-ppe-control').read_bytes()==(src/'ppe-control').read_bytes()
assert 'ppe_sample' in acl['read']['ubus']['q10']
assert not {'ppe_start','ppe_pause'} & set(acl['write']['ubus']['q10'])
assert 'q10ppe' not in (r/'etc/config/firewall').read_text()
assert "option flow_offloading_hw '0'" in (r/'etc/config/firewall').read_text()
assert "option flow_offloading '1'" in (r/'etc/config/firewall').read_text()
assert 'Hardware flow offloading' not in (r/'www/luci-static/resources/view/firewall/zones.js').read_text()
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);exe=d/'history'
 def build(flag):
  subprocess.run(['aarch64-linux-gnu-gcc','-static','-Os','-I',out,'-DDB_PATH="'+str(d/'history.db')+'"',*flag,src/'history.c',out/'sqlite3.o','-lm','-o',exe],check=True)
 def db(op,data):
  res=subprocess.run(q+[exe,op],input=json.dumps(data).encode('utf8'),capture_output=True)
  return json.loads(res.stdout)
 row=dict(kind='received',number='+12345',text='你好',time='2026-12-21 10:11:00',ref='e'*64)
 build([])
 assert db('save',[row])['ok'] and 'error' in db('verify',row) # test FS is not UBIFS
 build(['-DQ10_TEST_DB'])
 assert db('verify',row)['ok']
 assert db('save',[row])['ok'] and len(db('page',{'before':0})['items'])==1
 assert 'error' in db('verify',dict(row,text='changed'))
 identity=dict(kind='received',id=1)
 assert db('delete',identity)['ok'] and 'error' in db('verify',row)
 assert db('page',{'before':0})['items'][0]['removed']==1
 assert db('restore',identity)['ok'] and db('verify',row)['ok']
 assert db('save',[{'kind':'call','number':'123'}]*2010)['ok'] and db('verify',row)['ok']
 assert db('save',[{'kind':'sent','text':'test'}]*40)['ok']
 items=db('page',{'before':0})['items'];assert len(items)==32
 assert len(db('page',{'before':items[-1]['id']})['items'])==9
 assert db('delete',identity)['ok'] and db('purge',identity)['ok']
 assert 'error' in db('restore',identity) and 'error' in db('verify',row)
print('LAB43_SMS_OK')
