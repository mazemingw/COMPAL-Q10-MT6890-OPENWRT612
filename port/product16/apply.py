import hashlib,shutil,json,sys
from pathlib import Path as P
src=P(__file__).resolve().parent
r=P(sys.argv[1])
old='6.12.118-q10-openwrt-product2'
new='6.12.118-q10-openwrt-nvmex-P16'
def put(path,s,mode=0o644):
 p=r/path;p.parent.mkdir(exist_ok=True,parents=True);p.write_text(s);p.chmod(mode)
def edit(path,a,b):
 p=r/path;s=p.read_text();assert a in s,(p,a);p.write_text(s.replace(a,b))
def cut(path,a,b,v):
 p=r/path;s=p.read_text();p.write_text(s[:s.index(a)]+v+s[s.index(b,s.index(a)):])
for p in (r/'usr/sbin').glob('q10-*'):
 if p.is_file() and not p.is_symlink() and b'-q10-openwrt-product2' in p.read_bytes():
  assert p.read_bytes().startswith(b'#!'),p
  p.write_text(p.read_text().replace('-q10-openwrt-product2','-q10-openwrt-nvmex-P16'))
base=r/'lib/q10'
for p in base.glob('*.ko'):
 if not (P('modules')/p.name).exists():
  assert p.stem in ('q10_pmt_ro','q10_pmt_store','q10_nandx_ro','q10_nandx_store')
  p.unlink()
for p in P('modules').glob('*.ko'):
 assert ('vermagic='+new+' ').encode() in p.read_bytes(),p
 shutil.copy2(p,base/p.name)
put('lib/q10/kernelrelease',new+'\n')
mods=sorted(base.glob('*.ko'));assert len(mods)==21
put('lib/q10/SHA256SUMS',''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in mods))
for n in [old,'6.12.118-q10-openwrt-product1']:
 p=r/'lib/modules'/n
 assert all(f.is_symlink() for f in p.iterdir())
 shutil.rmtree(p)
m=r/'lib/modules'/new;m.mkdir()
for p in mods:(m/p.name).symlink_to('../../q10/'+p.name)
put('etc/q10/features-version','P16\n')
meta=json.loads((r/'etc/q10-build.json').read_text())
meta.update(stage='PRODUCT16',kernel=new,private_device_data=False,author='酷安@NVMEX夜莺',website='nvmex.xn',gateway='192.168.77.1',mihomo='1.19.35')
put('etc/q10-build.json',json.dumps(meta,ensure_ascii=False,indent=2))
shutil.copy2('q10-image',r/'usr/libexec/q10-image')
shutil.copy2('q10-voice',r/'usr/sbin/q10-voice')
cut('etc/config/network',"config interface 'usb'","config device","")
edit('etc/config/network'," option bridge_empty '1'"," option bridge_empty '1'\n list ports 'usb0'")
edit('etc/config/network'," list ipaddr '192.168.78.1/24'\n list ipaddr '192.168.79.1/24'"," list ipaddr '192.168.77.1/24'")
cut('etc/config/dhcp',"config dhcp 'usb'","config dhcp 'cellular'","")
edit('etc/config/firewall'," list network 'usb'\n","")
edit('etc/config/nlbwmon',"\tlist local_network 'usb'\n","")
cut('etc/init.d/q10-hardware',' case "$(uci',' /usr/sbin/q10-wifi-driver-up','')
edit('etc/hotplug.d/dhcp/91-q10-usb','if [ "$DNSMASQ_INTERFACE" = usb0 ];then','if [ "$DNSMASQ_INTERFACE" = br-lan ] && [ "$MACADDR" = 02:68:90:10:00:02 ];then')
edit('etc/init.d/q10-services',' /usr/sbin/q10-host-lan',''' procd_open_instance charge
 procd_set_param command /usr/sbin/q10-charge
 procd_set_param stderr 1
 procd_close_instance
 /usr/sbin/q10-host-lan''')
put('usr/sbin/q10-charge',(src/'q10-charge').read_text(),0o755)
put('usr/sbin/q10-traffic',(src/'traffic').read_text(),0o755)
edit('usr/libexec/rpcd/q10','"phone":{}','"traffic":{},"phone":{}')
edit('usr/libexec/rpcd/q10',' ports) exec',' traffic) exec /usr/sbin/q10-traffic;;\n ports) exec')
edit('usr/libexec/rpcd/q10','for name in usb lan cellular','for name in lan cellular')
edit('usr/share/rpcd/acl.d/luci-app-q10.json','"phone",','"phone","traffic",')
put('usr/share/luci/menu.d/luci-app-q10-about.json',json.dumps({'admin/system/q10-about':{'title':'关于','order':98,'action':{'type':'view','path':'q10/about'}}},ensure_ascii=False))
ui='www/luci-static/resources/'
view=ui+'view/q10/'
for n in ['bands','dial','sms','about']:put(view+n+'.js',(src/(n+'.js')).read_text())
put(ui+'q10-phone-header.js',(src/'q10-phone-header.js').read_text())
cut(view+'overview.js',"   if(location.hostname","   Object.keys(rows)","")
edit(view+'overview.js',"['usb','lan','cellular'","['lan','cellular'")
edit(view+'overview.js',"['usb','USB 管理'],['lan','无线局域网']","['lan','LAN · USB 与无线']")
edit(view+'upgrade.js',",'192.168.78.1','192.168.79.1'",'')
edit(ui+'view/status/include/16_q10_battery.js',"if(r.charging)row('PMIC 充电输入',r.input_voltage_v.toFixed(2)+' V · '+r.input_current_a.toFixed(2)+' A · '+r.input_power_w.toFixed(2)+' W');","""if(r.vbus_uv>0){
 const v=r.vbus_uv/1e6,i=r.ibus_ua/1e6;
 row('USB 输入实测',v.toFixed(2)+' V · '+i.toFixed(2)+' A · '+(v*i).toFixed(2)+' W');
 row('输入电压档位',v>=8.1&&v<=9.9?'9 V':v>=4.5&&v<=5.5?'5 V':'其他');
 }""")
assert not (base/'q10-cell-private.tar.gz').exists() and not list((r/'etc/dropbear').iterdir())
assert not any(b'openwrt-product2' in p.read_bytes() for p in (r/'usr/sbin').glob('q10-*') if p.is_file())

