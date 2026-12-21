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
