"""Verify VM outputs, package both boot slots, and pin the resulting pair."""
from pathlib import Path
import subprocess,hashlib,sys
s=Path(__file__).resolve().parent
root=s.parents[1]
o=root/'out/lab42p'
dig=lambda b:hashlib.sha256(b).hexdigest()
assert __debug__
log=(o/'firmware.log').read_text(encoding='utf8')
assert 'LAB42_5G_ON_2G_OFF' in log and 'LAB42_READBACK_OK' in log and 'P19_REJECTS_P20_OK' in log
img=(o/'Lab42P-LuCI.ubi').read_bytes()
assert dig(img)+'  Q10-P20-LuCI.ubi' in log
ubi=img[:-72]
assert dig(ubi)+'  rootfs-p20.ubi' in log and ubi[:4]==b'UBI#'
(o/'rootfs.ubi').write_bytes(ubi)
subprocess.run([sys.executable,'scripts/pack_p12_boot.py','--dtb',str(o/'p20-fdt.dtb'),'--kernel-dir',str(o),'--output-dir',str(o/'boot'),'--candidate-name','boot.img','--nfi-status','okay'],cwd=root,check=True)
for n,data in [('boot',(o/'boot/boot.img').read_bytes()),('rootfs',ubi)]:
 print(n,len(data),dig(data))
 (s/(n+'.sha256')).write_bytes((dig(data)+'\n').encode())

# Same kernel and userspace. The mutually exclusive OF match selects the owner before probe.
dt=(o/'p20-fdt.dtb').read_bytes()
assert dt.count(b'compal,q10-rt9467-telemetry')==1
alt=dt.replace(b'compal,q10-rt9467-telemetry',b'compal,q10-rt9467-p16legacy')
assert len(dt)==len(alt)
(o/'p16-fdt.dtb').write_bytes(alt)
subprocess.run([sys.executable,'scripts/pack_p12_boot.py','--dtb',str(o/'p16-fdt.dtb'),'--kernel-dir',str(o),'--output-dir',str(o/'boot-p16'),'--candidate-name','boot.img','--nfi-status','okay'],cwd=root,check=True)
(s/'p16boot.sha256').write_text(dig((o/'boot-p16/boot.img').read_bytes())+'\n')
