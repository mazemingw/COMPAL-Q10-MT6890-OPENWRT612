"""Apply to a copy of the final Lab89 root. MTU3 roles stay kernel-owned."""
from hashlib import sha256
from pathlib import Path
import sys

src = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
targets = {
    'usr/libexec/rpcd/q10': '3dfdc4ebb136fcbcac97643019a51834b0e3a7937d691744ff6c08480f46cde6',
    'usr/sbin/q10-ports': 'e2d72834e6934d370fcf9f9f2f3547d95f0b243d0937dd9b5dbb1ab7f220dbf6',
    'usr/sbin/q10-usb-config': '062a560982ae758a69b0ba6cd16c99150d79b2b42676c70de8ceb7cb347a14b2',
    'usr/sbin/q10-usb-up': 'e9d609c65488df48c7274820bcf9df87aa199c5dda39a65ba46bc22f67741ad0',
    'usr/sbin/q10-charge-p16': 'd656956608d79269a7cd5fa532132de0143cfa77ce4a056b6b66975c74b12cc3',
    'www/luci-static/resources/view/q10/power.js': 'f1fe8515bc7959276380a3c481b4e9361bbe0587d79543d14407eb331c35edd7',
    'www/luci-static/resources/view/status/include/29_ports.js': '7cbc0d49670a504c268f9c3d80ce1f356552ae20f1a63f13b9f39c26381961e6',
    'www/luci-static/resources/view/q10/overview.js': '470468bb4f01f323744a3927d0de0eeb694a529dcd0a03d90bc97fc27cce4e12',
}
for path, digest in targets.items():
    f = root / path
    if f.resolve() != f or sha256(f.read_bytes()).hexdigest() != digest:
        raise SystemExit('Not a clean Lab89 file: ' + path)


def edit(path, *pairs):
    f = root / path
    data = f.read_text(encoding='utf-8')
    for before, after in pairs:
        if data.count(before) != 1:
            raise ValueError((path, before))
        data = data.replace(before, after)
    f.write_bytes(data.encode('utf-8'))


edit('usr/libexec/rpcd/q10',
     ('''  if [ "$mode" = host ] && grep -qsx profile=p16 /sys/bus/i2c/devices/4-005b/q10_power/port;then echo '{"error":"P16 供电版只支持 USB 从机"}';exit 0;fi''',
      '''  if [ "$mode" = dock ];then
   port=$(cat /sys/bus/i2c/devices/4-005b/q10_power/port 2>/dev/null)
   if ! echo "$port" | grep -qx profile=p16 || ! echo "$port" | grep -qx sink_host=1;then
    echo '{"error":"受电扩展坞模式需要配套的直供内核"}';exit 0
   fi
  elif [ "$mode" = host ];then
   port=$(cat /sys/bus/i2c/devices/4-005b/q10_power/port 2>/dev/null)
   if ! echo "$port" | grep -qxE 'data_host=1|presence=1';then
    echo '{"error":"当前内核或供电状态不支持主机模式，请核对启动镜像和电源诊断"}';exit 0
   fi
  fi'''),
     ('case "$mode" in auto|rndis|ncm|ecm|host)', 'case "$mode" in auto|rndis|ncm|ecm|host|dock)'),
     ('''  if grep -qsx profile=p16 /sys/bus/i2c/devices/4-005b/q10_power/port;then echo '{"profile":"p16","mode":"normal"}';exit 0;fi''',
      '''  port=$(cat /sys/bus/i2c/devices/4-005b/q10_power/port 2>/dev/null)
  if echo "$port" | grep -qx profile=p16;then
   if echo "$port" | grep -qx compat=lab37;then echo '{"profile":"p16","mode":"normal","compat":"lab37"}'
   elif echo "$port" | grep -qx data_host=1;then echo '{"profile":"p16","mode":"normal","compat":"lab73"}'
   else echo '{"profile":"p16","mode":"normal"}';fi
   exit 0
  fi'''),
     ('当前固件尚不支持切换，请升级完整 PRODUCT12', 'USB 模式保存失败，请检查配置和可写空间'))

edit('usr/sbin/q10-usb-up',
     ('legacy=0', '''legacy=0
if [ "$mode" = dock ] && { [ ! -w "$p/data_mode" ] || ! grep -qsx profile=p16 "$p/port" || ! grep -qsx sink_host=1 "$p/port"; };then
 mode=rndis
 echo rndis >/tmp/q10/usb-boot
fi'''),
     ('if [ "$mode" != host ] &&', 'if [ "$mode" != host ] && [ "$mode" != dock ] &&'),
     ('host) m=2;;', 'host) m=2;; dock) m=3;;'),
     (' if [ "$mode" = host ];then mode=rndis;',
      ' if [ "$mode" = host ] && [ ! -w "$p/data_mode" ];then mode=rndis;'),
     ('[ "$legacy" = 0 ] || exit 0',
      '''if [ "$legacy" = 1 ];then
 [ ! -w "$p/data_mode" ] || echo "$m" >"$p/data_mode"
 exit 0
fi'''))

