from pathlib import Path as P
import hashlib,shutil,xml.etree.ElementTree as ET,zipfile,sys
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
term='--terminal-fix' in sys.argv
charge='--charge-fix' in sys.argv
d=P.home()/'Downloads'/('Q10-P20-TerminalFix' if term else 'Q10-P20')
o=P('out/p20-term' if term else 'out/p20')
if charge:
 d=P.home()/'Downloads/Q10-P20-R3'
 o=P('out/p20-charge')
prev=P('C:/q10-openwrt-product12b-20261215')
boot=P('out/p20/signed/boot.img')
ubi=o/'rootfs-p20.ubi'
assert sha(boot)=='ac9752564e40ba1dae7b5a71a006a4b297473c5f6bf2331746342532bd10b169'
assert sha(ubi) in P('out/q10pack/Data.ChargeFix.cs' if charge else 'out/q10pack/Data.TerminalFix.cs' if term else 'tools/Q10Pack/Data.cs').read_text()
with ubi.open('rb') as f:
 while b:=f.read(262144):assert len(b)==262144 and b[:4]==b'UBI#'
assert not d.exists()
(d/'images').mkdir(parents=True)
for f in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:
 assert sha(prev/f) in P('tools/Q10Pack/Data.cs').read_text()
 shutil.copy2(prev/f,d/f)
shutil.copy2(boot,d/'images/boot.img')
shutil.copy2(ubi,d/'images/rootfs-p20.ubi')

shutil.copy2('port/product20/README.md',d/'README.txt')
if charge:
 t=(d/'README.txt').read_text(encoding='utf8').replace('Q10-P20-LuCI','Q10-P20-R3-LuCI').replace('Q10Pack-P20.exe','Q10Pack-P20-R3.exe')
 (d/'README.txt').write_text('P20 R3 · 沿用 P19 充电控制和 P20 终端修复，调整拔线检测和充电口复检。需充电芯片确认 DCP 后才尝试 9V，未实测恢复 9V。P20 在线更新请用带 LuCI 后缀的签名镜像。\n\n'+t,encoding='utf-8-sig')
if term:
 t=(d/'README.txt').read_text(encoding='utf8').replace('Q10-P20-LuCI','Q10-P20-TerminalFix-LuCI').replace('Q10Pack-P20.exe','Q10Pack-P20-TerminalFix.exe').replace('D:\\Q10-P20 ','D:\\Q10-P20-TerminalFix ')
 (d/'README.txt').write_text('P20 TerminalFix · 2026-12-17\n修复命令行终端反复重连。登录 LuCI 管理员后直接开启，支持 HTTP 和 HTTPS。建议使用 HTTPS。关闭旧页面后强制刷新。每次最长 15 分钟。\n\n'+t,encoding='utf-8-sig')
for mode in ('update',):
 tree=ET.parse(prev/'scatter-update.xml')
 parts=tree.findall('./storage_type/partition_index')
 assert len(parts)==45 and parts[43].findtext('partition_name')=='rootfs_a'
 assert int(parts[43].findtext('linear_start_addr'),16)==0x22080000
 select={'rootfs_a':'images/rootfs-p20.ubi'}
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
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $dir=(Get-Location).Path; if($dir -notmatch '^[A-Za-z]:\\[a-zA-Z0-9_\\-]+$'){throw 'Extract to a short ASCII path such as D:\Q10-P20'}; foreach($line in Get-Content SHA256SUMS){$h,$f=$line -split '  ',2; $a=[Security.Cryptography.SHA256]::Create(); $st=[IO.File]::OpenRead((Join-Path $dir $f)); try{$got=[BitConverter]::ToString($a.ComputeHash($st)).Replace('-','')}finally{$st.Dispose();$a.Dispose()}; if($got -ne $h){throw $f}}; foreach($m in @('update')){[xml]$doc=Get-Content ('entry-'+$m+'.template') -Raw; $doc.SelectSingleNode('/flash-mode/dagent').InnerText=[IO.Path]::Combine($dir,'DA_Q10_FULL_RECOVERY.bin'); $doc.SelectSingleNode('/flash-mode/scatter').InnerText=[IO.Path]::Combine($dir,('scatter-'+$m+'.xml')); $doc.Save([IO.Path]::Combine($dir,('flash-'+$m+'.xml')))}; Write-Host 'OK - flash-update.xml'"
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
for f in (z,ubi):print(f.name,f.stat().st_size,sha(f))

web=d.parent/(d.name+'-LuCI.ubi')
signed=o/'Q10-P20-LuCI.ubi'
if not signed.is_file():raise SystemExit('Copy the verified signed UBI from Ubuntu first')
if sha(signed)!=(o/'verified.sha256').read_text().strip():raise SystemExit('signed image mismatch')
with signed.open('rb') as f:
 if hashlib.sha256(f.read(ubi.stat().st_size)).hexdigest()!=sha(ubi):raise SystemExit('rootfs mismatch')
 footer=f.read()
 if len(footer)!=72 or footer[:8]!=b'Q10S'+(20).to_bytes(4,'big'):raise SystemExit('bad P20 footer')
with web.open('xb') as out, signed.open('rb') as f:
 shutil.copyfileobj(f,out)
print(web,sha(web))
