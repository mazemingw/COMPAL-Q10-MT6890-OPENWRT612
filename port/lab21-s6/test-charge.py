from pathlib import Path
import subprocess as sp,os,concurrent.futures
dash='/usr/bin/busybox'
import tempfile
base=Path(__file__).resolve().parent
tmp=tempfile.TemporaryDirectory()
script=Path(tmp.name)/'test-lab21.sh'
src=(base/'q10-charge').read_text()
sp.run([dash,'sh','-n','q10-charge'],cwd=base,check=True)
pre="""caseid=$1
count=0
mode=rndis
fc=1
a=2; s=3; c=0; state="not attached"
vb=3750000; v=5025000; ntc=24000; stat=1; ib=500000; by=0; hot=320; err=0
case "$caseid" in
 six|sixunknown|sixsdp|sixcdp|sixbc|sixdata|sixgated|sixfault|sixmissing)
   s=6
   case "$caseid" in sixdata)c=1;state=configured;;sixgated)ib=0;;esac;;
 nobat)ib=0;;tiny)ib=10000;;ibmissing)ib=;;unknownport)s=0;;host)mode=host;;off)fc=0;;low)vb=3120000;;full)stat=4;;hot)hot=730;;badadc)err=1;;
 cold)ntc=5000;;missing)ntc=;;noCC)a=0;;unknown)c=;;pc)state=configured;c=1;;sdp)s=2;;cdp)s=5;;
 hight)v=9100000;;bypass)by=1;;dcp)s=4;;highbat)vb=4280000;;recover)vb=3100000;;
 stale|stuck|replug|glitch|bad_adc|stalezero|no_telemetry|disabled|old_cache|still_powered|stale_pc|no_CC)
  a=0;s=0;v=0;stat=2;state=configured;c=1
  case "$caseid" in
   bad_adc) err=1;; stalezero)c=0;; no_telemetry)stat=;;disabled)fc=0;;
   old_cache|still_powered)v=5000000;stat=1;;no_CC)a=;;
  esac;;
esac
uci(){ case "$3" in *.mode) echo "$mode";; *) echo "$fc";; esac; }
logger(){ echo "log $3"; }
ev(){
 echo "event $count $1"
 case "$1" in
 disconnect) if [ "$caseid" != stuck ];then c=0;state="not attached";fi;;
 detect) case "$caseid" in sixunknown)s=6;;sixsdp)s=2;;sixcdp)s=5;;six|nstd) s=3;;late) if [ "$n" -gt 1 ];then s=4;fi;;refuse) return 1;;*)s=4;;esac;;
 request9) if [ "$caseid" != novolt ];then v=9000000;fi;;
 release)v=5000000;;
 esac
 return 0
}
sleep(){
 count=$((count+$1))
 if [ "$count" -gt 102 ];then exit 0;fi
 case "$caseid" in
 stale|stalezero|old_cache)
  if [ "$caseid" = old_cache ] && [ "$count" -ge 6 ] && [ "$count" -lt 14 ];then stat=2;v=0;fi
  if [ "$count" -ge 14 ] && [ "$a" = 0 ];then a=2;s=4;v=5000000;stat=1;fi;;
 stale_pc) if [ "$count" -ge 14 ];then a=2;s=2;v=5000000;stat=1;state=configured;c=1;fi;;
 replug) if [ "$count" -ge 3 ];then a=2;s=2;stat=1;v=5000000;fi;;
 glitch) if [ "$count" -ge 3 ];then a=2;fi;;
 recover) if [ "$count" -gt 16 ];then vb=3600000;fi;;
 raced) if [ "$count" -ge 4 ];then c=1;state=configured;fi;;
 swap) if [ "$count" -ge 7 ];then s=2;fi;;
 detach) if [ "$count" -ge 9 ];then s=0;a=0;v=0;fi;;
 warm) if [ "$count" -ge 18 ];then ntc=43000;fi;;
 esac
 return 0
}
telem(){
 echo source_type=$s
 echo fast_pending=0
 echo ref_active=0
 if [ "$caseid" = sixfault ];then echo ref_fault=1;else echo ref_fault=0;fi
 case "$caseid" in sixbc)echo bc12_en=1;;sixmissing) :;;*)echo bc12_en=0;;esac
 echo ibat_ua=$ib
 echo status=$stat
 echo vbat_uv=$vb
 echo vbus_uv=$v
 echo ntc_mc=$ntc
 echo charger_junction_decic=$hot
 echo bypass=$by
 echo adc_error=$err
}
"""
t=src.replace("awk -F= '/^ref_active","telem | awk -F= '/^ref_active").replace('\nport() {','\nport() {\n return 0').replace('awk -F= -v phase=', 'telem | awk -F= -v phase=').replace(" }' \"$p/telemetry\" 2>/dev/null"," }' 2>/dev/null")
t=t.replace('grep -qx ref_active=1 "$p/telemetry"','false')
t=t.replace('awk -F= -v stage=', 'telem | awk -F= -v stage=')
t=t.replace('[ -w "$p/negotiate" ] && [ -r "$p/source" ] && [ -r "$cc" ]','true')
t=t.replace('$(sed -n \'s/^vbus_uv=//p\' "$p/telemetry")','$v')
t=t.replace('grep -qx ref_active=1 "$p/telemetry"','false')
t=t.replace('awk -F= -v stage=', 'telem | awk -F= -v stage=')
t=t.replace('[ -w "$p/recheck" ]','false').replace('echo detect > "$p/recheck"', 'ev recheck')
for action in ['adopt','board-detect','keep','release' ,'detect','request9','disconnect','connect']:
 t=t.replace('echo '+action+' > '+('"$u/soft_connect"' if action in ('disconnect','connect') else '"$p/negotiate"'),'ev '+action)
