from pathlib import Path
import shutil,tarfile,hashlib
src=Path(__file__).resolve().parent
out=src.parents[1]/'out/termfix'
p=out/'payload'
(p/'q10-term').mkdir(parents=True,exist_ok=True)
for f in ['terminal.js','install.sh','q10-pty-admin.json','q10term']:shutil.copyfile(src/f,p/f)
shutil.copyfile(out/'q10-pty',p/'q10-pty')
for target,name in [('xterm.js','xterm/lib/xterm.js'),('xterm.css','xterm/css/xterm.css'),('addon-fit.js','addon-fit/lib/addon-fit.js'),('LICENSE.xterm','xterm/LICENSE'),('LICENSE.fit','addon-fit/LICENSE')]:
 shutil.copyfile(out/'node_modules/@xterm'/name,p/'q10-term'/target)
files=sorted(f for f in p.rglob('*') if f.is_file() and f.name!='SHA256SUMS')
s=p/'SHA256SUMS'
s.write_bytes(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(p).as_posix()+'\n' for f in files).encode())
with tarfile.open(out/'terminal.tgz','w:gz',format=tarfile.USTAR_FORMAT) as tar:
 for f in files+[s]:tar.add(f,arcname=f.relative_to(p).as_posix())
