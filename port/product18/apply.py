from pathlib import Path
import shutil,sys,json
src=Path(__file__).resolve().parent
r=Path(sys.argv[1])
v='www/luci-static/resources/view/'
def edit(name,a,b):
 p=r/name
 s=p.read_text()
 assert s.count(a)==1,(name,a)
 p.write_text(s.replace(a,b))
def fragment(name):return (src/name).read_text()
edit('etc/q10/features-version','P17','P18')
edit('etc/q10-build.json','PRODUCT17','PRODUCT18')
assert not (r/'lib/q10/q10-cell-private.tar.gz').exists()
assert not list((r/'etc/dropbear').glob('*host_key'))
shutil.copy2('q10-image',r/'usr/libexec/q10-image')
shutil.copy2(src/'about.js',r/v/'q10/about.js')
shutil.copy2(src/'radio.lua',r/'usr/lib/q10/q10-bearer.lua')
p=r/v/'system/flash.js'
s=p.read_text()
a=s.index(' apply.onclick=async()=>{')
b=s.index(" return E('div',{},[E('h2',{},['Q10 本地升级'])",a)
p.write_text(s[:a]+fragment('upgrade-ui.js')+'\n'+s[b:])
edit(v+'system/flash.js',"if(r.code!==0)throw new Error(r.stderr||r.stdout||'操作未完成，请检查存储空间和镜像');",
 "if(r.code!==0){const e=new Error(r.stderr||r.stdout||'操作未完成，请检查存储空间和镜像');e.preflight=Number.isInteger(r.code);throw e;}")
u='usr/libexec/q10-update'
edit(u,' ready)', ''' phase)
 if [ -f "$d/phase" ];then cat "$d/phase"
 elif [ -d "$d/lock" ];then echo BUSY
 else echo IDLE;fi
 exit;;
 ready)''')
edit(u,'rm -f "$d/part" "$d/image.ubi"','rm -f "$d/phase" "$d/part" "$d/image.ubi"')
edit(u,' stamp=$(', ' rm -f "$d/phase"\n stamp=$(')
edit(u,' sleep 3\n /sbin/sysupgrade -n "$d/image.ubi" || { rm',' sleep 3\n echo WRITING >"$d/phase"\n /sbin/sysupgrade -n "$d/image.ubi" || { echo FAILED >"$d/phase"; rm')
acl=r/'usr/share/rpcd/acl.d/luci-q10-upgrade.json'
j=json.loads(acl.read_text())
j['luci-q10-upgrade']['write']['file']['/usr/libexec/q10-update phase']=['exec']
acl.write_text(json.dumps(j))
edit('usr/lib/q10/q10-call.lua',""" local cireg=run('timeout 20 '..CLI.." --at_cmd 'AT+CIREG?'")""",r""" local sample=run('timeout 20 '..CLI.." --at_cmd 'AT+CIREG?' --at_cmd 'AT+COPS?' --at_cmd 'AT+C5GREG?' --at_cmd 'AT+CEREG?'")
 local cireg=sample:match('[^\r\n]*%+CIREG:[^\r\n]+') or ''
 current.bearer=dofile('/usr/lib/q10/q10-bearer.lua').parse(sample)""")
dial=v+'q10/dial.js'
edit(dial,"  var panel=E('section'",fragment('voice-ui.js')+"\n  var panel=E('section'")
edit(dial,"E('strong',{},'最近拨号'),history","bearer,E('strong',{},'最近拨号'),history")
edit(dial,'if(ending)return;','if(ending)return;\n    updateBearer(r);')
