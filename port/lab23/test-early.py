"""Drive the exact boot shells under qemu with synthetic sysfs. No hardware I/O."""
from pathlib import Path
import tempfile, subprocess, shutil
o=Path("out/lab23")
root=Path((o/"last").read_text().strip())/"root"
k=Path((o/"tree").read_text().strip())
src=Path(__file__).resolve().parent
assert (src/"init").read_bytes() in (k/"usr/initramfs_data.cpio").read_bytes()
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 bb=d/"busybox"
 shutil.copyfile('out/product2-kernel/busybox',bb);bb.chmod(0o755)
 sys=d/"sys"
 p=sys/"bus/i2c/devices/4-005b/q10_power"
 p.mkdir(parents=True)
 udc=sys/"class/udc/11201000.usb"
 udc.mkdir(parents=True)
 tphy=sys/"bus/platform/drivers/mtk-tphy"
 tphy.mkdir(parents=True)
 (tphy/'11e30000.usb-phy').symlink_to(p)
 (d/"etc/config").mkdir(parents=True)
 script=(src/'init').read_text().split('# Advisory:')[1].split('echo Q10_DIRECT_UBIFS_ROOT')[0]
 script=script[script.index('early_sink()'):].replace('/new_root',str(d)).replace('/sys/',str(sys)+'/')
 mock='insmod(){ echo "$1 $2"; [ "$1" != "'+str(d)+'/lib/q10/$blocked.ko" ]; }\n'
 for fast,bad,expect in [(False,'',True),(True,'',False),(False,'q10_usb_guard',False),(False,'mtu3',False)]:
  (d/'etc/config/q10usb').write_text(" option fastcharge '0'\n" if fast else " option mode 'auto'\n")
  (p/'negotiate').write_text('')
  result=subprocess.run(['qemu-aarch64',bb,'sh','-c','blocked='+bad+'\n'+mock+script],text=True,capture_output=True,check=True)
  assert ((p/'negotiate').read_text().strip()=='early')==expect, result
  if expect:assert (tphy/'unbind').read_text().strip()=='11e30000.usb-phy'
 for item in ['q10-autostart','q10-wait-power','q10-usb-up']:
  subprocess.run(['qemu-aarch64','-L',root,root/'bin/busybox','sh','-n',root/'usr/sbin'/item],check=True)
 for val,ok,expected in [(1,0,'battery'),(0,1,'verified-9v'),(0,0,'timeout')]:
  (p/'port').write_text('presence=%d\nsupply_ok=%d\n'%(val,ok))
  script='sleep(){ :; }\n'+(root/'usr/sbin/q10-wait-power').read_text().replace('/sys/',str(sys)+'/')
  res=subprocess.run(['qemu-aarch64','-L',root,root/'bin/busybox','sh','-c',script],capture_output=True,text=True,check=True)
  assert res.stdout.strip()==expected, res
print("ARM64 early init and OpenWrt shell tests passed (mock sysfs)")

