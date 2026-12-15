from pathlib import Path as P
import tarfile,hashlib
r=P(__file__).resolve().parents[1]
files={'usr/lib/q10/'+n+'.lua':n+'.lua' for n in ['q10-phone','q10-call','q10-radio','q10-voice']}
files.update({'usr/libexec/rpcd/q10':'q10-rpc','usr/share/rpcd/acl.d/luci-app-q10.json':'q10-p11-acl.json','www/luci-static/resources/q10-phone-header.js':'q10-phone-header.js','www/luci-static/resources/view/q10/dial.js':'q10-dial.js','www/luci-static/resources/view/q10/sms.js':'q10-sms.js','lib/q10/q10_power.ko':'q10_power.ko','usr/sbin/q10-voice':'q10-voice'})
w=r/'out/p11'
sums=[]
with tarfile.open(w/'overlay.tar','w',format=tarfile.GNU_FORMAT) as t:
 for name,src in files.items():
  p=(w if src in ('q10_power.ko','q10-voice') else r/'port/product1')/src
  info=t.gettarinfo(str(p),arcname=name)
  info.mode=0o755 if name in ['usr/libexec/rpcd/q10','usr/sbin/q10-voice'] else 0o644
  with p.open('rb') as f:t.addfile(info,f)
  sums.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name)
(w/'overlay.sha256').write_bytes(('\n'.join(sums)+'\n').encode())
