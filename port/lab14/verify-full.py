from pathlib import Path
import xml.etree.ElementTree as ET
import sys,hashlib,json,csv
src=Path(__file__).resolve().parent
layout=json.loads((src.parents[1]/'layouts/compal-cat-q10-nand-v1.json').read_bytes())['partitions']
def sha(f):
 with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
for path in sys.argv[1:]:
 d=Path(path).resolve()
 assert d.name.startswith('Q10_P20_Lab14_Full_')
 e=ET.parse(d/'flash-full.xml')
 assert Path(e.findtext('scatter')).samefile(d/'scatter-full.xml') and Path(e.findtext('dagent')).samefile(d/'DA_Q10_FULL_RECOVERY.bin')
 nodes=ET.parse(d/'scatter-full.xml').findall('.//partition_index')
 assert len(nodes)==45 and nodes[-1].findtext('partition_name')=='pmt' and nodes[-1].findtext('is_download')=='false'
 sums={}
 for line in (d/'SHA256SUMS').read_text().splitlines():
  h,n=line.split('  ',1)
  f=(d/n).resolve()
  assert f.is_relative_to(d) and sha(f)==h
  sums[f]=h
 assert len(sums)==48
 assert {x.resolve() for x in d.rglob('*') if x.is_file()}==set(sums)|{d/'SHA256SUMS'}
 for p,v in zip(nodes[:44],layout):
  f=(d/p.findtext('file_name')).resolve()
  assert p.findtext('is_download')=='true' and p.findtext('partition_name')==v['name']
  assert int(p.findtext('physical_start_addr'),0)==int(p.findtext('linear_start_addr'),0)==v['offset']
  assert int(p.findtext('partition_size'),0)==v['bytes'] and 0<f.stat().st_size<=v['bytes'] and f in sums
  if v['name'] in ('boot_a','boot_b','rootfs_a'):
   assert sums[f]==(src/('boot.sha256' if v['name'].startswith('boot') else 'rootfs.sha256')).read_text().strip()
 print(d.name, '44 partitions, PMT excluded, 48 files OK')
