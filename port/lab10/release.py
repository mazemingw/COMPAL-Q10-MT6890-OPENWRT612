from pathlib import Path
import hashlib,os,sys,json,gzip,struct,xml.etree.ElementTree as ET,zipfile
src=Path(__file__).resolve().parent
root=src.parents[1]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
out=root/'out/lab10'
dl=Path.home()/'Downloads'
d=Path(sys.argv[1]).resolve()
assert __debug__ and d.name.startswith('Q10_P20_Lab10_Update_')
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
  assert h(b)=='f49ca11576e249d34937635df9b2df696cf97a6e8ca251b21dc17892782c0e39'
  a=audit_boot_data(b,v['name'])
  assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
  size=struct.unpack_from('<I',b,8)[0];kernel=gzip.decompress(b[2048:2048+size])
  assert kernel==(out/'Image').read_bytes() and b'q10-lab10@mt6890' in kernel and b'#Lab10 SMP' in kernel
  dt=(out/'p20-fdt.dtb').read_bytes();t=2048+align(size,2048)+64
  assert b[t:t+len(dt)]==dt
 else:
  assert h(b)=='7fcc34f7adea5eb746e9ed9412bab0f05984e766cdc2a25909dce9ce74d8f8b0'
  assert b==(out/'Lab10-LuCI.ubi').read_bytes()[:-72]

exe='Q10Pack-P20-Lab10.exe'
files={exe:(root/'out/q10pack'/exe).read_bytes(),'Q10-P20-Lab10-LuCI.ubi':(out/'Lab10-LuCI.ubi').read_bytes(),'Q10-P20-Lab10-说明.txt':(src/'说明.txt').read_text(encoding='utf8').replace('\n','\r\n').encode('utf-8-sig')}
assert h(files['Q10-P20-Lab10-LuCI.ubi'])=='70d6b639717478e84bfc809924a76d71ee2626f70ef04adb1c16f5bfd665596c'
files['Q10-P20-Lab10-SHA256SUMS.txt']=''.join(h(b)+'  '+n+'\n' for n,b in files.items()).encode()
if '--check' in sys.argv:
 print('Package test passed')
 sys.exit()
for n,b in files.items():
 f=dl/n
 if not f.exists():
  with f.open('xb') as fp: fp.write(b)
 assert f.read_bytes()==b
 print(f,len(b),h(b))
