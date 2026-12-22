from pathlib import Path
import hashlib,os,sys,json,gzip,struct,xml.etree.ElementTree as ET,zipfile
src=Path(__file__).resolve().parent
root=src.parents[1]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
out=root/'out/lab42p'
dl=Path.home()/'Downloads'
d=Path(sys.argv[1]).resolve()
assert __debug__ and d.name.startswith('Q10_P20_Lab42P_Update_')
def h(b):return hashlib.sha256(b).hexdigest()
for line in (d/'SHA256SUMS').read_text().splitlines():
 digest,f=line.split('  ',1);assert h((d/f).read_bytes())==digest
e=ET.parse(d/'flash-update.xml')
assert Path(e.findtext('scatter')).samefile(d/'scatter-update.xml') and Path(e.findtext('dagent')).samefile(d/'DA_Q10_FULL_RECOVERY.bin')
ps=ET.parse(d/'scatter-update.xml').findall('.//partition_index')
assert len(ps)==45 and [p.findtext('partition_name') for p in ps if p.findtext('is_download')=='true']==['boot_a','boot_b','rootfs_a']
layout=json.loads((root/'layouts/compal-cat-q10-nand-v1.json').read_bytes())
for p,v in zip(ps,layout['partitions']):
 assert p.findtext('partition_name')==v['name'] and int(p.findtext('linear_start_addr'),0)==int(p.findtext('physical_start_addr'),0)==v['offset'] and int(p.findtext('partition_size'),0)==v['bytes']
 if p.findtext('is_download')!='true':continue
 b=(d/p.findtext('file_name')).read_bytes()
 assert len(b)<=v['bytes']
 print(v['name'],hex(v['offset']),h(b))
 if v['name'].startswith('boot'):
  assert h(b)==(src/'boot.sha256').read_text().strip()
  a=audit_boot_data(b,v['name'])
  assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
  size=struct.unpack_from('<I',b,8)[0];kernel=gzip.decompress(b[2048:2048+size])
  assert kernel==(out/'Image').read_bytes() and b'q10-lab42@mt6890' in kernel and b'#Lab42P SMP' in kernel
  dt=(out/'p20-fdt.dtb').read_bytes();t=2048+align(size,2048)+64
  assert b[t:t+len(dt)]==dt
  from fdt import read_fdt
  tree=read_fdt(dt)[0]
  assert '/ppe@15100000' in tree and 'compal,med-lab' in tree['/']
  assert b'q10_ppe_enable' in kernel and b'Q10 PPE: LAN downlink' in kernel
  assert tree['/i2c@11c44000/typec@47']['reg']==struct.pack('>I',0x47)
  assert b'Lab42 50E CV verification failed' in kernel and b'soc_50e=%d' in kernel
  assert b'Lab42 built-in RT9467' in kernel and b'Lab42 built-in MTU3 ready' in kernel
  assert b'Lab42 probe supply' in kernel and b'Lab42 xHCI boot bound' in kernel
  assert any(path.startswith('/usb@11201000/xhci0@11200000') for path in tree)
  # Check the initramfs in each signed slot, independent of the build directory.
  import zlib,re
  for magic in re.finditer(b'\x1f\x8b\x08',kernel):
   try: archive=zlib.decompressobj(31).decompress(kernel[magic.start():],8*1024*1024)
   except zlib.error:continue
   if archive.startswith(b'070701') and (src.parent/'lab42/init').read_bytes() in archive:
    assert b'/lib/q10/mtu3.ko' not in archive and b'/lib/q10/q10_power.ko' not in archive
    break
  else: raise AssertionError('Missing Lab42P initramfs in signed kernel')
  assert 'usb-role-switch' in tree['/usb@11201000']
  assert tree['/i2c@11c44000/charger@5b']['extcon']==tree['/extcon_usb']['phandle']
  assert 'usb-drvbus-gpios' not in tree['/i2c@11c44000/charger@5b']
 else:
  assert h(b)==(src/'rootfs.sha256').read_text().strip()
  assert b==(out/'Lab42P-LuCI.ubi').read_bytes()[:-72]

exe='Q10Pack-P20-Lab42P.exe'
files={exe:(root/'out/q10pack'/exe).read_bytes(),'Q10-P20-Lab42P-说明.txt':(src/'说明.txt').read_text(encoding='utf8').replace('\n','\r\n').encode('utf-8-sig')}
files['Q10-P20-Lab42P-SHA256SUMS.txt']=''.join(h(b)+'  '+n+'\n' for n,b in files.items()).encode()
if '--check' in sys.argv:
 print('Package test passed')
 sys.exit()
for n,b in files.items():
 f=dl/n
 if not f.exists():
  with f.open('xb') as fp: fp.write(b)
 assert f.read_bytes()==b
 print(f,len(b),h(b))
