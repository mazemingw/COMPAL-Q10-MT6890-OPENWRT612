"""Final audit. Use after check-pack.ps1 generates the three local update trees."""
import hashlib
import re
import subprocess
import sys
from xml.etree import ElementTree as ET
from pathlib import Path
if not __debug__: raise SystemExit("Run without -O")
src=Path(__file__).resolve().parent
repo=src.parents[1]
out=repo/'out/lab91'
def sha(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()
def log(n):
    b=(out/n).read_bytes()
    return b.decode('utf-16' if b.startswith(b'\xff\xfe') else 'utf-8-sig')
subprocess.run([sys.executable,src/'pack.py','--verify-only'],check=True)
inputs=log('arm-input.sha256').splitlines()
for f in (out/'Image',out/'q10-autorate',out/'rootfs.ubi',src.parent/'lab89/net-test.sh'):
    assert f'{sha(f)}  {f.name}' in inputs,f
assert log('views.log').count('PASS ')==4
assert log('reserve.log').count('PASS ')==7
assert 'PASS six ARM network boots' in log('net-runs.log')
for k in ['PASS Lab91 direct base','PASS ARM64 CPUFreq','PASS 36 initramfs','407 TS values','both direct profiles','832680 input cases',
          '42000 rejects','fault handoff']:
    assert k in log('guards.log'),k
for k in ['PASS direct 5V base','PASS Lab91 storage ARM64','PASS zero log ARM64','50000 rate-bound checks','P20 READBACK OK','exclusive direct kernel control','PASS ARM BusyBox modes',
          'PASS repeated local stalls','PASS SIM AArch64']:
    assert k in log('release.log'),k
for kind in ('heavy','paced'):
    for i in range(1,4):
        name=f'arm-{kind}-{i}.log'
        net=log(name)
        assert not re.search(r'BUG:|WARNING: CPU:|Oops:|Kernel panic|Assertion .* failed',net)
        for k in ('PASS Lab89 ARM controller','PASS software-only boot','[OFFLOAD]',
                  'PASS confirmed 4000 kbit seed before load','PASS LAB89 ARM'):
            assert k in net,(k,name)
        a,b=map(int,re.search(r'growth and backoff 4000 -> (\d+) -> (\d+)',net).groups())
        assert a>4000 and 4000<=b<a
        print('PASS',name,4000,a,b)
exe=repo/'out/q10pack/Q10Pack-P20-Lab91-Direct37-Dock.exe'
updates=log('updates.log').splitlines()
assert len(updates)==3
assert log('wpf.log').count('PASS')==4
assert log('embedded.log').count('PASS embedded')==6
assert '256 CTRL2' in log('guards.log')
root=out/'rootfs.ubi'
files=[exe,root,out/'Lab91-LuCI.ubi']
for row,folder in zip(updates,('boot','boot-lab37','boot-p16')):
    assert row.startswith('PASS ')
    p=Path(row[5:])
    notice=(p/'README.txt').read_text(encoding='utf-8-sig')
    assert not re.search(r'官方|023\.040|5\.4|4\.19|Lab37|P16|937 MHz',notice),p
    assert {'boot':'普通版（仅限有电池）','boot-lab37':'9V直供电（无电池、电容版）','boot-p16':'5V直供电（无电池、电容版）'}[folder] in notice
    if folder=='boot':assert '无电池用户禁止刷普通版' in notice
    else:assert '直供电版严禁接电池' in notice
    flash=ET.parse(p/'flash-update.xml')
    assert Path(flash.find('.//scatter').text).samefile(p/'scatter-update.xml')
    sums=(p/'SHA256SUMS').read_text(encoding='utf-8-sig').splitlines()
    assert len(sums)>=7
    for item in sums:
        digest,rel=item.split('  ')
        file=(p/rel).resolve()
        assert file.is_relative_to(p) and sha(file)==digest
    boot=out/folder/'boot.img'
    files.append(boot)
    for f in (boot,root):
        h=sha(f)
        assert h in log('embedded.log').lower()
        assert sha(p/'images'/f.name)==h
    print('PASS',folder,'all update files and project location')
(out/'SHA256SUMS').write_bytes(''.join(f'{sha(p)}  {p.relative_to(repo).as_posix()}\n' for p in files).encode())
print('PASS three-profile Lab91 offline verification',sha(exe))
