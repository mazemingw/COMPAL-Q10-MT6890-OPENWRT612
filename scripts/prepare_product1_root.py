"""Assemble product1 over the isolated package staging tree. Run on Linux."""
from pathlib import Path
import json, shutil, hashlib, gzip, zipfile, re, os
R=Path(__file__).resolve().parents[1];root=R/os.environ.get('Q10_ROOT_TREE','out/product1-root/root');src=R/'port/product1';mods=R/os.environ.get('Q10_KERNEL_OUTPUT','out/product1-kernel')
release=(mods/'kernelrelease').read_text().strip()
assert root.is_dir() and (root/'usr/bin/wg').exists()
def put(name,data,mode=0o644):
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
 if p.is_symlink():p.unlink()
 p.write_bytes(data.encode() if isinstance(data,str) else data);p.chmod(mode)
def cp(name,dest,mode=0o755):put(dest,(src/name).read_bytes(),mode)
for p in (root/'usr/sbin').glob('q10-*'):
 if p.is_file():
  try:s=p.read_text()
  except UnicodeDecodeError:continue
  suffix=release[release.index('-q10-openwrt-'):]
  s=re.sub(r'-q10-openwrt-(?:store1|product\d+)',suffix,s)
  p.write_text(s);p.chmod(0o755)
# Apply only the declarative alternatives manifests; no package service starts.
alternatives={}
for manifest in (root/'lib/apk/packages').glob('*.alternatives'):
 for entry in manifest.read_text().split():
  priority,name,target=entry.split(':',2)
  if name not in alternatives or int(priority)>alternatives[name][0]:alternatives[name]=(int(priority),target)
for name,(_,target) in alternatives.items():
 p=root/name.lstrip('/');p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists() or p.is_symlink():p.unlink()
 p.symlink_to(target)
# FRP post-install account creation is performed offline without executing daemons.
passwd=(root/'etc/passwd').read_text();group=(root/'etc/group').read_text()
used={int(x.split(':')[2]) for x in (passwd+group).splitlines() if len(x.split(':'))>2 and x.split(':')[2].isdigit()}
for name in ['frpc','frps']:
 if not any(x.startswith(name+':') for x in passwd.splitlines()):
  uid=next(i for i in range(453,600) if i not in used);used.add(uid)
  passwd+=f'{name}:x:{uid}:{uid}:{name}:/var/run/{name}:/bin/false\n';group+=f'{name}:x:{uid}:\n'
put('etc/passwd',passwd);put('etc/group',group)
# Store1 package payload contains only verified per-device private modem data.
for p in mods.glob('*.ko'):put('lib/q10/'+p.name,p.read_bytes())
put('lib/q10/kernelrelease',(mods/'kernelrelease').read_bytes())
put('lib/q10/SHA256SUMS',''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(mods.glob('*.ko'))))
# OpenWrt insmod is kmodloader: even absolute filenames require a directory
# for the running kernel. Keep native names discoverable by modprobe too.
release=(mods/'kernelrelease').read_text().strip()
module_dir=root/'lib/modules'/release;module_dir.mkdir(parents=True,exist_ok=True)
for p in mods.glob('*.ko'):
 link=module_dir/p.name
 if link.exists() or link.is_symlink():link.unlink()
 link.symlink_to('../../q10/'+p.name)
# OpenWrt's patched unsigned DB must not be mixed with the inherited upstream
# detached signature. Use the complete upstream signed pair already proven on Q10.
for name in ['regulatory.db','regulatory.db.p7s']:
 put('lib/firmware/'+name,(R/'reference/wireless-regdb-2026.09.03'/name).read_bytes())
