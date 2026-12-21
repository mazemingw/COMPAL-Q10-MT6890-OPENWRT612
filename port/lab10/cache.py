# Run after all LuCI view edits. Change the loader URL for every firmware
# release or JS change. LuCI propagates ?v=... to every L.require() request.
from pathlib import Path
import hashlib,sys,re
root=Path(sys.argv[1])
static=root/'www/luci-static/resources'
digest=hashlib.sha256()
for p in sorted(static.rglob('*.js')):
 if p.is_file() and not p.is_symlink():
  digest.update(p.relative_to(static).as_posix().encode()+b'\x00'+p.read_bytes()+b'\x00')
release=re.search(r'system_lab (Lab[0-9]+)',(root/'usr/libexec/rpcd/q10').read_text())[1]
token='-q10-'+release.lower()+'-'+digest.hexdigest()[:12]
tpl=root/'usr/share/ucode/luci/template'
for f in ['header.ut','themes/argon/head.ut']:
 p=tpl/f
 s=p.read_text()
 lines=s.splitlines(keepends=True)
 n=0
 for i,line in enumerate(lines):
  if '/luci.js?v=' not in line:continue
  n+=1
  line=re.sub(r'-q10-lab[0-9]+-[a-f0-9]{12}(?=")', '',line)
  assert '"></script>' in line
  lines[i]=line.replace('"></script>',token+'"></script>')
 assert n==1
 p.write_text(''.join(lines))
 print(f,token)
