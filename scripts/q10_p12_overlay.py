from pathlib import Path as P
import hashlib,tarfile,io
r=P(__file__).resolve().parents[1]
d=r/'port/product1'
s=r/'port/product12'
w=r/'out/p12'
files={'usr/lib/q10/q10-'+k+'.lua':d/('q10-'+k+'.lua') for k in ['call','call-state','radio','voice','sms']}
files.update({'usr/libexec/rpcd/q10':d/'q10-rpc','usr/share/rpcd/acl.d/luci-app-q10.json':d/'q10-p12-acl.json','www/luci-static/resources/q10layout.js':d/'q10layout.js','lib/netifd/proto/q10cell.sh':d/'q10cell.sh'})
for k in ['apn','overview','bands','sms','dial']:files['www/luci-static/resources/view/q10/'+k+'.js']=d/('q10-'+k+'.js')
files['usr/sbin/q10-imei']=d/'q10-imei'
files['www/luci-static/resources/view/q10/imei.js']=d/'q10-imei.js'
files['usr/share/q10/blk_patched.bin']=s/'blk_patched.bin'
for k in ['15_q10_radio.js','29_ports.js']:files['www/luci-static/resources/view/status/include/'+k]=s/k
for k in ['q10-sim-apn','q10-sim-watch','q10-host-lan','q10-ports']:files['usr/sbin/'+k]=s/k
files['usr/sbin/q10-history']=w/'q10-history'
files['usr/lib/q10/q10-history.lua']=s/'q10-history.lua'
for live in [False,True]:
 name='live' if live else 'overlay'
 sums=[]
 with tarfile.open(w/(name+'.tar'),'w',format=tarfile.GNU_FORMAT) as t:
  for path,p in files.items():
   if live and ('netifd' in path or 'sim-' in path or 'host-lan' in path):continue
   b=p.read_bytes() if p.name in ('q10-history','blk_patched.bin') else p.read_text('utf-8-sig').encode()
   if live and path.endswith('/apn.js'):
    b=b'\n'.join(line for line in b.splitlines() if b"var auto=" not in line and b"auto.default=" not in line).replace(b"var w=auto.getUIElement(section);if(w)w.setValue('0');",b"")
   info=tarfile.TarInfo(path);info.size=len(b)
   info.mode=0o755 if path.startswith(('usr/libexec/','usr/sbin/','lib/netifd/')) else 0o644
   t.addfile(info,io.BytesIO(b))
   sums.append(hashlib.sha256(b).hexdigest()+'  '+path)
 (w/(name+'.sha256')).write_bytes(('\n'.join(sums)+'\n').encode())
