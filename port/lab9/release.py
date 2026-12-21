from pathlib import Path
import hashlib,os,sys,json,gzip,struct,xml.etree.ElementTree as ET,zipfile
src=Path(__file__).resolve().parent
root=src.parents[1]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
out=root/'out/lab9'
dl=Path.home()/'Downloads'
d=Path(sys.argv[1]).resolve()
assert __debug__ and d.name.startswith('Q10_P20_Lab9_Update_')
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
  assert h(b)=='faf54b7fe5bbfc46672a7c28ecbdfae833ea608cad2954a4f4ee7a9a80891f08'
  a=audit_boot_data(b,v['name'])
  assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
  size=struct.unpack_from('<I',b,8)[0];kernel=gzip.decompress(b[2048:2048+size])
  assert kernel==(out/'Image').read_bytes() and b'q10-lab9@mt6890' in kernel and b'#Lab9 SMP' in kernel
  dt=(out/'p20-fdt.dtb').read_bytes();t=2048+align(size,2048)+64
  assert b[t:t+len(dt)]==dt
 else:
  assert h(b)=='16b84187a80e6bf3115eb655ef783d1410e0163068d8e5746a7237a87d689ce5'
  assert b==(out/'Lab9-LuCI.ubi').read_bytes()[:-72]

exe='Q10Pack-P20-Lab9.exe'
files={exe:(root/'out/q10pack'/exe).read_bytes(),'Q10-P20-Lab9-LuCI.ubi':(out/'Lab9-LuCI.ubi').read_bytes(),'Q10-P20-Lab9-说明.txt':(src/'说明.txt').read_text(encoding='utf8').replace('\n','\r\n').encode('utf-8-sig')}
assert h(files['Q10-P20-Lab9-LuCI.ubi'])=='20dfa9aa3e2d097a4d6c3a9c6a80602ceb4a5647be9d9285baa2c985a1de137a'
files['Q10-P20-Lab9-SHA256SUMS.txt']=''.join(h(b)+'  '+n+'\n' for n,b in files.items()).encode()
prior={exe:'70e4544ab0a546f7641f370546e71fe8c5cbd1d7b431db1c211c480ac2ff173a','Q10-P20-Lab9-说明.txt':'46a92a5f25457da1941dd32be47a52c5dd4ecbcc29134c49f2a979fb19594155','Q10-P20-Lab9-SHA256SUMS.txt':'d1882d88b75fe2d829163554975f4fb7582763f2636a17ed4861d2bb820ea821'}
for n,b in files.items():
 f=dl/n
 if f.exists():assert h(f.read_bytes()) in (prior.get(n),h(b))
for n,b in files.items():
 f=dl/n
 if f.exists() and h(f.read_bytes())==prior.get(n):
  tmp=f.with_name(n+'.new')
  with tmp.open('xb') as fp:fp.write(b)
  assert h(tmp.read_bytes())==h(b)
  os.replace(tmp,f)
 if not f.exists():
  with f.open('xb') as fp: fp.write(b)
 assert f.read_bytes()==b
 print(f,len(b),h(b))
