from pathlib import Path as P
import json,subprocess,sys
r=P(sys.argv[1])
def edit(f,a,b):
 p=r/f
 t=p.read_text()
 assert t.count(a)==1,(f,a)
 p.write_text(t.replace(a,b))
def add(f,b):
 p=r/f;p.parent.mkdir(exist_ok=True,parents=True);assert not p.exists()
 p.write_text(b+'\n')
f=r/'etc/q10-build.json'
meta=json.loads(f.read_text())
meta.update(stage='PRODUCT12B',usb='RNDIS/ECM/NCM + OTG host (externally powered)',voice='MIPC + CLCC; media path needs live validation',acceleration='nf_flow_table software')
f.write_text(json.dumps(meta,indent=2)+'\n')
add('etc/config/q10usb',"config usb 'main'\n option mode 'rndis'")
edit('etc/config/network'," option peerdns '1'",""" option simauto '1'
 option peerdns '0'
 list dns '223.5.5.5'
 list dns '119.29.29.29'""")
edit('etc/config/network',"config interface 'cellular6'","config interface 'cellular6'\n option peerdns '0'")
edit('etc/config/firewall','config defaults\n',"config defaults\n option flow_offloading '1'\n option flow_offloading_hw '0'\n")
edit('etc/init.d/q10-services',' procd_close_instance\n}',""" procd_close_instance
 procd_open_instance simwatch
 procd_set_param command /usr/sbin/q10-sim-watch
 procd_set_param respawn 3600 5 5
 procd_close_instance
 /usr/sbin/q10-host-lan
}""")
add('etc/hotplug.d/net/96-q10-lan','[ "$ACTION" != add ] || /usr/sbin/q10-host-lan')
add('etc/hotplug.d/iface/96-q10-lan','[ "$ACTION:$INTERFACE" != ifup:lan ] || /usr/sbin/q10-host-lan')
f='usr/sbin/q10-usb-up'
edit(f,'n=0\nwhile [ "$n" -lt 8 ]',"""if [ "$(uci -q get q10usb.main.mode)" = host ];then
 [ -d /sys/module/xhci_mtk_hcd ] || insmod /lib/q10/xhci-mtk-hcd.ko
 /usr/sbin/q10-host-lan
 exit 0
fi
n=0
while [ "$n" -lt 8 ]""")
f='usr/sbin/q10-usb-config'
edit(f,'mkdir "$g/functions/rndis.usb0"',"""mode=$(uci -q get q10usb.main.mode || echo rndis)
case "$mode" in
 ecm|ncm)
  if [ "$mode" = ecm ];then echo 0x0105 > "$g/idProduct";else echo 0x0106 > "$g/idProduct";fi
  echo "Q10-$mode" > "$g/strings/0x409/serialnumber"
  echo "CDC-$mode" > "$g/configs/c.1/strings/0x409/configuration"
  echo 0x02 > "$g/bDeviceClass"
  echo 0 > "$g/bDeviceSubClass"
  echo 0 > "$g/bDeviceProtocol"
  mkdir "$g/functions/$mode.usb0"
  echo 02:68:90:10:00:01 > "$g/functions/$mode.usb0/dev_addr"
  echo 02:68:90:10:00:02 > "$g/functions/$mode.usb0/host_addr"
  ln -s "$g/functions/$mode.usb0" "$g/configs/c.1/$mode.usb0"
  ;;
 rndis)
mkdir "$g/functions/rndis.usb0" """.rstrip())
edit(f,'echo "$udc" > "$g/UDC"','  ;;\n *) exit 1;;\nesac\necho "$udc" > "$g/UDC"')
edit(f,'host RNDIS enumeration','host USB enumeration')
# Reserve usb0 for gadget. CDC USB host NICs can also be named usb0.
edit('etc/init.d/q10-hardware','boot() {','''boot() {
 case "$(uci -q get q10usb.main.mode):$(uci -q get network.usb.device)" in
  host:usb0) uci set network.usb.device=q10-disabled && uci commit network;;
  rndis:q10-disabled|ecm:q10-disabled|ncm:q10-disabled)
   uci set network.usb.device=usb0 && uci commit network;;
 esac''')
fw=r/'lib/firmware/rtl_nic'
fw.mkdir(parents=True,exist_ok=True)
for p in P('/lib/firmware/rtl_nic').glob('rtl815*.fw.zst'):
 (fw/p.stem).write_bytes(subprocess.check_output(['zstd','-dc',p]))
assert len(list(fw.glob('rtl815*.fw')))>=7
for file in ['usr/sbin/q10-usb-up','usr/sbin/q10-usb-config','etc/init.d/q10-services','etc/init.d/q10-hardware','lib/netifd/proto/q10cell.sh','usr/libexec/rpcd/q10','usr/sbin/q10-sim-apn','usr/sbin/q10-ports','usr/sbin/q10-sim-watch','usr/sbin/q10-host-lan']:
 subprocess.run(['sh','-n',r/file],check=True)
