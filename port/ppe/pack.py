"""Windows P20 R3 boot-only lab. Build local files, never open SPFT or a USB port."""
from pathlib import Path
import gzip,hashlib,json,sys,os,shutil,struct,subprocess as sp,xml.etree.ElementTree as ET,zipfile
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts'))
from mtk_boot import audit_boot_data,align
from fdt import read_fdt
dl=Path.home()/'Downloads'
src=dl/'Q10-P20-R3'
out=root/'out/ppe'
dest=out/'Q10-P20-PPE-Lab5'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not __debug__: raise RuntimeError('assertions required')
def check(p,h):
 if digest(p)!=h: raise ValueError('SHA256 mismatch: '+str(p))
boot=src/'images/boot.img'
check(boot,'ac9752564e40ba1dae7b5a71a006a4b297473c5f6bf2331746342532bd10b169')
check(src/'scatter-update.xml','a2fce376cf2ee75ce4e7bbce67fdb3da61fe3ffb5efb88e627ba662f235e2a9f')
check(src/'images/rootfs-p20.ubi','d6e80f7feb8ac9cc255cf62fa7576ad61e9fcd03d32e1b6b280b89e361002e16')
check(src/'DA_Q10_FULL_RECOVERY.bin','7abe0b8ccc01ec3f25036f1d44f48b2ed8c35f6a6409e5c15a4d924fa70e50c4')
assert not dest.exists() and not dest.with_suffix('.zip').exists()
ub=out/'rootfs.ubi'
if not ub.exists():
 try:os.link(src/'images/rootfs-p20.ubi',ub)
 except OSError:shutil.copyfile(src/'images/rootfs-p20.ubi',ub)
check(ub,digest(src/'images/rootfs-p20.ubi'))
orig=read_fdt((out/'p20.dtb').read_bytes())[0]
results={}
for name,dt in [('01-med','q10-med')]:
 blob=(out/(dt+'.dtb')).read_bytes()
 tree=read_fdt(blob)[0]
 assert set(tree)-set(orig)=={'/ppe@15100000'}
 for n in orig:
  if n not in ['/','/emimpu@10226000']:assert orig[n]==tree[n],n
 assert ('compal,usb-downlink' in tree['/ppe@15100000'])==False
 t=out/name
 sp.run([sys.executable,str(root/'scripts/pack_p12_boot.py'),'--kernel-dir',str(out),
  '--nfi-status','okay','--dtb',str(out/(dt+'.dtb')),'--output-dir',str(t),
  '--candidate-name','boot.img'],check=True,stdout=sp.DEVNULL)
 data=(t/'boot.img').read_bytes()
 size=struct.unpack_from('<I',data,8)[0]
 table=2048+align(size,2048)
 assert data[table+64:table+64+len(blob)]==blob
 assert gzip.decompress(data[2048:2048+size])==(out/'Image').read_bytes()
 results[name]=t/'boot.img'
results['99-rollback']=boot
report={}
for name,path in results.items():
 audit=audit_boot_data(path.read_bytes(),path.name)
 assert audit['image_signature_valid_with_delegated_key'] and audit['root_signature_valid_with_embedded_key']
 assert path.stat().st_size==0x2000000
 report[name]={'sha256':digest(path),'bytes':path.stat().st_size,'signature_checked':True}
 print(name,report[name]['sha256'])
dest.mkdir()
(dest/'images').mkdir()
for f in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:
 shutil.copyfile(src/f,dest/f)
for name,path in results.items():
 scatter=ET.parse(src/'scatter-update.xml')
 part=scatter.findall('.//partition_index')
 assert len(part)==45 and len({p.findtext('partition_name') for p in part})==45
 for p in part:
  isboot=p.findtext('partition_name')=='boot_a'
  if isboot:
   assert int(p.findtext('linear_start_addr'),0)==int(p.findtext('physical_start_addr'),0)==0x13500000
   assert int(p.findtext('partition_size'),0)==0x2000000
  p.find('is_download').text='true' if isboot else 'false'
  p.find('file_name').text='images/'+name+'.img' if isboot else 'NONE'
 assert [p.findtext('partition_name') for p in part if p.findtext('is_download')=='true']==['boot_a']
 shutil.copyfile(path,dest/'images'/(name+'.img'))
 scatter.write(dest/('scatter-'+name+'.xml'),encoding='utf-8',xml_declaration=True)
 entry=ET.parse(src/'entry-update.template')
 entry.find('scatter').text='scatter-'+name+'.xml'
 entry.write(dest/('entry-'+name+'.template'),encoding='utf-8',xml_declaration=True)
prep=(src/'Prepare.cmd').read_text(encoding='ascii').replace("@('update')","@('01-med','99-rollback')").replace("OK - flash-update.xml","OK - flash-01-med.xml / flash-99-rollback.xml").replace("D:\\Q10-P20","D:\\Q10PPE")
assert "flash-01-med.xml" in prep and "99-rollback')" in prep
(dest/'Prepare.cmd').write_text(prep,encoding='ascii')
(dest/'README.txt').write_text(Path(__file__).with_name('README.md').read_text(encoding='utf-8'),encoding='utf-8-sig')
(dest/'build.json').write_text(json.dumps(dict(verified=report,Image=digest(out/'Image'),qemu=json.loads((out/'qemu-placement-test.json').read_text()),tested_on_device=False),indent=2))
for f in ['status.sh','test-window.sh']:
 (dest/f).write_bytes(Path(__file__).with_name(f).read_bytes().replace(b'\r\n',b'\n'))
files=sorted(f for f in dest.rglob('*') if f.is_file())
(dest/'SHA256SUMS').write_text(''.join(digest(f)+'  '+f.relative_to(dest).as_posix()+'\n' for f in files),encoding='ascii')
z=dest.with_suffix('.zip')
with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as arc:
 for f in files+[dest/'SHA256SUMS']:arc.write(f,f.relative_to(dest).as_posix())
with zipfile.ZipFile(z) as arc:
 assert arc.testzip() is None
 for line in arc.read('SHA256SUMS').decode().splitlines():
  h,n=line.split('  ',1)
  assert hashlib.sha256(arc.read(n)).hexdigest()==h
z.with_suffix('.zip.sha256').write_text(digest(z)+'  '+z.name+'\n',encoding='ascii')
print(z,z.stat().st_size,digest(z))
from portable import make_portable
make_portable(z)
