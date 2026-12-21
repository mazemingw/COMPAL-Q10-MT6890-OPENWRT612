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
old='6.12.118-q10-openwrt-nvmex-P16'
new='6.12.118-q10-openwrt-nvmex-P20'
m=r/'lib/q10'
assert not (m/'q10-cell-private.tar.gz').exists() and not list((r/'etc/dropbear').iterdir())
for p in (r/'usr/sbin').glob('q10-*'):
 if p.is_file() and not p.is_symlink() and b'nvmex-P16' in p.read_bytes():
  assert p.read_bytes().startswith(b'#!')
  p.write_text(p.read_text().replace('nvmex-P16','nvmex-P20'))
edit('lib/q10/kernelrelease',old,new)
edit('etc/q10/features-version','P18','P20')
meta=load('etc/q10-build.json');meta.update(stage='PRODUCT20',kernel=new);save('etc/q10-build.json',meta)
mods=sorted(m.glob('*.ko'));assert len(mods)==21
for f in mods:
 x=Path('modules')/f.name
 assert ('vermagic='+new+' ').encode() in x.read_bytes()
 shutil.copy2(x,f)
(r/'lib/modules'/old).rename(r/'lib/modules'/new)
for f in mods:assert (r/'lib/modules'/new/f.name).resolve()==f.resolve()
(m/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in mods))
shutil.copy2('q10-image',r/'usr/libexec/q10-image')
v='www/luci-static/resources/view/'
copy('power.js',v+'q10/power.js')
copy('battery.js',v+'status/include/16_q10_battery.js')
copy('about.js',v+'q10/about.js')
copy('power.lua','usr/lib/q10/q10-power.lua')
for n in ['q10-charge','q10-md-check']:copy(n,'usr/sbin/'+n,0o755)
edit('usr/lib/q10/q10-radio.lua','local mv=r.vbat_uv/1000','local mv=(r.estimated_uv or r.vbat_uv)/1000')
edit('usr/lib/q10/q10-radio.lua','r.percent_estimated=true','r.percent_estimated=true; if r.gauge_soc and r.gauge_soc>=0 and r.gauge_soc<=100 then r.percent=r.gauge_soc;r.percent_estimated=false end')
edit('etc/init.d/q10-services',' procd_set_param command /usr/sbin/q10-charge',' procd_set_param command /usr/sbin/q10-charge\n procd_set_param respawn 3600 5 3')
for f in ['q10-host-lan','q10-usb-peer']:
 edit('usr/sbin/'+f,'dm9601|cdc_ether|cdc_ncm)',"dm9601|cdc_ether|cdc_ncm|rtl8150|pegasus|lan78xx|cdc_eem|sr9700|CoreChips|sr9800|smsc75xx|smsc95xx|'MOSCHIP usb-ethernet driver'|mcs7830|ch9200|aqc111)")
rpc='usr/libexec/rpcd/q10'
edit(rpc,'"power":{}','"power":{},"md_check":{}')
edit(rpc,' power) exec',' md_check) exec /usr/sbin/q10-md-check;;\n power) exec')
acl='usr/share/rpcd/acl.d/luci-app-q10.json'
j=load(acl);j['luci-app-q10']['read']['ubus']['q10'].append('md_check');save(acl,j)
o=v+'q10/overview.js'
edit(o,"  var root=q.page", """  const mdCall=rpc.declare({object:'q10',method:'md_check',expect:{}});
  const info=q.note('只读对比 A/B 基带镜像的两个原始参考片段。不读取设备号码，不写入。');
  const check=q.btn('检查基带固件',async()=>{
   check.disabled=true;info.textContent='正在核对…';
   const names={match:'参考片段一致',different:'参考片段不同，可能为其他版本',geometry:'分区规格不匹配',unknown:'无法读取'};
   try{const x=await mdCall();info.textContent=['a','b'].map(k=>'md1img_'+k+' · '+(names[x[k]]||names.unknown)).join('　/　')}
   catch(e){info.textContent='读取失败'}finally{check.disabled=false}
  });
  var root=q.page""")
edit(o,"   q.panel('快速 AT 命令',","   q.panel('基带固件检查',[info,q.tools([check])]),\n   q.panel('快速 AT 命令',")
edit(o,'外接网卡作为 LAN 使用','支持 RTL8150/8152/8153/8156、ASIX、LAN78xx、SMSC、SR9700/9800、AQC111 等。外接网卡作为 LAN 使用')

# Rollback to the P19 IMEI / 工厂调试 (write IMEI + write-permission patch),
# replacing the P20 identity/verify page.
p19=s.parent/'product1'
menu('imei','IMEI / 工厂调试','services',61)
shutil.copyfile(p19/'q10-imei.js',r/(v+'q10/imei.js'))
shutil.copyfile(p19/'q10-imei',r/'usr/sbin/q10-imei');(r/'usr/sbin/q10-imei').chmod(0o755)
shutil.copyfile(p19/'q10-imei-blk',r/'usr/sbin/q10-imei-blk');(r/'usr/sbin/q10-imei-blk').chmod(0o755)
shutil.copyfile(s.parent/'product12'/'blk_patched.bin',r/'usr/share/q10/blk_patched.bin')
(r/'usr/share/q10/blk_patched.bin').chmod(0o644)
edit(rpc,'"md_check":{}','"md_check":{},"imei_status":{},"imei_write":{"imei":"String"},"imei_apply":{},"imei_rollback":{}')
edit(rpc,' md_check) exec',""" imei_status) exec /usr/sbin/q10-imei status;;
 imei_write) exec /usr/sbin/q10-imei write;;
 imei_apply) exec /usr/sbin/q10-imei apply;;
 imei_rollback) exec /usr/sbin/q10-imei rollback;;
 md_check) exec""")
j=load(acl)
j['luci-app-q10']['read']['ubus']['q10'].append('imei_status')
j['luci-app-q10']['write']['ubus']['q10']+=['imei_write','imei_apply','imei_rollback']
save(acl,j)
