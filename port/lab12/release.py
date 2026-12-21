from pathlib import Path
import hashlib,os,sys,json,gzip,struct,xml.etree.ElementTree as ET,zipfile
src=Path(__file__).resolve().parent
root=src.parents[1]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
out=root/'out/lab12'
dl=Path.home()/'Downloads'
d=Path(sys.argv[1]).resolve()
assert __debug__ and d.name.startswith('Q10_P20_Lab12_Update_')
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
  assert h(b)=='cd36dd61f6b80691753ce0f9ad27871fb8e6810e0ee15d351e47323c0179e3d5'
  a=audit_boot_data(b,v['name'])
  assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
  size=struct.unpack_from('<I',b,8)[0];kernel=gzip.decompress(b[2048:2048+size])
  assert kernel==(out/'Image').read_bytes() and b'q10-lab12@mt6890' in kernel and b'#Lab12 SMP' in kernel
  dt=(out/'p20-fdt.dtb').read_bytes();t=2048+align(size,2048)+64
  assert b[t:t+len(dt)]==dt
 else:
  assert h(b)=='a027fb6b2f94cdfc3ab1fef81a2ce83f1cff72041ca9b075917e86a3cbc0258f'
  assert b==(out/'Lab12-LuCI.ubi').read_bytes()[:-72]

exe='Q10Pack-P20-Lab12.exe'
files={exe:(root/'out/q10pack'/exe).read_bytes(),'Q10-P20-Lab12-LuCI.ubi':(out/'Lab12-LuCI.ubi').read_bytes(),'Q10-P20-Lab12-说明.txt':(src/'说明.txt').read_text(encoding='utf8').replace('\n','\r\n').encode('utf-8-sig')}
assert h(files['Q10-P20-Lab12-LuCI.ubi'])=='2a6bc7ba75f081dc78f0ca163f6adf08519ecb8a43ee30356682f28841330410'
files['Q10-P20-Lab12-SHA256SUMS.txt']=''.join(h(b)+'  '+n+'\n' for n,b in files.items()).encode()
if '--check' in sys.argv:
 print('Package test passed')
 sys.exit()
for n,b in files.items():
 f=dl/n
 if not f.exists():
  with f.open('xb') as fp: fp.write(b)
 assert f.read_bytes()==b
 print(f,len(b),h(b))