edit('usr/sbin/q10-charge-p16',
     ('[ "$mode" != host ] &&', '[ "$mode" != host ] && [ "$mode" != dock ] &&'),
     ('[ -w "$p/negotiate" ] || exit 0',
      '''[ -w "$p/negotiate" ] || exit 0
grep -qsx compat=lab37 "$p/port" && exit 0'''))

# q10-usb-up already falls back to RNDIS on a P16 boot with stale host UCI.
# q10-usb-config independently reads UCI and otherwise rejects the old value.
edit('usr/sbin/q10-usb-config',
     ('[ "$mode" != auto ] || mode=rndis',
      '''[ "$mode" != auto ] || mode=rndis
# A supported dock boot never starts the gadget. Handle incompatible kernels.
[ "$mode" != dock ] || mode=rndis
if [ "$mode" = host ] && [ ! -w /sys/bus/i2c/devices/4-005b/q10_power/data_mode ] &&
   grep -qsx profile=p16 /sys/bus/i2c/devices/4-005b/q10_power/port;then
 mode=rndis
fi'''))

# Preserve the brief cache contract. For a failed probe the usual sysfs
# port does not exist. Export a limited report instead of losing the cause.
edit('usr/sbin/q10-ports',
     ('''if [ -z "$diag" ] || echo "$diag"|grep -qx phase=busy;then''',
      r'''if [ "$1" = detail ];then
 dt=/sys/firmware/devicetree/base/i2c@11c44000/charger@5b/compatible
 [ ! -r "$dt" ] || json_add_string charger_compatible "$(tr '\000' '\n' <"$dt")"
 json_add_string kernel "$(uname -r)"
 json_add_string power_events "$(dmesg | grep -Ei 'q10-power|4-005b|RT9467|50E CV verification|cannot confirm CHG_EN|Q10 Type-C state' | tail -45)"
 json_add_string modem_timeline "$(tail -40 /tmp/q10/modem-timeline 2>/dev/null)"
 json_add_string modem_power "$(cat /tmp/q10/modem-power 2>/dev/null)"
fi
if [ -z "$diag" ] || echo "$diag"|grep -qx phase=busy;then
 [ -n "$diag" ] || json_add_boolean port_missing 1
 if [ "$1" = detail ];then
  json_add_boolean partial 1
  json_add_string typec "$(cat /sys/bus/i2c/devices/4-0047/status 2>/dev/null)"
  json_add_string usb_role "$(cat /sys/class/usb_role/*/role 2>/dev/null)"
 fi'''),
     (''' json_add_string usb_detail "$(/usr/libexec/q10-usb-detail)"
 json_add_string modem_timeline "$(tail -40 /tmp/q10/modem-timeline 2>/dev/null)"
 json_add_string modem_power "$(cat /tmp/q10/modem-power 2>/dev/null)"''',
      ''' json_add_string usb_detail "$(/usr/libexec/q10-usb-detail)"'''))

edit('www/luci-static/resources/view/status/include/29_ports.js',
     ("row('OTG 反向供电',otgNames[r.otg_state]||r.otg_state||'等待驱动');",
      r"""if((r.controller||'').split('\n').includes('data_host=1'))row('网卡供电','外部供电 · 主板不输出电源');
   else row('OTG 反向供电',otgNames[r.otg_state]||r.otg_state||'等待驱动');"""))
edit('www/luci-static/resources/view/q10/power.js',
     ("""typeof b.voltage_v==='number'?'电池端 '+b.voltage_v.toFixed(2)+' V':'供电遥测见概览，未确认的读数不显示'""",
      """+b.vbus_uv>0?'USB 输入 '+(+b.vbus_uv/1e6).toFixed(2)+' V':'暂无有效输入电压读数'"""),
     ("""  return q.page('供电管理',[q.panel('P16 兼容模式',[q.note('沿用 P16 的充电检测与协商，USB 仅支持从机。无电池时不主动请求 9 V。如需自动主从切换或手动调流，请刷入 Lab56 默认版。'),text])]);""",
      """  const compat=c.compat==='lab37';
  const title=compat?'9V直供电-官方+5.4':'5V直供电-余量供电';
  const policy=compat?'严禁接电池。按官方 023.040 和 5.4 策略确认无电池后，在专用充电口尝试申请 9 V。':'仅适用于无电池单板。采用 4.19 余量供电策略，保留硬件保护，按接口能力限流，不申请升压。CPU 调频最高 937 MHz。';
  const usb=c.compat?'网卡和受电扩展坞需外部 5 V，主板不反向供电。':'当前直供内核仅支持 USB 从机。';
  return q.page('供电管理',[q.panel(title,[q.note(policy+usb),text])]);"""))
