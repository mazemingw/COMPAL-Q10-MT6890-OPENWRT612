"""Prepare an offline Q10 partition-layout draft and verify migration inputs.

This is intentionally not a Flash Tool download configuration: the DA PMT
update procedure, NAND OOB/bad-block relocation, and new root boot are pending.
"""
from pathlib import Path
import copy,gzip,hashlib,json,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
proposal=json.loads((ROOT/'evidence/repartition/proposal.json').read_text(encoding='utf-8'))
backup=ROOT/'evidence/preflash/20261211-212808'
output=ROOT/'out/repartition-draft';output.mkdir(parents=True,exist_ok=True)
images=output/'relocation-images';images.mkdir(exist_ok=True)
items=[]
for p in proposal['relocated_partitions']:
 digest=hashlib.sha256();size=0;target=images/(p['name']+'.img')
 with gzip.open(backup/p['backup_file'],'rb') as src,target.open('wb') as dst:
  while block:=src.read(1048576):digest.update(block);size+=len(block);dst.write(block)
 assert size==p['bytes'] and digest.hexdigest()==p['backup_sha256'],p['name']
 items.append(dict(name=p['name'],bytes=size,sha256=digest.hexdigest(),file=str(target),old_offset=p['old_offset'],new_offset=p['new_offset']))
template=ROOT.parent/'guanfang-yuanbanbao/BM1R1A.GLO_023.040/MT6890_openwrt_scatter.xml'
tree=ET.parse(template).getroot();storage=tree.find('storage_type');parts=storage.findall('partition_index')
byname={p.findtext('partition_name'):p for p in parts}
for p in parts:
 p.find('is_download').text='false';p.find('file_name').text='NONE'
for p in parts[27:]:storage.remove(p)
for i,x in enumerate(items,27):
 p=copy.deepcopy(byname[x['name']]);p.set('name','SYS'+str(i))
 for field in ['linear_start_addr','physical_start_addr']:p.find(field).text=x['new_offset']
 storage.append(p)
root=copy.deepcopy(byname['rootfs_a']);root.set('name','SYS'+str(27+len(items)))
for field in ['linear_start_addr','physical_start_addr']:root.find(field).text=proposal['consolidated_partition']['offset']
root.find('partition_size').text=hex(proposal['consolidated_partition']['bytes']);storage.append(root)
pmt=copy.deepcopy(byname['pmt']);pmt.set('name','SYS'+str(28+len(items)));storage.append(pmt)
ET.indent(tree);ET.ElementTree(tree).write(output/'DRAFT-scatter-NO-DOWNLOAD.xml',encoding='utf-8',xml_declaration=True)
parts=storage.findall('partition_index');assert all(x.findtext('is_download')=='false' for x in parts)
assert len(parts)==45
record=dict(status='draft_only_not_flashable',relocated_images=items,rootfs=proposal['consolidated_partition'],download_entries=0,physical_migration_or_pmt_update_tested=False,raw_oob_or_bad_block_metadata_in_inputs=False)
(output/'manifest.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print('Prepared',len(items),'hash-verified relocation images and a disabled draft scatter; no device access')
