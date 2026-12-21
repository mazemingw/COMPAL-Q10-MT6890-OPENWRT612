from pathlib import Path as P
import json,hashlib,shutil,sys,os
root=P(sys.argv[1]);work=P(sys.argv[2]);src=P(__file__).resolve().parent
def put(path,data,mode=0o644):
 path=path.lstrip('/')
 for r in [root,work/'files']:
  p=r/path;p.parent.mkdir(parents=True,exist_ok=True)
  if isinstance(data,bytes):p.write_bytes(data)
  else:p.write_text(data)
  p.chmod(mode)
def js(path,obj):put(path,json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def file(path,name,mode=0o644):put(path,(src/name).read_bytes(),mode)
def hash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v='www/luci-static/resources/'
for n in ['files','flow','terminal']:file(v+'view/q10/'+n+'.js',n+'.js')
file('etc/init.d/q10-terminal','q10-terminal',0o755)
file('usr/libexec/q10-flow','q10-flow',0o755)
put('usr/libexec/q10-transfer',P('q10-transfer').read_bytes(),0o755)
acl={}
menu={}
for name,route,title,order in [('files','system','文件传输',44),('terminal','system','命令行终端',45),('flow','network','流量加速',48)]:
 key='luci-q10-'+name
 menu['admin/'+route+'/q10-'+name]=dict(title=title,order=order,action={'type':'view','path':'q10/'+name},depends={'acl':[key]})
 acl[key]=dict(description=title)
def grant(name,mode,cmds):
 acl['luci-q10-'+name][mode]=dict(ubus={'file':['exec']},file={c:['exec'] for c in cmds})
grant('files','read',['/usr/libexec/q10-transfer list'])
grant('files','write',['/usr/libexec/q10-transfer '+x+' *' for x in ('digest','remove','local','install')])
acl['luci-q10-files']['write'].update({'cgi-io':['upload']})
acl['luci-q10-files']['write']['file']['/tmp/q10-transfer/*']=['write']
grant('terminal','read',['/etc/init.d/q10-terminal running'])
grant('terminal','write',['/etc/init.d/q10-terminal start *','/etc/init.d/q10-terminal stop'])
grant('flow','read',['/usr/libexec/q10-flow'])
acl['luci-q10-flow']['read']['uci']=['firewall']
acl['luci-q10-flow']['write']={'uci':['firewall']}
js('usr/share/luci/menu.d/luci-app-q10-extra.json',menu)
js('usr/share/rpcd/acl.d/luci-app-q10-extra.json',acl)
# The system terminal uses ttyd with a time limit and local address restriction.
js('usr/share/luci/menu.d/luci-app-ttyd.json',{})
put('etc/config/ttyd',"config ttyd\n option enable '0'\n option command '/bin/login'\n option interface '@lan'\n",0o600)
p='usr/share/luci/menu.d/luci-app-ddns.json'
cfg=json.loads((root/p).read_text());cfg['admin/services/ddns']['title']='动态 DNS（DDNS）'
js(p,cfg)
p='etc/config/ddns'
text=(root/p).read_text().replace('"wan6"','"cellular6"').replace('"wan"','"cellular"')
for family in ['ipv4','ipv6']:
 k='config service "myddns_'+family+'"'
 text=text.replace(k,k+'\n\toption enabled "0"')
put(p,text,0o600)
for n,t in [('S95ddns','ddns'),('K10ddns','ddns')]:
 p=root/'etc/rc.d'/n
 if not p.is_symlink():p.symlink_to('../init.d/'+t)
logfn="""E('button',{type:'button',class:'btn cbi-button cbi-button-action',style:'min-height:40px;margin:6px 10px 6px 0',click:()=>{
 const log=document.getElementById('syslog');
 if(!log||!log.value){ui.addNotification(null,E('p',{},['当前没有可下载的日志']));return}
 const file=new Blob(['\\ufeff',log.value,'\\n'],{type:'text/plain;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(file);
 a.download='Q10-TYPE-'+new Date().toISOString().slice(0,19).replace(/:/g,'-')+'Z.txt';
 document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}},['下载日志'])"""
before=[]
for path,typ in [('tools/views.js','system'),('view/status/dmesg.js','kernel')]:
 p=v+path
 before.append(hash(root/p)+'  '+p)
 s=(root/p).read_text()
 assert s.count('[scrollDownButton]')==1
 put(p,s.replace('[scrollDownButton]','['+logfn.replace('TYPE',typ)+',scrollDownButton]'))
(work/'log-base').write_text('\n'.join(before)+'\n')
put('etc/q10/features-version','P14\n')
for p in [root/'etc/apk/cache',root/'tmp/cache/apk',root/'tmp/log/apk.log']:
 if p.is_symlink():continue
 if p.is_dir():shutil.rmtree(p)
 elif p.is_file():p.unlink()
assert (root/'lib/q10/q10-cell-common.tar.gz').is_file() and not (root/'lib/q10/q10-cell-private.tar.gz').exists()
assert not list((root/'etc/dropbear').iterdir())
assert (root/'usr/share/ddns/default/aliyun.com.json').exists()
assert (root/'usr/bin/ttyd').exists()
assert 'enable' in (root/'etc/config/ttyd').read_text()
print('Q10_P14_OVERLAY_OK')
