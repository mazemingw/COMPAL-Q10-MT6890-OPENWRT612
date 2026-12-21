from pathlib import Path
import sys,json
r=Path(sys.argv[1])
src=Path(__file__).parent
def fix(file,*changes):
 p=r/file
 s=p.read_text()
 for a,b in changes:
  assert s.count(a)==1,(file,a)
  s=s.replace(a,b)
 p.write_text(s)
fix("usr/sbin/q10-usb-up",('if [ ! -d /sys/module/mtu3 ];then\n if [ -e /etc/q10/usb2-recovery ];then insmod /lib/q10/mtu3.ko q10_usb2=1;else insmod /lib/q10/mtu3.ko;fi\nfi\nif [ "$(uci -q get q10usb.main.mode)" = host ];then',
'''mkdir -p /tmp/q10
if [ ! -s /tmp/q10/usb-boot ];then
 (uci -q get q10usb.main.mode || echo rndis) >/tmp/q10/usb-boot
fi
if [ "$(cat /tmp/q10/usb-boot)" = host ];then
 touch /tmp/q10/host-boot
 [ -d /sys/module/mtu3 ] || insmod /lib/q10/host/mtu3.ko'''),
(' exit 0\nfi\nn=0',''' exit 0
fi
if [ ! -d /sys/module/mtu3 ];then
 if [ -e /etc/q10/usb2-recovery ];then insmod /lib/q10/mtu3.ko q10_usb2=1;else insmod /lib/q10/mtu3.ko;fi
fi
n=0'''))
fix('etc/init.d/q10-services',(' /usr/sbin/q10-host-lan\n',''' if [ -e /tmp/q10/host-boot ] || [ "$(uci -q get q10usb.main.mode)" = host ];then
  procd_open_instance host_lan
  procd_set_param command /usr/sbin/q10-host-lan watch
  procd_set_param respawn 3600 5 3
  procd_close_instance
 fi
'''))
fix("usr/sbin/q10-ports",('json_add_string mode "$current"',(src/'ports-extra').read_text()+'json_add_string mode "$current"'),(' json_add_string name "$name"',''' json_add_string name "$name"
 json_add_string bridge "$(basename "$(readlink "$d/master")")"
 json_add_string id "$(cat "$d/device/../idVendor"):$(cat "$d/device/../idProduct")"'''))
for file in ['q10-autostart','q10-control-redial']:
 fix('usr/sbin/'+file,('\nifup cellular\n','\nif /usr/sbin/q10-data enabled;then ifup cellular;fi\n'))
guard=' /usr/sbin/q10-data enabled || { proto_block_restart "$interface";return 1; }\n'
fix('lib/netifd/proto/q10cell.sh',(' json_get_vars apn ',guard+' json_get_vars apn '),(' q10-cell-cli --data_call_act',guard+' q10-cell-cli --data_call_act'))
fix('usr/libexec/rpcd/q10',('"ports":{}','"ports":{},"bench":{},"bench_run":{},"data_on":{},"data_off":{}'),(' ports) exec',''' bench|bench_run) exec /usr/sbin/q10-bench "$method";;
 data_on|data_off) exec /usr/sbin/q10-data "$method";;
 ports) exec'''),('  json_add_string usb_mode','''  if /usr/sbin/q10-data enabled;then json_add_boolean data_enabled 1;else json_add_boolean data_enabled 0;fi
  json_add_string usb_mode'''),(' redial) (ifdown cellular; sleep 2; ifup cellular) >',''' redial) /usr/sbin/q10-data enabled || { echo '{"error":"请先打开移动数据"}';exit 0; }
  /usr/sbin/q10-control-redial </dev/null >'''))
f=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
acl=json.loads(f.read_text())
acl['luci-app-q10']['read']['ubus']['q10']+=['bench']
acl['luci-app-q10']['write']['ubus']['q10']+=['bench_run','data_on','data_off']
f.write_text(json.dumps(acl,ensure_ascii=False,indent=2))
view='www/luci-static/resources/view/'
fix(view+'q10/overview.js',('  function update(s){',(src/'panel.js').read_text()+'''  function update(s){
   setEnabled(s.data_enabled);s.mobile=enabled?'已开启':'已关闭';'''),('call.disabled=false;','call.disabled=!enabled;'),('q.tools([call,','q.tools([mobile,call,'),("q.panel('网络接口',[group([","q.panel('网络接口',[group([['mobile','移动数据'],"),('重启后切换。','主机模式请使用独立供电的 OTG 网卡或扩展坞，本版未启用电池反向供电。重启后切换。'),('外接网卡作为 LAN 使用，建议使用独立供电的 OTG 扩展坞。\'),notice','外接网卡作为 LAN 使用。\'),notice,usbInfo,q.tools([scan,saveReport])'),('update(data);poll.add(refresh,30);','update(data);scanUSB();poll.add(refresh,30);'))