cp('mac80211.sh','lib/netifd/wireless/mac80211.sh')
cp('q10cell.sh','lib/netifd/proto/q10cell.sh')
cp('q10cell.js','www/luci-static/resources/protocol/q10cell.js',0o644)
cp('q10-cell-cli','usr/sbin/q10-cell-cli')
cp('q10-autostart','usr/sbin/q10-autostart')
cp('q10-rpc','usr/libexec/rpcd/q10')
cp('q10-radio.lua','usr/lib/q10/q10-radio.lua',0o644)
cp('q10-radio-status','usr/sbin/q10-radio-status')
cp('15_q10_radio.js','www/luci-static/resources/view/status/include/15_q10_radio.js',0o644)
cp('10_system.js','www/luci-static/resources/view/status/include/10_system.js',0o644)
cp('q10-at.js','www/luci-static/resources/view/q10/at.js',0o644)
cp('at-presets.json','usr/share/q10/at-presets.json',0o644)
cp('q10-control.lua','usr/lib/q10/q10-control.lua',0o644)
cp('q10-control','usr/sbin/q10-control')
cp('q10-control-redial','usr/sbin/q10-control-redial')
cp('q10-bands.js','www/luci-static/resources/view/q10/bands.js',0o644)
cp('q10-apn.js','www/luci-static/resources/view/q10/apn.js',0o644)
cp('16_q10_battery.js','www/luci-static/resources/view/status/include/16_q10_battery.js',0o644)
cp('q10-overview.js','www/luci-static/resources/view/q10/overview.js',0o644)
cp('easytier.js','www/luci-static/resources/view/q10/easytier.js',0o644)
cp('easytier.init','etc/init.d/easytier')
# Apply the mount filter to the package's current status page, preserving updates.
p=root/'www/luci-static/resources/view/status/include/25_storage.js'
s=p.read_text();s=s.replace('if(MountSkipList.includes(entry.mount))','if(MountSkipList.includes(entry.mount) || /^\\/(?:tmp|run)\\/q10-cell(?:\\/|$)/.test(entry.mount || ""))').replace('if (MountSkipList.includes(entry.mount))','if (MountSkipList.includes(entry.mount) || /^\\/(?:tmp|run)\\/q10-cell(?:\\/|$)/.test(entry.mount || ""))')
assert 'q10-cell' in s;p.write_text(s)
put('etc/config/network',"""config interface 'loopback'
 option device 'lo'
 option proto 'static'
 option ipaddr '127.0.0.1'
 option netmask '255.0.0.0'
config globals 'globals'
 option ula_prefix 'fd3a:6890:10::/48'
config interface 'usb'
 option device 'usb0'
 option proto 'static'
 option ipaddr '192.168.77.1'
 option netmask '255.255.255.0'
config device
 option name 'br-lan'
 option type 'bridge'
 option bridge_empty '1'
config interface 'lan'
 option device 'br-lan'
 option proto 'static'
 list ipaddr '192.168.78.1/24'
 list ipaddr '192.168.79.1/24'
 option ip6assign '64'
config interface 'cellular'
 option proto 'q10cell'
 option apn 'cbnet'
 option iptype '3'
 option auth '0'
 option peerdns '1'
config interface 'cellular6'
 option proto 'dhcpv6'
 option device '@cellular'
 option reqaddress 'try'
 option reqprefix 'auto'
 option extendprefix '1'
""")
put('etc/config/wireless',"""config wifi-device 'radio0'
 option type 'mac80211'
 option phy 'mwiphy0'
 option dev_ifname 'uap0'
 option band '5g'
 option channel '149'
 option htmode 'VHT80'
 option country 'CN'
 option disabled '0'
config wifi-iface 'default_radio0'
 option device 'radio0'
 option network 'lan'
 option mode 'ap'
 option ifname 'uap0'
 option ssid 'CAT-Q10-5G'
 option encryption 'psk2'
 option key '12345678'
config wifi-device 'radio1'
 option type 'mac80211'
 option phy 'mwiphy1'
 option dev_ifname 'muap0'
 option band '2g'
 option channel '1'
 option htmode 'HT20'
 option country 'CN'
 option disabled '0'
config wifi-iface 'default_radio1'
 option device 'radio1'
 option network 'lan'
 option mode 'ap'
 option ifname 'muap0'
 option ssid 'CAT-Q10-2.4G'
 option encryption 'psk2'
 option key '12345678'
""")
put('etc/config/system',"""config system
 option hostname 'CAT-Q10'
 option pretty_hostname 'CAT Q10'
 option timezone 'CST-8'
 option zonename 'Asia/Shanghai'
config timeserver 'ntp'
 option enabled '1'
 option enable_server '0'
 list server 'ntp.aliyun.com'
 list server 'cn.pool.ntp.org'
 list server 'time.cloudflare.com'
""")
put('etc/TZ','CST-8\n')
put('etc/board.json',json.dumps({'model':{'id':'compal,cat-q10','name':'COMPAL CAT Q10'}})+'\n')
put('etc/config/dhcp',"""config dnsmasq
 option domainneeded '1'
 option boguspriv '1'
 option rebind_protection '1'
 option rebind_localhost '1'
 option local '/lan/'
 option domain 'lan'
 option expandhosts '1'
 option cachesize '1000'
 option authoritative '1'
 option leasefile '/tmp/dhcp.leases'
 option resolvfile '/tmp/resolv.conf.d/resolv.conf.auto'
 option nonwildcard '1'
 option localservice '1'
 option ednspacket_max '1232'
config dhcp 'lan'
 option interface 'lan'
 option start '100'
 option limit '150'
 option leasetime '12h'
 option dhcpv4 'server'
 option dhcpv6 'server'
 option ra 'server'
 option ra_slaac '1'
 list ra_flags 'other-config'
config dhcp 'usb'
 option interface 'usb'
 option start '100'
 option limit '50'
 option leasetime '1h'
config dhcp 'cellular'
 option interface 'cellular'
 option ignore '1'
config odhcpd 'odhcpd'
 option maindhcp '0'
 option leasefile '/tmp/odhcpd.leases'
 option leasetrigger '/usr/sbin/odhcpd-update'
 option loglevel '4'
""")
# Keep OpenWrt's standard DHCPv6/ICMPv6 rules; replace zone interface lists only.
p=root/'etc/config/firewall';s=p.read_text();s=s.split("config zone 'usb_mgmt'")[0]
s=re.sub(r"(?m)^\s*list\s+network\s+'usb'[^\n]*\n",'',s)
s=re.sub(r"list\s+network\s+'lan'", "list network 'lan'\n list network 'usb'", s)
s=re.sub(r"list\s+network\s+'wan'", "list network 'cellular'", s)
s=re.sub(r"list\s+network\s+'wan6'", "list network 'cellular6'", s)
p.write_text(s)
put('etc/init.d/q10-hardware',"""#!/bin/sh /etc/rc.common
START=15
boot() {
 /usr/sbin/q10-usb-up >>/tmp/q10-hardware.log 2>&1 || logger -t q10 'USB setup failed'
 /usr/sbin/q10-wifi-driver-up >>/tmp/q10-hardware.log 2>&1 || logger -t q10 'WiFi driver setup failed'
 iw reg reload 2>/dev/null; iw reg set CN
 insmod /lib/q10/q10_cpu_clock.ko 2>/dev/null || true
 [ ! -f /lib/q10/q10_lvts.ko ] || insmod /lib/q10/q10_lvts.ko 2>/dev/null || logger -t q10 'CPU thermal sensor probe failed'
 [ ! -f /lib/q10/q10_power.ko ] || insmod /lib/q10/q10_power.ko 2>/dev/null || logger -t q10 'Battery telemetry probe failed'
}
start() { boot; }
""",0o755)
menus={
 'admin/services/q10-apn':{'title':'APN 设置','order':58,'action':{'type':'view','path':'q10/apn'},'depends':{'acl':['luci-proto-q10cell']}},
 'admin/services/q10-bands':{'title':'频段与小区控制','order':59,'action':{'type':'view','path':'q10/bands'},'depends':{'acl':['luci-app-q10']}},
 'admin/services/q10-at':{'title':'AT 工具','order':60,'action':{'type':'view','path':'q10/at'},'depends':{'acl':['luci-app-q10']}},
 'admin/services/q10-imei':{'title':'IMEI / 工厂调试','order':61,'action':{'type':'view','path':'q10/imei'},'depends':{'acl':['luci-app-q10']}},
 'admin/status/q10':{'title':'Q10 基带状态','order':15,'action':{'type':'view','path':'q10/overview'},'depends':{'acl':['luci-app-q10']}},
 'admin/services/easytier':{'title':'EasyTier','order':65,'action':{'type':'view','path':'q10/easytier'},'depends':{'acl':['luci-app-q10-easytier']}}}
