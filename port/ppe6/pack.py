from pathlib import Path
import zipfile,hashlib,json,sys,struct,gzip,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
out=root/'out/ppe6'
dl=Path.home()/'Downloads'
name='Q10-P20-PPE-Lab6'
web=dl/(name+'-LuCI.ubi')
target=dl/(name+'-Portable.zip')
notes=dl/(name+'-说明.txt')
sumfile=dl/(name+'-SHA256SUMS.txt')
if not __debug__ or any(a.exists() for a in [web,target,notes,sumfile]):raise RuntimeError('require new output')
H=lambda b:hashlib.sha256(b).hexdigest()
old=dl/'Q10-P20-PPE-Lab5-Portable.zip'
assert H(old.read_bytes())=='227c9d025f124b078d0c721d0fcd1aee156e5b49959d4ca802ad078e650aaca9'
ubi=(out/'Lab6-LuCI.ubi').read_bytes()
assert H(ubi)=='9f97efc90d0bba65febcc349ab09b247ae81ee87bc7ba1f8c0f58646b06c4248' and ubi[-72:-64]==b'Q10S\x00\x00\x00\x14'
assert H(ubi[:-72])=='c70f74f154553248518d69bc609d1020d6a982188cb3b5c234bc406f9c8c653b'
files={web.name:ubi,'README.txt':Path(__file__).with_name('README.txt').read_text(encoding='utf8').encode('utf-8-sig')}
layout=json.loads((root/'layouts/compal-cat-q10-nand-v1.json').read_bytes())
report={'qemu':json.loads((out/'qemu-placement-test.json').read_bytes()),'tested_on_device':False,'verified':{}}
with zipfile.ZipFile(old) as z:
 for folder,prev in [('01-Lab6','01-med'),('99-P20-Rollback','99-rollback')]:
  for path in z.namelist():
   if path.startswith(prev+'/'):files[folder+path[len(prev):]]=z.read(path)
  prefix=folder+'/'
  img=prefix+'boot-verified.img'
  if prev=='01-med':
   b=files[img]=(out/'boot/boot.img').read_bytes()
   size=struct.unpack_from('<I',b,8)[0]
   kernel=gzip.decompress(b[2048:2048+size])
   assert kernel==(out/'Image').read_bytes() and b'q10-ppe-lab6@mt6890' in kernel and b'q10_ppe_snapshot' in kernel
   assert report['qemu']['passed'] and H(kernel)==report['qemu']['placement_probe']['original_image_sha256']
   t=2048+align(size,2048)+64
   dt=(root/'out/ppe/q10-med.dtb').read_bytes()
   assert b[t:t+len(dt)]==dt
  else:assert H(files[img])=='ac9752564e40ba1dae7b5a71a006a4b297473c5f6bf2331746342532bd10b169'
  audit=audit_boot_data(files[img],folder)
  assert audit['image_signature_valid_with_delegated_key'] and audit['root_signature_valid_with_embedded_key']
  entry=ET.fromstring(files[prefix+'download_agent/flash.xml'])
  assert entry.findtext('scatter')=='../MT6890_openwrt_scatter.xml' and prefix+'download_agent/'+entry.findtext('dagent') in files
  parts=ET.fromstring(files[prefix+'MT6890_openwrt_scatter.xml']).findall('.//partition_index')
  assert len(parts)==45 and parts[44].findtext('partition_name')=='pmt'
  for p,v in zip(parts,layout['partitions']):
   assert p.findtext('partition_name')==v['name'] and int(p.findtext('linear_start_addr'),0)==int(p.findtext('physical_start_addr'),0)==v['offset'] and int(p.findtext('partition_size'),0)==v['bytes']
  p,=[a for a in parts if a.findtext('is_download')=='true']
  assert p.findtext('partition_name')=='boot_a' and prefix+p.findtext('file_name')==img
  assert int(p.findtext('linear_start_addr'),0)==0x13500000 and len(files[img])==int(p.findtext('partition_size'),0)==0x2000000
  report['verified'][folder]=dict(sha256=H(files[img]),signature_checked=True,partition='boot_a')
  print(folder,'verified')
files['build.json']=json.dumps(report,indent=2).encode()
files['SHA256SUMS']=''.join(H(b)+'  '+n+'\n' for n,b in files.items()).encode()
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for n,b in files.items():z.writestr(n,b)
with zipfile.ZipFile(target) as z:
 assert all(z.read(n)==b for n,b in files.items())
web.write_bytes(ubi);notes.write_bytes(files['README.txt'])
sumfile.write_text(''.join(H(f.read_bytes())+'  '+f.name+'\n' for f in [web,target,notes]),encoding='utf8')
print(sumfile.read_text(encoding='utf8'),target.stat().st_size)
