from pathlib import Path as P
import hashlib,shutil,json,sys
src=P(__file__).resolve().parent
r=P(sys.argv[1]);h=r.parent/'Q10-bridge'
def put(p,v,mode=0o644,bridge=False):
 for base in ([r,h/'files'] if bridge else [r]):
  f=base/p;f.parent.mkdir(parents=True,exist_ok=True)
  if isinstance(v,bytes):f.write_bytes(v)
  else:f.write_text(v)
  f.chmod(mode)
def edit(p,a,b):
 t=(r/p).read_text();assert a in t,p;(r/p).write_text(t.replace(a,b))
def js(p,v):put(p,json.dumps(v,ensure_ascii=False),bridge=True)
assert 'option redirect_https\t0' in (r/'etc/config/uhttpd').read_text()
edit('etc/config/wireless',"htmode 'VHT80'","htmode 'HE80'")
put('etc/init.d/q10-terminal',(src/'q10-terminal').read_bytes(),0o755)
put('www/luci-static/resources/view/q10/terminal.js',(src/'terminal.js').read_bytes())
edit('etc/config/nlbwmon','/var/lib/nlbwmon','/etc/q10/nlbwmon')
edit('etc/config/nlbwmon','commit_interval 24h','commit_interval 1h')
edit('etc/config/nlbwmon',"list local_network 'lan'","list local_network 'lan'\n\tlist local_network 'usb'")
p=r/'etc/config/nlbwmon'
p.write_text('\n'.join(x for x in p.read_text().splitlines() if not ('list local_network' in x and '/' in x))+'\n')
(r/'etc/q10/nlbwmon').mkdir(exist_ok=True)
(r/'etc/rc.d/S60nlbwmon').symlink_to('../init.d/nlbwmon')
put('etc/sysctl.d/92-q10-traffic.conf','net.netfilter.nf_conntrack_acct=1\n')
edit('usr/share/luci/menu.d/luci-app-nlbwmon.json','"Bandwidth Monitor"','"流量统计"')
put('etc/q10/features-version','P15\n')
put('etc/uci-defaults/99-q10-p15',"""#!/bin/sh
uci set uhttpd.main.redirect_https='0'
uci commit uhttpd
if [ "$(uci -q get wireless.radio0.htmode)" = VHT80 ] && [ "$(uci -q get wireless.radio0.dev_ifname)" = uap0 ];then
 uci set wireless.radio0.htmode='HE80'
 uci commit wireless
fi
exit 0
""",0o755)
for file,dest in [('upgrade.js','www/luci-static/resources/view/q10/upgrade.js'),('q10-upgrade','etc/init.d/q10-upgrade'),('q10-update','usr/libexec/q10-update'),('do_stage2','lib/upgrade/do_stage2'),('platform.sh','lib/upgrade/platform.sh')]:
 put(dest,(src/file).read_bytes(),0o644 if file=='upgrade.js' else 0o755,True)
put('usr/libexec/q10-image',P('q10-image').read_bytes(),0o755,True)
js('usr/share/luci/menu.d/luci-app-q10-upgrade.json',{'admin/system/q10-upgrade':{'title':'Q10 本地升级','order':43,'action':{'type':'view','path':'q10/upgrade'},'depends':{'acl':['luci-q10-upgrade']}}})
acl={'cgi-io':['upload'],'ubus':{'file':['exec']},'file':{'/tmp/q10-update/part':['write']}}
for arg in ['ready','append *','verify','apply keep *','apply clean *']:acl['file']['/usr/libexec/q10-update '+arg]=['exec']
js('usr/share/rpcd/acl.d/luci-q10-upgrade.json',{'luci-q10-upgrade':{'description':'Q10 signed system upgrade','read':{'file':{'/etc/q10/features-version':['read']}},'write':acl}})
shutil.copy2(src/'install.sh',h/'install.sh')
(h/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(h))+'\n' for p in sorted((h/'files').rglob('*')) if p.is_file()))
for folder in ['etc/apk/cache','tmp/cache/apk','tmp/log']:
 p=r/folder
 if p.is_dir() and not p.is_symlink():shutil.rmtree(p)
assert not list((r/'etc/dropbear').iterdir())
assert not (r/'lib/q10/q10-cell-private.tar.gz').exists()
assert (r/'lib/q10/q10-cell-common.tar.gz').is_file()
assert (r/'usr/sbin/nlbwmon').exists()

for name,dest in [('q10-sim-watch','usr/sbin/q10-sim-watch'),('usb-dhcp','etc/hotplug.d/dhcp/91-q10-usb'),('usb-peer','usr/sbin/q10-usb-peer')]:
 put(dest,(src/name).read_bytes(),0o755)
edit('usr/libexec/rpcd/q10','  json_add_string usb_mode',"""  json_add_string usb_peer "$(q10-usb-peer)"
  json_add_string usb_mode""")
view='www/luci-static/resources/view/q10/'
edit(view+'overview.js','  function update(s){',"""  function update(s){
   if(location.hostname==='192.168.77.1' && /^已连接/.test(s.usb_peer||'')){
    const ua=navigator.userAgent;
    if(/Windows NT/.test(ua))s.usb_peer='Windows（浏览器推测）· 建议 RNDIS';
    else if(/Macintosh/.test(ua))s.usb_peer='macOS（浏览器推测）· 建议 ECM';
    else if(/Linux/.test(ua)&&!/Android/.test(ua))s.usb_peer='Linux（浏览器推测）· 可选 NCM';
   }""")
edit(view+'overview.js',"group([['usb','USB 管理']","group([['usb_peer','USB 对端'],['usb','USB 管理']")
edit(view+'bands.js',"'require ui';","'require ui';\\n'require poll';".replace('\\n',chr(10)))
edit(view+'bands.js',"  output.setAttribute",(src/'live.js').read_text()+"\\n  output.setAttribute".replace('\\n',chr(10)))
edit(view+'bands.js','    if(v.error)ui.',"    if(!v.error){when.textContent='等待基带重新注册…';setTimeout(refreshLive,2000);}[PLACEHOLDER]    if(v.error)ui.".replace('[PLACEHOLDER]',chr(10)))
