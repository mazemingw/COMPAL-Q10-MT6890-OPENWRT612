"""Package the signed OTG kernel and the verified Q10 SS root. No device I/O."""
from pathlib import Path
import hashlib, json, shutil, xml.etree.ElementTree as ET
from mtk_boot import audit_boot_data
R=Path(__file__).resolve().parents[1]
D=Path('C:/q10-openwrt-product12b-20261215')
base=Path('C:/q10-openwrt-product9-20261215')
v=R/'out/q10-vbus-compare'
b=R/'out/p12/signed/boot-q10-product12-signed.img'
u=R/'out/p12/rootfs12b-final.ubi'
L=R/'layouts/compal-cat-q10-nand-v1.json'
layout=json.loads(L.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(b)=='5ba92d8e09a20cb34fb901b3332621b071bf2eeb3b873b1ff153a6cda8cf9aa6'
audit=audit_boot_data(b.read_bytes(),b.name)
assert audit['header_hash_valid'] and audit['mkbootimg_id_valid']
assert sha(u)=='66258ed6c9ae797d220deeedfd66eabe35b638fec43600c59fffc83c377f255d'
assert sha(v/'mtu3.ko')=='c19aa22c1e53e338dc384eb882a75c3c516572a7a56d89e840640ec45c5c8e6e'
with u.open('rb') as f:
 while blk:=f.read(layout['eraseblock_bytes']):
  assert len(blk)==262144 and blk[:4]==b'UBI#'
img='images/boot-q10-product12-signed.img'
root='images/rootfs-q10-product12.ubi'
select={'boot_a':img,'boot_b':img,'rootfs_a':root}
tree=ET.parse(base/'scatter-update.xml')
parts=tree.findall('./storage_type/partition_index')
assert len(parts)==45 and len(layout['partitions'])==44
for p,e in zip(parts,layout['partitions']):
 assert p.get('name')=='SYS'+str(e['index']) and p.findtext('partition_name')==e['name']
 assert all(int(p.findtext(k),16)==e['offset'] for k in ('physical_start_addr','linear_start_addr'))
 assert int(p.findtext('partition_size'),16)==e['bytes']
assert parts[-1].findtext('partition_name')=='pmt' and parts[-1].findtext('operation_type')=='RESERVED'
assert not D.exists()
(D/'images').mkdir(parents=True)
why=D/'USB3'
why.mkdir()
for s,target in [(b,D/img),(u,D/root),(L,D/L.name)]:
 shutil.copyfile(s,target);assert sha(s)==sha(target)
for p in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:
 shutil.copyfile(base/p,D/p)
for f in ['rndis.patch','qemu-placement-test.json','config','host.dtb']:
 shutil.copyfile(R/'out/p12'/f,why/f)
shutil.copyfile(R/'USB3-ROOT-CAUSE.md',why/'USB3-ROOT-CAUSE.md')
for p in parts:
 name=p.findtext('partition_name')
 p.find('file_name').text=select.get(name,'NONE')
 p.find('is_download').text='true' if name in select else 'false'
tree.write(D/'scatter-update.xml',encoding='utf-8',xml_declaration=True)
ft=ET.parse(base/'flash-update.xml')
ft.find('dagent').text=str(D/'DA_Q10_FULL_RECOVERY.bin')
ft.find('scatter').text=str(D/'scatter-update.xml')
ft.write(D/'flash-update.xml',encoding='utf-8',xml_declaration=True)
ft=ET.parse(D/'flash-update.xml')
assert Path(ft.findtext('dagent')).is_file()
chosen={}
for p in ET.parse(ft.findtext('scatter')).findall('./storage_type/partition_index'):
 if p.findtext('is_download')=='true':
  n=p.findtext('partition_name');rel=p.findtext('file_name')
  assert not Path(rel).is_absolute() and (D/rel).stat().st_size<=int(p.findtext('partition_size'),16)
  chosen[n]=rel
assert chosen==select
report=dict(release='PRODUCT12B',layout=layout['id'],selected=chosen,signature=audit,rootfs_sha256=sha(u),rootfs_bytes=u.stat().st_size,mtu3_sha256=sha(v/'mtu3.ko'),contains_private_device_data=True,hotload_verified=False,cold_boot_verified=False,live_voice_verified=False,previous_ntc_live_verified=True,sms_badge_test="synthetic")
(D/'packing-verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
(D/'README.txt').write_text((R/'PRODUCT12B.md').read_text(encoding='utf8'),encoding='utf-8-sig')
shutil.copyfile(R/'PRODUCT12B.md',D/'PRODUCT12B.md')
shutil.copyfile(R/'out/p11/live11.SHA256SUMS',D/'modules.sha256')
shutil.copyfile(R/'out/p12/overlay.sha256',D/'overlay.sha256')
sums=D/'SHA256SUMS'
sums.write_text(''.join(sha(p)+'  '+p.relative_to(D).as_posix()+'\n' for p in sorted(D.rglob('*')) if p.is_file() and p!=sums))
for l in sums.read_text().splitlines():
 h,n=l.split('  ',1);assert sha(D/n)==h
print(D,chosen,sha(u))