put('usr/share/luci/menu.d/luci-app-q10.json',json.dumps(menus,ensure_ascii=False))
acl={
 'luci-app-q10':{'description':'Q10 modem management','read':{'ubus':{'q10':['status','cpu','power','radio','presets','control_status','imei_status']}},'write':{'ubus':{'q10':['redial','at','set_bands','lock_cell','reset_bands','reset_cell','imei_write','imei_apply','imei_rollback']}}},
 'luci-proto-q10cell':{'description':'Q10 cellular configuration','read':{'uci':['network']},'write':{'uci':['network']}},
 'luci-app-q10-easytier':{'description':'EasyTier configuration','read':{'uci':['easytier'],'ubus':{'file':['read']},'file':{'/etc/easytier/config.toml':['read']}},'write':{'uci':['easytier'],'ubus':{'file':['write']},'file':{'/etc/easytier/config.toml':['write']}}}}
put('usr/share/rpcd/acl.d/luci-app-q10.json',json.dumps(acl))
put('etc/config/easytier',"config easytier 'main'\n option enabled '0'\n")
put('etc/easytier/config.toml','''instance_name = "COMPAL-CAT-Q10"
hostname = "COMPAL-CAT-Q10"
dhcp = true
listeners = ["tcp://0.0.0.0:11010", "udp://0.0.0.0:11010"]
[network_identity]
network_name = "q10-private-network"
network_secret = ""
# Add [[peer]] entries with uri = "tcp://your-server:11010".
''',0o600)
# Official EasyTier ARM64 archive and Mihomo core are recorded in provenance.
archive=next((R/'downloads/product1').glob('easytier-linux-aarch64-*.zip'))
with zipfile.ZipFile(archive) as z:
 for binary in ['easytier-core','easytier-cli']:
  names=[n for n in z.namelist() if Path(n).name==binary];assert len(names)==1
  put('usr/bin/'+binary,z.read(names[0]),0o755)
