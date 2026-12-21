from pathlib import Path
import sys,hashlib
r=Path(sys.argv[1])
def edit(f,a,b):
 p=r/f
 s=p.read_text()
 assert s.count(a)==1,(f,a)
 p.write_text(s.replace(a,b))
edit("usr/libexec/rpcd/q10","system_lab Lab10","system_lab Lab11")
edit("etc/init.d/q10-services","  procd_open_instance host_lan","""  if [ -e /tmp/q10/host-boot ];then
   procd_open_instance otg
   procd_set_param command /usr/sbin/q10-otg
   procd_set_param respawn 3600 5 3
   procd_close_instance
  fi
  procd_open_instance host_lan""")
edit("usr/sbin/q10-ports","json_add_array devices", """otg=$(cat /sys/bus/i2c/devices/4-005b/q10_power/otg 2>/dev/null)
json_add_string otg_state "$(echo "$otg"|sed -n 's/^state=//p')"
json_add_string otg_uv "$(echo "$otg"|sed -n 's/^output_uv=//p')"
json_add_string otg_latched "$(echo "$otg"|sed -n 's/^latched=//p')"
json_add_array devices""")
v=Path('www/luci-static/resources/view')
o=v/'q10/overview.js'
a=v/'q10/about.js'
p=v/'status/include/29_ports.js'
edit(a,'P20-Lab10','P20-Lab11')
edit(a,"q.panel('本版更新',","""q.panel('本版更新',[E('div',{},'主机模式支持 RT9467 反向供电试验，端口状态显示输出电压与保护状态。系统内置 lsusb。')]),
  q.panel('Lab10 更新',""")
edit(a,'请使用独立供电的扩展坞。','')
edit(o,'Q10-USB-Lab10-','Q10-USB-Lab11-')
edit(o,'主机模式请使用独立供电的 OTG 网卡或扩展坞，本版未启用电池反向供电。','主机模式下可直插低功耗 USB 网卡。检测到外部电源时禁止升压，保护触发后请先移除设备。')
edit(o,'请检查独立供电和 OTG 转接，再尝试翻转插头。','请查看 OTG 状态，确认电量、温度和插头方向。')
label="""({'waiting':'等待网卡','disabled':'未启用','sink':'已接电源，禁止输出','cc-error':'Type-C 检测异常','accessory':'附件模式','input-or-busy':'供电状态不允许','battery-or-temp':'电池电压或温度保护','vbus-present':'VBUS 已有电压或检测失败','boost-fault':'升压保护','voltage-fault':'电压异常','shutdown-error':'关闭异常，请立即拔线','config-error':'配置失败','enable-error':'升压失败','i2c-error':'通信异常','role-changed':'接口状态改变','replug':'请拔下设备','on':'正在供电'}[r.otg_state]||r.otg_state||'等待驱动')+(r.otg_state==='on'?' · '+(+r.otg_uv/1e6).toFixed(2)+' V':'')+(r.otg_latched==='1'?' · 拔下设备后复位':'')"""
for name,prefix,addition in [(o,"lines.push('Type-C 状态 ","lines.push('OTG 反向供电 · '+"),(p,"row('Type-C',","row('OTG 反向供电',")]:
 line=next(x for x in (r/name).read_text().splitlines() if prefix in x)
 edit(name,line,line.replace(" · VBUS "," · 输入 ")+"\n   "+addition+label+");")
for f in ['q10_power.ko','host/mtu3.ko']:
 path=r/'lib/q10'/f
 sums=Path('lib/q10/SHA256SUMS')
 old=next(l for l in (r/sums).read_text().splitlines() if l.endswith('  '+f))
 edit(sums,old,hashlib.sha256(path.read_bytes()).hexdigest()+'  '+f)