inc=view+'status/include/'
fix(inc+'29_ports.js',('主机模式 · 外接网卡','主机模式 · USB 总线就绪'),("  (r.ports||[]).forEach", """  if(r.host_boot){
   row('Type-C','CC '+(r.cc||'—')+' · 状态 '+(r.attached||'—')+(r.vbus?' · VBUS '+(+r.vbus/1e6).toFixed(2)+' V':''));
   (r.devices||[]).forEach(function(d){row('USB '+d.id,(d.drivers||[]).join(' / ')||'尚未绑定接口驱动');});
  }
  (r.ports||[]).forEach"""),("p.name+' · '+p.driver,","p.name+' · '+p.driver,(p.bridge==='br-lan'?'已加入 LAN':p.bridge||'未桥接')+' · '+"))
fix(inc+'10_system.js',('var callQ10CPU=',"""var readBench=rpc.declare({object:'q10',method:'bench',expect:{}});
var startBench=rpc.declare({object:'q10',method:'bench_run',expect:{}});
var callQ10CPU="""),('callQ10CPU(),{})','callQ10CPU(),{}),L.resolveDefault(readBench(),{})'),('var table=E(', (src/'bench.js').read_text()+'var table=E('))
f=r/view/'q10/about.js'
s=f.read_text().replace('P20 R4','P20 R5')
f.write_text(s.replace("  q.panel('本版更新',","""  q.panel('本版更新',[E('div',{},'USB-C 有线 LAN 增加独立主机模式、网卡热插拔重试和设备识别。请使用独立供电的扩展坞。'),E('div',{},'基带状态新增移动数据开关，系统概览新增 CoreMark 单线程实测。')]),
  q.panel('R4 更新',"""))
# This patch runs after patch.py on a fresh P20 R4 root.
fix("lib/netifd/wireless/mac80211.sh",
 ("config_add_string phy dev_ifname country;", "config_add_string phy dev_ifname country; config_add_int txpower;"),
 ("local phy dev_ifname country band", "local phy dev_ifname country txpower band"),
 ("json_get_vars phy dev_ifname country band", "json_get_vars phy dev_ifname country txpower band"),
 (" wireless_set_up\n",''' /usr/sbin/q10-txpower "$dev_ifname" "$phy" "$txpower" || :
 wireless_set_up
'''))
fix("usr/sbin/q10-ports",('json_add_array ports','''json_add_string wifi5 "$(q10-txpower uap0 status)"
json_add_string wifi2 "$(q10-txpower muap0 status)"
json_add_array ports'''))
fix(inc+'29_ports.js',("  if(r.sw!=null)", """  if(r.wifi5)row('5 GHz 发射功率',r.wifi5);
  if(r.wifi2)row('2.4 GHz 发射功率',r.wifi2);
  if(r.sw!=null)"""))
fix("usr/libexec/rpcd/q10",('"bench":{}','"build":{},"bench":{}'),(" bench|bench_run)",''' build)
  lab=$(sed -nE 's/.*[(]q10-(ppe-)?lab([0-9]+)@mt6890[)].*/Lab\\2/p' /proc/version)
  json_init;json_add_string kernel_lab "$lab";json_add_string system_lab Lab8;json_dump;;
 bench|bench_run)'''))
acl['luci-app-q10']['read']['ubus']['q10']+=['build']
(r/'usr/share/rpcd/acl.d/luci-app-q10.json').write_text(json.dumps(acl,ensure_ascii=False,indent=2))
fix(inc+'10_system.js',('var readBench=',"""var getBuild=rpc.declare({object:'q10',method:'build',expect:{}});
var readBench="""),('L.resolveDefault(readBench(),{})','L.resolveDefault(readBench(),{}),L.resolveDefault(getBuild(),{})'),("var fields=[","""var build=data[7]||{},kernel=boardinfo.kernel||'—';
if(build.kernel_lab)kernel+='-'+build.kernel_lab;
if(build.system_lab&&build.kernel_lab!==build.system_lab)kernel+='（系统 '+build.system_lab+'）';
var fields=["""),("_('Kernel Version'),boardinfo.kernel","_('Kernel Version'),kernel"))
fix(view+'q10/about.js',("P20 R5","P20-Lab8"),("OpenWrt · Linux 6.12.118-q10-openwrt-nvmex-P20","OpenWrt · P20 内核系列 · 实际运行版本请查看系统概览"),("CoreMark 单线程实测。","CoreMark 单线程实测。无线设置支持发射功率请求，端口状态显示驱动回读和当前信道上限。"))

