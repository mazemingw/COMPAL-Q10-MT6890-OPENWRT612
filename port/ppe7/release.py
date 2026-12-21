from pathlib import Path
import hashlib,os,sys,json,gzip,struct,xml.etree.ElementTree as ET,zipfile
src=Path(__file__).resolve().parent
root=src.parents[1]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
out=root/'out/ppe7'
dl=Path.home()/'Downloads'
d=Path(sys.argv[1]).resolve()
assert __debug__ and d.name.startswith('Q10_P20_PPE_Lab7_AB_Update_')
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
  assert h(b)=='b91b90abfec9c4c238e2749987b0551dd0a53ff54d055687d41167f0f32ff6f5'
  a=audit_boot_data(b,v['name'])
  assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
  size=struct.unpack_from('<I',b,8)[0];kernel=gzip.decompress(b[2048:2048+size])
  assert kernel==(out/'Image').read_bytes() and b'q10-ppe-lab7@mt6890' in kernel and b'wifi_queued=' in kernel
  dt=(root/'out/ppe/q10-med.dtb').read_bytes();t=2048+align(size,2048)+64
  assert b[t:t+len(dt)]==dt
 else:
  assert h(b)=='74f70e395f8be225d069794208f96b6dd980559d591d599c1e60fab0472d295d'
  assert b==(out/'Lab7-LuCI.ubi').read_bytes()[:-72]
exe='Q10Pack-P20-PPE-Lab7-AB.exe'
files={exe:(root/'out/q10pack'/exe).read_bytes(),'Lab7-Test.cmd':(src/'Lab7-Test.cmd').read_text(encoding='ascii').replace('\n','\r\n').encode('ascii'),'README.txt':(src/'README.txt').read_text(encoding='utf8').encode('utf-8-sig')}
files['SHA256SUMS']=''.join(h(b)+'  '+n+'\n' for n,b in files.items()).encode()
zpath=dl/'Q10-P20-PPE-Lab7-AB-Kit.zip'
assert not zpath.exists() and not (dl/exe).exists()
with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for f,b in files.items():z.writestr(f,b)
with zipfile.ZipFile(zpath) as z:assert all(z.read(f)==b for f,b in files.items())
(dl/exe).write_bytes(files[exe]);assert (dl/exe).read_bytes()==files[exe]
(dl/'Q10-P20-PPE-Lab7-说明.txt').write_bytes(files['README.txt'])
s=h(zpath.read_bytes())+'  '+zpath.name+'\n'+h(files[exe])+'  '+exe+'\n'
(dl/'Q10-P20-PPE-Lab7-SHA256SUMS.txt').write_text(s,encoding='ascii')
print(s)
