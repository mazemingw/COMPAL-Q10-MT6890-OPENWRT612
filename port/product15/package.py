from pathlib import Path as P
import hashlib,shutil,xml.etree.ElementTree as ET,zipfile,sys
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
d=P.home()/'Downloads/Q10-P15'
o=P('out/p15')
prev=P('C:/q10-openwrt-product12b-20261215')
boot=o/'signed/boot.img'
ubi=o/'rootfs-p15.ubi'
assert sha(boot)=='fb6854ea5d7f88fda8926d9a6954214f9780d8dba0b7303fc446da9271c806ab'
assert sha(ubi) in P('tools/Q10Pack/Data.cs').read_text()
with ubi.open('rb') as f:
 while b:=f.read(262144):assert len(b)==262144 and b[:4]==b'UBI#'
assert not d.exists()
(d/'images').mkdir(parents=True)
for f in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:
 assert sha(prev/f) in P('tools/Q10Pack/Data.cs').read_text()
 shutil.copy2(prev/f,d/f)
shutil.copy2(boot,d/'images/boot.img')
shutil.copy2(ubi,d/'images/rootfs-p15.ubi')
shutil.copy2(o/'Q10-bridge.tar.gz',d/'Q10-bridge.tar.gz')
shutil.copy2('port/product15/README.md',d/'README.txt')
for mode in ('rootfs','update'):
 tree=ET.parse(prev/'scatter-update.xml')
 parts=tree.findall('./storage_type/partition_index')
 assert len(parts)==45 and parts[43].findtext('partition_name')=='rootfs_a'
 assert int(parts[43].findtext('linear_start_addr'),16)==0x22080000
 select={'rootfs_a':'images/rootfs-p15.ubi'}
 if mode=='update':select.update(boot_a='images/boot.img',boot_b='images/boot.img')
 for p in parts:
  name=p.findtext('partition_name')
  p.find('file_name').text=select.get(name,'NONE')
  p.find('is_download').text='true' if name in select else 'false'
  if name in select:assert (d/select[name]).stat().st_size<=int(p.findtext('partition_size'),16)
 scatter=d/('scatter-'+mode+'.xml')
 tree.write(scatter,encoding='utf-8',xml_declaration=True)
 ft=ET.parse(prev/'flash-update.xml')
 ft.find('dagent').text=str(d/'DA_Q10_FULL_RECOVERY.bin')
 ft.find('scatter').text=str(scatter)
 ft.write(d/('flash-'+mode+'.xml'),encoding='utf-8',xml_declaration=True)
 ft.find('dagent').text='DA_Q10_FULL_RECOVERY.bin'
 ft.find('scatter').text=scatter.name
 ft.write(d/('entry-'+mode+'.template'),encoding='utf-8',xml_declaration=True)
(d/'Prepare.cmd').write_text(r'''@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $dir=(Get-Location).Path; if($dir -notmatch '^[A-Za-z]:\\[a-zA-Z0-9_\\-]+$'){throw 'Extract to a short ASCII path such as D:\Q10-P15'}; foreach($line in Get-Content SHA256SUMS){$h,$f=$line -split '  ',2; $a=[Security.Cryptography.SHA256]::Create(); $st=[IO.File]::OpenRead((Join-Path $dir $f)); try{$got=[BitConverter]::ToString($a.ComputeHash($st)).Replace('-','')}finally{$st.Dispose();$a.Dispose()}; if($got -ne $h){throw $f}}; foreach($m in 'rootfs','update'){[xml]$doc=Get-Content ('entry-'+$m+'.template') -Raw; $doc.SelectSingleNode('/flash-mode/dagent').InnerText=[IO.Path]::Combine($dir,'DA_Q10_FULL_RECOVERY.bin'); $doc.SelectSingleNode('/flash-mode/scatter').InnerText=[IO.Path]::Combine($dir,('scatter-'+$m+'.xml')); $doc.Save([IO.Path]::Combine($dir,('flash-'+$m+'.xml')))}; Write-Host 'OK - flash-rootfs.xml / flash-update.xml'"
if errorlevel 1 echo FAILED - do not flash.
pause
''',encoding='ascii')
files=[f for f in sorted(d.rglob('*')) if f.is_file() and f.name!='SHA256SUMS' and not f.name.startswith('flash-')]
(d/'SHA256SUMS').write_text(''.join(sha(f)+'  '+f.relative_to(d).as_posix()+'\n' for f in files))
files.append(d/'SHA256SUMS')
z=d.with_suffix('.zip')
with zipfile.ZipFile(z,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as a:
 for f in files:a.write(f,f.relative_to(d.parent))
with zipfile.ZipFile(z) as a:assert a.testzip() is None
for f in (z,ubi,d/'Q10-bridge.tar.gz'):print(f.name,f.stat().st_size,sha(f))

web=d.parent/'Q10-P15-LuCI.ubi'
footer=(o/'footer').read_bytes()
assert len(footer)==72 and footer[:8]==b'Q10S'+(15).to_bytes(4,'big')
with web.open('xb') as out, ubi.open('rb') as f:
 shutil.copyfileobj(f,out)
 out.write(footer)
print(web,sha(web))