with gzip.open(R/'downloads/product1/mihomo-linux-arm64-v1.19.35.gz','rb') as f:put('etc/openclash/core/clash_meta',f.read(),0o755)
# Root defaults and startup links are generated explicitly, without running
# package post-install scripts against the active device or host.
import subprocess
password_hash=subprocess.run(['openssl','passwd','-6','-stdin'],input=b'password\n',stdout=subprocess.PIPE,check=True).stdout.decode().strip()
shadow=(root/'etc/shadow').read_text();shadow=re.sub(r'^root:[^:]*:', 'root:'+password_hash+':',shadow,flags=re.M);put('etc/shadow',shadow,0o600)
for service,order in [('q10-hardware',15),('network',20),('firewall',19),('dnsmasq',19),('odhcpd',35),('q10-services',99),('easytier',95),('sysntpd',98),('rpcd',12),('uhttpd',50)]:
 p=root/f'etc/rc.d/S{order:02d}{service}'
 if p.is_symlink():p.unlink()
 p.symlink_to('../init.d/'+service)
for service in ['frpc','frps','openclash','passwall']:
 for p in (root/'etc/rc.d').glob('S[0-9][0-9]'+service):p.unlink()
# Set LuCI defaults using native uci in the image on the build VM (qemu-user).
def uc(cmd):
 import subprocess
 subprocess.run(['qemu-aarch64','-L',str(root),str(root/'sbin/uci'),'-c',str(root/'etc/config')]+cmd,check=True)
uc(['set','luci.languages.zh_cn=简体中文 (Chinese)']);uc(['set','luci.main.lang=zh_cn']);uc(['set','luci.main.mediaurlbase=/luci-static/design']);uc(['set','luci.themes.Design=/luci-static/design']);uc(['set','luci.themes.Argon=/luci-static/argon']);uc(['commit','luci'])
for p in (root/'etc/uci-defaults').glob('*luci-theme-*'):p.unlink()
for name in ['openclash','passwall']:
 p=root/'etc/config'/name
 if p.exists():
  s=p.read_text();s=re.sub(r"(option\s+(?:enable|enabled)\s+)'1'",r"\1'0'",s);p.write_text(s)
feeds=(root/'etc/apk/repositories.d/distfeeds.list').read_text().replace('http://127.0.0.1:18080/openwrt/','https://downloads.openwrt.org/')
put('etc/apk/repositories.d/distfeeds.list',feeds)
world=root/'etc/apk/world'
world.write_text(re.sub(r'(?m)^wireless-regdb(?:=.*)?$', 'wireless-regdb=2026.09.03-r1',world.read_text()))
# These ASU files survived the clean package database as baseline leftovers.
# This target requires its own signed boot + UBIFS image, not stock ASU images.
for name in [
 'etc/uci-defaults/95-luci-app-attendedsysupgrade-housekeeping',
 'usr/share/luci/menu.d/luci-app-attendedsysupgrade.json',
 'usr/share/rpcd/acl.d/luci-app-attendedsysupgrade.json',
 'www/luci-static/resources/view/attendedsysupgrade/configuration.js',
 'www/luci-static/resources/view/attendedsysupgrade/overview.js',
 'www/luci-static/resources/view/status/include/11_upgrades.js',
]:
 p=root/name
 if p.is_file() or p.is_symlink():p.unlink()
put('etc/config/attendedsysupgrade',"config client 'client'\n option login_check_for_upgrades '0'\n option auto_search '0'\n")
# Remove image-only download caches and temporary state; keep installed DB.
for n in ['var/cache/apk','tmp','root/.cache']:
 p=root/n
 if p.is_dir() and not p.is_symlink():
  for f in p.iterdir():
   if f.is_dir() and not f.is_symlink():shutil.rmtree(f)
   else:f.unlink()
# Standard early root hook must not replace our direct UBIFS root with overlay.
p=root/'lib/preinit/80_mount_root';s=p.read_text();s=s.replace('\tmount_root start "$(compose_rootfs_mount_options)"','\tgrep -q " / ubifs " /proc/mounts || return 1\n\techo Q10_DIRECT_ROOT_PREINIT');p.write_text(s)
put('etc/q10-build.json',json.dumps({'stage':os.environ.get('Q10_STAGE','product2'),'model':'COMPAL CAT Q10','layout':'compal-cat-q10-nand-v1','kernel':release,'private_device_data':True,'root':'direct UBIFS','default_country':'CN','plugins_default_enabled':False},indent=2)+'\n')
print('Q10_PRODUCT1_ROOT_ASSEMBLED')