t=t.replace('awk -F= \'\n  /^vbus_uv','telem | awk -F= \'\n  /^vbus_uv').replace('\' "$p/telemetry" 2>/dev/null',"\' 2>/dev/null")
t=t.replace('grep -qx ref_active=1 "$p/telemetry"','false')
t=t.replace('awk -F= -v stage=', 'telem | awk -F= -v stage=')
t=t.replace('[ -w "$u/soft_connect" ]','true').replace('/tmp/q10','./mock-$caseid')
assert '> "$u/' not in t and '> "$p/' not in t and '"$p/telemetry"' not in t
script.write_text(pre+t,newline='\n')
def test(case):
 r=sp.run([dash,"sh",script.name,case],cwd=script.parent,capture_output=True,text=True,timeout=110)
 o='\n'.join(x for x in r.stdout.splitlines() if x.startswith('event ') or 'verified VBUS' in x)
 assert not r.stderr and not r.returncode,(case,r.stderr,o)
 requests=o.count(' request9')
 if case in ['stale','stalezero','old_cache','stuck','stale_pc']:
  assert o.count(' disconnect')==(1 if case in ('stuck','stale_pc') else 2),(case,o)
  assert requests==(0 if case in ('stuck','stale_pc') else 1),(case,o)
  if requests:assert 'verified VBUS 9000000' in o,(case,o)
  assert 'event %s disconnect'%('7' if case=='old_cache' else '3') in o,(case,o)
  if case=='stale': print(o)
 elif case=='hight':
  assert 'verified existing 9V input' in r.stdout and ' adopt' in o and requests==0,(case,o)
  assert o.count(' release')==o.count(' disconnect')==o.count(' connect')==1,(case,o)
  print(case,'ok',flush=True);return
 elif case in ['six','nstd','late','recover','unknownport','dcp','warm','detach']:
  assert requests==1,(case,o)
  if case!='detach':assert 'verified VBUS 9000000' in o,(case,o)
  if case=='recover':assert 'event 18 disconnect' in o,(case,o)
 elif case=='novolt':assert 1<=requests<=3 and 'verified VBUS' not in o,(case,o)
 else: assert not requests,(case,o)
 if case in ['refuse']:assert o.count(' detect')==3,(case,o)
 if case not in ['stale','stalezero','old_cache','stuck','stale_pc','late','recover','unknownport','dcp','warm','detach','nstd','refuse','raced','swap','novolt','six','sixunknown','sixsdp','sixcdp']:assert 'event ' not in o,(case,o)
 assert o.count(' disconnect')==o.count(' connect'),(case,o)
 assert o.count(' release')==o.count(' detect'),(case,o)
 print(case,'ok',flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
 list(ex.map(test,'stale stuck replug glitch bad_adc stalezero no_telemetry disabled old_cache still_powered stale_pc no_CC'.split()))
 list(ex.map(test,'six sixunknown sixsdp sixcdp sixbc sixdata sixgated sixfault sixmissing nobat tiny ibmissing unknownport host off low full hot badadc cold missing noCC unknown pc sdp cdp hight bypass highbat nstd late dcp recover raced swap detach warm refuse novolt'.split()))
