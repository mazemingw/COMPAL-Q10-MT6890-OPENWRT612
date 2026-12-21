from pathlib import Path as P
import tarfile,hashlib,sys,io,shutil,os
w=P(sys.argv[1]); r=w/'root'; h=w/'Q10-fix'; files=h/'files'
here=P(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
old=r/'lib/q10/q10-cell-private.tar.gz'
assert sha(old.read_bytes())=='6bbf89a0a9b00d61309922ffb08bc11b18e21a58015c142a6ae7e38cca760aa5'
dst=r/'lib/q10/q10-cell-common.tar.gz'
sums=[]; private=set()
with tarfile.open(old) as src,tarfile.open(dst,'w:gz') as out:
 for m in src:
  name=m.name.removeprefix('q10-cell/')
  assert '..' not in P(name).parts and not name.startswith('/')
  if name in ('manifest-private.json','SHA256SUMS','PROTECTED.SHA256SUMS'):continue
  if name.startswith('root/mnt/vendor/') or (name.startswith('root/dev/block/') and not (m.isdir() or m.issym())):
   if m.isfile() and m.size>64:private.add(sha(src.extractfile(m).read()))
   continue
  assert m.isdir() or m.isfile() or m.issym(),name
  m.pax_headers={}
  if m.isfile():
   b=src.extractfile(m).read()
   sums.append(sha(b)+'  '+name+'\n')
   out.addfile(m,io.BytesIO(b))
  else:out.addfile(m)
 for d in ('mdota','mdota2','mdlpm'):
  m=tarfile.TarInfo('q10-cell/root/mnt/vendor/'+d);m.type=tarfile.DIRTYPE;m.mode=0o700;out.addfile(m)
 b=''.join(sums).encode();m=tarfile.TarInfo('q10-cell/SHA256SUMS');m.size=len(b);out.addfile(m,io.BytesIO(b))
assert len(private)>60
with tarfile.open(dst) as t:
 for m in t:
  if m.isfile():
   assert not any(x in m.name for x in ('dev/block/','mnt/vendor/','manifest-private','NVD_IMEI','CALIBRAT'))
   assert sha(t.extractfile(m).read()) not in private,m.name
print('Clean archive OK',len(sums))
old.unlink();dst.chmod(0o600)
(r/'etc/q10/payload.SHA256SUMS').write_text(sha(dst.read_bytes())+'  lib/q10/'+dst.name+'\n')
p=r/'usr/sbin/q10-autostart'
s=p.read_text().replace('private modem','per-device modem')
s=s[:s.index('sha256sum -c')]+'''stage=factory-read
failed() {
 code=$?
 if [ "$code" != 0 ]; then
  if grep -q 'md1:5' /sys/kernel/ccci/boot 2>/dev/null; then stage=md1-exception; fi
  echo "$stage-failed" >/tmp/q10/state
  echo "Q10_MODEM_FAILED $stage rc=$code"
 fi
}
trap failed EXIT
q10-provision
stage=ram-setup
'''+s[s.index('q10-modem-ram-setup'):]
s=s.replace('\nq10-modem-ram-start','\nstage=modem-start\nq10-modem-ram-start').replace('echo modem-ready','trap - EXIT\necho modem-ready')
p.write_text(s)
shutil.copyfile(here/'provision.sh',r/'usr/sbin/q10-provision')
(r/'usr/sbin/q10-provision').chmod(0o755)
for file in [dst,p,r/'usr/sbin/q10-factory-ro',r/'usr/sbin/q10-provision',r/'etc/q10/payload.SHA256SUMS']:
 dest=files/file.relative_to(r);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest)
shutil.copyfile(here/'install.sh',h/'install.sh')
(h/'CHECKSUMS').write_text(''.join(sha(f.read_bytes())+'  '+str(f.relative_to(h))+'\n' for f in sorted(files.rglob('*')) if f.is_file()))
for f in r.rglob('*'):
 if not f.is_symlink() and f.is_file() and f.stat().st_size>64:
  assert sha(f.read_bytes()) not in private,f
assert not list((r/'etc/dropbear').iterdir())
assert not list(r.rglob('*.db-wal'))
