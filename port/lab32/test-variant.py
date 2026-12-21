import json,hashlib,sys,gzip,struct,xml.etree.ElementTree as et
from pathlib import Path
s=Path(__file__).resolve().parent
root=s.parents[1]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
from fdt import read_fdt
o=root/'out/lab32'
def digest(b):return hashlib.sha256(b).hexdigest()
def directory(tag):return Path((o/('test-'+tag+'.txt')).read_text(encoding='utf-8-sig').strip())
for tag in ['p16','full-p16']:
 d=directory(tag)
 full=tag.startswith('full')
 alt=tag.endswith('p16')
 assert '直供电版仅供无电池' in (d/'README.txt').read_text(encoding='utf-8-sig')
 name='full'  if full else 'update'
 assert d.name.startswith('Q10_P20_Lab32_'+('DirectPower_' if alt else '')+('Full_' if full else 'Update_'))
 scatter=d/('scatter-'+name+'.xml')
 assert Path(et.parse(d/('flash-'+name+'.xml')).findtext("scatter")).samefile(scatter)
 ps=et.parse(scatter).findall('.//partition_index')
 sel=[p for p in ps if p.findtext('is_download')=='true']
 assert len(ps)==45 and len(sel)==(44 if full else 3)
 for row in (d/'SHA256SUMS').read_text().splitlines():
  h,n=row.split('  ',1);assert digest((d/n).read_bytes())==h
 for p in sel:
  n=p.findtext('partition_name')
  if n in ['boot_a','boot_b']:
   b=(d/p.findtext('file_name')).read_bytes()
   assert digest(b)==(s/('boot.sha256' if not alt else 'p16boot.sha256')).read_text().strip()
   a=audit_boot_data(b,n)
   assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
   size=struct.unpack_from('<I',b,8)[0]
   assert gzip.decompress(b[2048:2048+size])==(o/'Image').read_bytes()
   dt=(o/('p20-fdt.dtb' if not alt else 'p16-fdt.dtb')).read_bytes()
   pos=2048+align(size,2048)+64
   assert b[pos:pos+len(dt)]==dt
   cfg=read_fdt(dt)[0]['/i2c@11c44000/charger@5b']
   assert cfg['compatible'].rstrip(b'\0')==b'compal,q10-rt9467-'+(b'telemetry' if not alt else b'p16legacy')
  if n=='rootfs_a':assert digest((d/p.findtext('file_name')).read_bytes())==(s/'rootfs.sha256').read_text().strip()
  if n.startswith('preloader'):
   assert digest((d/p.findtext('file_name')).read_bytes())=='7bfa0ee049ec02fa8144d68df2f94f4422b97b2e156053bdea9e719456e7d887'
 print(tag,'verified',len(sel),'partitions')
