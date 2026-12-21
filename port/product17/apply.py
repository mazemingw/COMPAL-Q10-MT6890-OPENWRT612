from pathlib import Path
import json,sys,shutil,hashlib
s=Path(__file__).resolve().parent
r=Path(sys.argv[1])
def edit(p,a,b):
 f=r/p;v=f.read_text();assert a in v,(p,a);f.write_text(v.replace(a,b))
def save(p,data):
 (r/p).write_text(json.dumps(data,ensure_ascii=False,indent=2))
def load(p):return json.loads((r/p).read_text())
def copy(src,target,mode=0o644):
 f=r/target;shutil.copyfile(s/src,f);f.chmod(mode)
def menu(name,title,parent,order):
 save('usr/share/luci/menu.d/luci-app-q10-'+name+'.json',{'admin/'+parent+'/q10-'+name:{'title':title,'order':order,'depends':{'acl':['luci-app-q10']},'action':{'type':'view','path':'q10/'+name}}})
assert (r/'lib/q10/kernelrelease').read_text().strip()=='6.12.118-q10-openwrt-nvmex-P16'
shutil.copy2('q10_power.ko',r/'lib/q10/q10_power.ko')
shutil.copy2('q10-image',r/'usr/libexec/q10-image')
m=r/'lib/q10'
mods=sorted(m.glob('*.ko'));assert len(mods)==21
(m/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in mods))
edit('etc/q10/features-version','P16','P17')
meta=load('etc/q10-build.json');meta.update(stage='PRODUCT17');save('etc/q10-build.json',meta)
assert not (m/'q10-cell-private.tar.gz').exists() and not list((r/'etc/dropbear').iterdir())
v='www/luci-static/resources/view/'
for name in ['bands','power','dial','air6','about']:copy(name+'.js',v+'q10/'+name+'.js')
copy('battery.js',v+'status/include/16_q10_battery.js')
copy('power.lua','usr/lib/q10/q10-power.lua')
copy('q10-charge','usr/sbin/q10-charge',0o755)
(r/'etc/config/q10power').write_text("config supply 'main'\n option mode 'normal'\n option low '50'\n option high '80'\n")
edit('etc/init.d/q10-services',' procd_open_instance charge',''' procd_open_instance supply
 procd_set_param command /bin/sh -c 'for n in 1 2 3 4 5 6; do lua /usr/lib/q10/q10-power.lua start && exit 0; sleep 5; done; exit 1'
 procd_set_param stderr 1
 procd_close_instance
 procd_open_instance charge''')
rpc='usr/libexec/rpcd/q10'
edit(rpc,'"power":{}','"power":{},"power_config":{},"power_set":{"mode":"String","low":0,"high":0},"rat_set":{"mode":"String"}')
edit(rpc,' control_status)',""" power_config) exec lua /usr/lib/q10/q10-power.lua get;;
 power_set) exec flock -w 5 /var/lock/q10-power.lock lua /usr/lib/q10/q10-power.lua save;;
 rat_set) /usr/sbin/q10-control rat;;
 control_status)""")
acl='usr/share/rpcd/acl.d/luci-app-q10.json'
a=load(acl);g=a['luci-app-q10']
g['read']['ubus']['q10'].append('power_config')
g['write']['ubus']['q10']+=['power_set','rat_set']
save(acl,a)
ctl='usr/lib/q10/q10-control.lua'
edit(ctl,'function C.status()', (s/'rat.lua').read_text()+'\nfunction C.status()')
edit(ctl,'return {supported=', 'return {rat=getrat(),supported=')
menu('power','供电管理','system',45)
menu('air6','Air6 控制台','services',5)
# Embed the signed Q10 path as a separate function. Retain native backup and restore.
fp=r/v/'system/flash.js'
flash=fp.read_text()
u=r/v/'q10/upgrade.js'
js=u.read_text()
js=js[js.index('async function call'):js.index(' },handleSave:null')]
js=js.replace('return view.extend({\n render(){','')
assert 'return view.extend' not in js
flash=flash[:flash.index('handleSysupgrade(storage_size')]+flash[flash.index('handleBackupList(ev){'):]
i=flash.index("o=s.option(form.SectionValue,'actions',form.NamedSection,'actions','actions',_('Flash new firmware image')")
flash=flash[:i]+flash[flash.index("s=m.section(form.NamedSection,'config'",i):]
flash=flash.replace("'require view';","'require view';'require request';")
flash=flash.replace('const isReadonlyView=',"function signedUpgrade(){\n"+js+"\n}\nconst isReadonlyView=")
assert 'return m.render();' in flash
flash=flash.replace('return m.render();',"return m.render().then(node=>E('div',{},[node,isReadonlyView?null:signedUpgrade()]));")
assert 'handleSysupgrade' not in flash and 'sysupgrade-compatible' not in flash
fp.write_text(flash);u.unlink()
menu_path='usr/share/luci/menu.d/luci-mod-system.json'
j=load(menu_path);j['admin/system/flash']['title']='备份与更新';save(menu_path,j)
(r/'usr/share/luci/menu.d/luci-app-q10-upgrade.json').unlink()

for name in ['q10-sim-diag','q10-sim-watch']:copy(name,'usr/sbin/'+name,0o755)
# FG360 check_ia: a positive rat_type calls nw_set_reg(), undoing the user's RAT selection.
edit('lib/netifd/proto/q10cell.sh','--check_ia "$apn" 21 ','--check_ia "$apn" 0 ')
edit(v+'q10/overview.js',"   Object.keys(rows).forEach",'''   if(/STATE_(OFF)?EMPTY|NOT_INSERTED/.test(s.sim||'')){
    s.registration=s.registration||'未检测到 SIM，暂无法注册';
    s.state='未检测到 SIM · 请断电检查卡槽与卡片，识别后自动重拨';
   }else if(s.state==='sim_locked')s.state='SIM 已锁定，请检查 PIN / PUK 或卡片限制';
   Object.keys(rows).forEach''')
