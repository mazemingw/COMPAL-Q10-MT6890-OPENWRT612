"""Overlay SMS, IMS, phone header and the live-verified I2C fix on Product2."""
from pathlib import Path
import json,sys,shutil,hashlib
R=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]);src=R/'port/product1';out=R/'out/sdk3-kernel'
files={
 'q10-rpc':'usr/libexec/rpcd/q10','q10cell.sh':'lib/netifd/proto/q10cell.sh',
 'q10-ims-up':'usr/sbin/q10-ims-up','q10-sms.lua':'usr/lib/q10/q10-sms.lua',
 'q10-sms.js':'www/luci-static/resources/view/q10/sms.js',
 'q10-phone-status':'usr/sbin/q10-phone-status','q10-phone.lua':'usr/lib/q10/q10-phone.lua',
 'q10-phone-header.js':'www/luci-static/resources/q10-phone-header.js',
 'q10-usb-up-sdk3':'usr/sbin/q10-usb-up',
 'q10-call.lua':'usr/lib/q10/q10-call.lua','q10-dial.js':'www/luci-static/resources/view/q10/dial.js',
 'q10-apn.js':'www/luci-static/resources/view/q10/apn.js',
}
for name,dest in files.items():
 p=root/dest;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((src/name).read_bytes());p.chmod(0o755 if not name.endswith(('.js','.lua')) else 0o644)
for name in ['q10-sms','q10-ims-profile','q10_power.ko','q10_i2c_sdk.ko','q10_impe_clock.ko','q10_sgm7220.ko','q10_usb_switch.ko','q10_tphy_sdk.ko','q10_vusb.ko','mtu3.ko']:
 p=root/'lib/q10'/name;p.write_bytes((out/name).read_bytes());p.chmod(0o755 if not name.endswith('.ko') else 0o644)
release=(out/'kernelrelease').read_text().strip()
for name in ['q10_power.ko','q10_i2c_sdk.ko','q10_impe_clock.ko','q10_sgm7220.ko','q10_usb_switch.ko','q10_tphy_sdk.ko','q10_vusb.ko','mtu3.ko']:
 p=root/'lib/modules'/release/name
 if p.exists() or p.is_symlink():p.unlink()
 p.symlink_to('../../q10/'+name)
# The USB2 recovery marker is created only by the runtime fallback after a
# failed SuperSpeed attempt. A shipped root must not carry it, or every boot
# would start pinned to USB2 and USB3 could never be tried.
(root/'etc/q10/usb2-recovery').unlink(missing_ok=True)
(root/'usr/sbin/q10-usb-config').write_bytes((R/'port/usb1/q10-usb-config').read_bytes())
# Module consumers verify this manifest before enabling the RF PMIC. Generate
# it after every module overlay, including USB and power telemetry changes.
module_dir=root/'lib/q10'
(module_dir/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(module_dir.glob('*.ko'))))
p=root/'etc/init.d/q10-hardware';s=p.read_text()
marker=' [ ! -f /lib/q10/q10_power.ko ]'
if 'q10_i2c_sdk.ko' not in s:
 assert marker in s
 s=s.replace(marker,''' if [ -f /lib/q10/q10_i2c_sdk.ko ];then
  if [ -L /sys/bus/platform/devices/11c44000.i2c/driver ] && [ "$(basename "$(readlink /sys/bus/platform/devices/11c44000.i2c/driver)")" = i2c-mt65xx ];then
   echo 11c44000.i2c >/sys/bus/platform/drivers/i2c-mt65xx/unbind
  fi
  if ! insmod /lib/q10/q10_i2c_sdk.ko 2>/dev/null;then
   [ -L /sys/bus/platform/devices/11c44000.i2c/driver ] || echo 11c44000.i2c >/sys/bus/platform/drivers/i2c-mt65xx/bind
  fi
 fi
'''+marker)
 p.write_bytes(s.encode())
if 'q10_impe_clock.ko' not in s:
 s=s.replace(' if [ -f /lib/q10/q10_i2c_sdk.ko ];then',' insmod /lib/q10/q10_impe_clock.ko 2>/dev/null || true\n if [ -f /lib/q10/q10_i2c_sdk.ko ];then')
 p.write_bytes(s.encode())
if 'q10_sgm7220.ko' not in s:
 usb_line=next(line for line in s.splitlines(True) if '/usr/sbin/q10-usb-up >>' in line)
 s=s.replace(usb_line,'')
 s=s.replace(marker,' insmod /lib/q10/q10_sgm7220.ko 2>/dev/null || logger -t q10 \'Type-C orientation probe failed\'\n'+usb_line+marker)
 p.write_bytes(s.encode())
p=root/'usr/share/luci/menu.d/luci-app-q10.json';menu=json.loads(p.read_text())
menu['admin/services/q10-sms']={'title':'短信收发','order':57,'action':{'type':'view','path':'q10/sms'},'depends':{'acl':['luci-app-q10']}}
menu['admin/services/q10-dial']={'title':'拨号盘','order':58,'action':{'type':'view','path':'q10/dial'},'depends':{'acl':['luci-app-q10']}}
p.write_text(json.dumps(menu,ensure_ascii=False))
p=root/'usr/share/rpcd/acl.d/luci-app-q10.json';acl=json.loads(p.read_text());group=acl['luci-app-q10']
for method in ['phone','sms_inbox','call_status']:
 if method not in group['read']['ubus']['q10']:group['read']['ubus']['q10'].append(method)
for method in ['sms_send','dial','hangup']:
 if method not in group['write']['ubus']['q10']:group['write']['ubus']['q10'].append(method)
p.write_text(json.dumps(acl,ensure_ascii=False))
for relative in ['usr/share/ucode/luci/template/themes/argon/footer.ut','usr/lib/lua/luci/view/themes/design/footer.htm']:
 p=root/relative
 if not p.exists():continue
 s=p.read_text();script='<script>L.require("q10-phone-header").catch(function(e){console.warn("Q10 status",e);});</script>\n'
 if 'q10-phone-header' not in s:
  if '</body>' in s:s=s.replace('</body>',script+'</body>')
  else:s+='\n'+script
  p.write_bytes(s.encode())
build=root/'etc/q10-build.json';meta=json.loads(build.read_text());meta.update(stage='sdk3',sms='native MIPC PDU, UCS2 send + SIM inbox',ims='voice and SMS; prior live call and two-way SMS confirmed; current registration pending',usb='USB2 RNDIS live verified; USB3 enumeration pending; automatic USB2 recovery after 15 seconds',battery_i2c='SDK MCU interrupt + APDMA sync + IMPE clock; RT9467 ADC verified after reboot')
build.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print('Q10_SDK3_ROOT_FEATURES_READY')
