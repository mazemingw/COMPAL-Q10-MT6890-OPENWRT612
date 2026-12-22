"""Prepare a small arm64 worker from the local TaierSpeedtest v1.1.0 source."""
from pathlib import Path
import shutil
src=Path(__file__).resolve().parent
top=src.parents[1]
up=top/'reference/taierspeedtest'
out=top/'out/lab45/taier'
out.mkdir(exist_ok=True)
def save(name,s): (out/name).write_bytes(s.encode())
for n in ('sockopt_linux.go','sockopt_other.go','netbind.go'):
    shutil.copyfile(up/n,out/n)
for n in ('meter.go','meter_test.go'):
    shutil.copyfile(src/n,out/n)
s=(up/'protocol.go').read_text('utf8')
s=s.replace('Timeout: timeout, Transport: tr','Timeout: timeout, Transport: tr, CheckRedirect: noRedirect')
save('protocol.go',s)
s=(up/'main.go').read_text('utf8')
def section(a,b):return s[s.index(a):s.index(b,s.index(a))]
save('subset.go','package main\nimport ("strings";"fmt";"crypto/rand";"encoding/hex")\n'+section('var isps','type ProbeResult')+section('func normalizeProvince','func mappedProvinceCity')+section('func makeIMEI','func applyMode')+section('func fmtSpeed','func speedColor'))
s=(up/'measure.go').read_text('utf8')
assert s.count('lastDelta = delta')==1
s=s.replace('lastDelta = delta','lastDelta = delta\n\t\tpublishSample(index, preheat, speed)')
s=s.replace('buf = append(buf, tmp[:n]...)','if len(buf)>65536 { return }; buf = append(buf, tmp[:n]...)')
save('measure.go',s)
save('go.mod','module q10taier\n\ngo 1.23.0\n')
