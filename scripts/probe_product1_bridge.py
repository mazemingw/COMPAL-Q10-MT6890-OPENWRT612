"""One QEMU early-userspace/placement check. Does not emulate Q10 NAND."""
from pathlib import Path
import hashlib,json,os,re,selectors,struct,subprocess,time
root=Path(__file__).resolve().parents[1];out=root/'out/product1-kernel'
original=(out/'Image').read_bytes();hint=bytearray(original);struct.pack_into('<Q',hint,8,0x80000)
image=out/'placement-loader-hint.bin';image.write_bytes(hint)
cmd=['qemu-system-aarch64','-machine','virt,gic-version=3','-accel','tcg','-cpu','cortex-a55','-smp','4','-m','1024','-nodefaults','-no-user-config','-display','none','-monitor','none','-serial','stdio','-nic','none','-no-reboot','-kernel',str(image),'-append','console=ttyAMA0,115200 earlycon=pl011,0x09000000 rdinit=/init loglevel=6 panic=-1']
cmd += ['-initrd',str(out/'bridge-probe.cpio')]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);log=bytearray();sent=False;start=time.monotonic()
try:
 while time.monotonic()-start<50:
  for key,_ in sel.select(.2):
   data=os.read(key.fileobj.fileno(),65536)
   if data:log.extend(data)
  if b'Q10_ROOT_BOOT_FAILED: board' in log and not sent:
   p.stdin.write(b'/bin/q10-bridge-probe\necho Q10_PRODUCT1_RESCUE_SHELL_OK\n');p.stdin.flush();sent=True
  if re.search(rb'(?m)^(?:# )?Q10_PRODUCT1_RESCUE_SHELL_OK\r?$',log) and sent:break
finally:
 p.terminate();p.wait(timeout=8);sel.close()
(out/'qemu-bridge.log').write_bytes(log)
passed=bool(b'Q10_BRIDGE_VLAN_SETUP_PASS' in log and b'Q10_PRODUCT1_EARLY_BOOT' in log and b'Q10_ROOT_BOOT_FAILED: board' in log and re.search(rb'(?m)^(?:# )?Q10_PRODUCT1_RESCUE_SHELL_OK\r?$',log))
report=dict(passed=passed,scope='netifd-style bridge creation with vlan_filtering=0, multicast attributes and IFF_UP; NAND and WiFi hardware not emulated',placement_probe=dict(original_image_sha256=hashlib.sha256(original).hexdigest(),temporary_header_text_offset='0x80000',only_header_bytes_8_to_15_changed=original[:8]==hint[:8] and original[16:]==hint[16:]))
(out/'qemu-bridge-test.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));assert passed
