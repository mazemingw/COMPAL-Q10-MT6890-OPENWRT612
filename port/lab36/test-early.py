"""Drive the exact boot shells under qemu with synthetic sysfs. No hardware I/O."""
from pathlib import Path
import tempfile, subprocess, shutil
o=Path("out/lab36")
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
 (d/"etc/config").mkdir(parents=True)
 script=(src/'init').read_text().split('# The kernel owns')[1].split('echo Q10_DIRECT_UBIFS_ROOT')[0]
 script=script[script.index('if ['):].replace('/new_root',str(d)).replace('/sys/',str(sys)+'/')
 for fast in [True,False]:
  (d/'etc/config/q10usb').write_text(" option fastcharge '0'\n" if fast else " option mode 'auto'\n")
  (p/'negotiate').write_text('')
  res=subprocess.run(['qemu-aarch64',bb,'sh','-c',script],text=True,capture_output=True,check=True)
  assert ((p/'negotiate').read_text().strip()=='defer')==fast,res
 for item in ['q10-autostart','q10-wait-power','q10-usb-up','q10-modem-pmic-probe','q10-usb-config']:
  subprocess.run(['qemu-aarch64','-L',root,root/'bin/busybox','sh','-n',root/'usr/sbin'/item],check=True)
 for mode,code in [('auto',0),('rndis',1),('host',2)]:
  usb=(root/'usr/sbin/q10-usb-up').read_text()
  assert 'insmod' not in usb and 'rmmod' not in usb
  usb=usb.replace('/sys/',str(sys)+'/').replace('/tmp/q10',str(d)+'/tmp/q10')
  (d/'tmp/q10').mkdir(parents=True,exist_ok=True)
  (d/'tmp/q10/usb-boot').write_text(mode+'\n')
  mock='uname(){ echo 6.12.118-q10-openwrt-nvmex-P20; }\nuci(){ echo 1; }\n'
  usb=usb.replace('q10-usb-config "$udc"','echo gadget')
  r=subprocess.run(['qemu-aarch64','-L',root,root/'bin/busybox','sh','-c',mock+usb],capture_output=True,text=True,check=True)
  assert (p/'negotiate').read_text().strip()=='ready %d 1'%code and ('gadget' in r.stdout)==(mode!='host'),r
 (p/'port').write_text('profile=p16\nready=1\n')
 (p/'negotiate').write_text('')
 (d/'tmp/q10/usb-boot').write_text('host\n')
 r=subprocess.run(['qemu-aarch64','-L',root,root/'bin/busybox','sh','-c',mock+usb],capture_output=True,text=True,check=True)
 assert (p/'negotiate').read_text()=='' and 'gadget' in r.stdout and (d/'tmp/q10/usb-boot').read_text().strip()=='rndis'
 print('P16 alternate device role OK')
 for val,ok,expected in [(1,0,'battery'),(0,1,'verified-9v'),(0,0,'timeout')]:
  (p/'port').write_text('presence=%d\nsupply_ok=%d\n'%(val,ok))
  script='sleep(){ :; }\n'+(root/'usr/sbin/q10-wait-power').read_text().replace('/sys/',str(sys)+'/')
  res=subprocess.run(['qemu-aarch64','-L',root,root/'bin/busybox','sh','-c',script],capture_output=True,text=True,check=True)
  assert res.stdout.strip()==expected, res
print("ARM64 early init and OpenWrt shell tests passed (mock sysfs)")

