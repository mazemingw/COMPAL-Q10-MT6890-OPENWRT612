import tarfile,pathlib as p,difflib,os
P=p.Path
k=P('build/p12-linux-6.12.118')
files={f.relative_to(k).as_posix() for f in k.rglob('*') if f.is_file() and not f.is_symlink() and (f.suffix in ['.c','.h','.S','.dts','.dtsi'] or f.name in ['Makefile','Kconfig','Kbuild']) and not any(x in f.parts for x in ('generated','scripts_basic','tools','Documentation')) and not f.name.endswith('.mod.c')}
with open('out/p12/linux.patch','wb') as o:
 def diff(n,a,b):
  if a==b:return
  print(n,flush=True)
  o.writelines(difflib.diff_bytes(difflib.unified_diff,(a.rstrip(b'\n')+b'\n').splitlines(True) if a else [],(b.rstrip(b'\n')+b'\n').splitlines(True),('a/'+n).encode() if a else b'/dev/null',('b/'+n).encode()))
 with tarfile.open('downloads/linux-6.12.118.tar.xz','r|xz') as t:
  for m in t:
   n=m.name.partition('/')[2]
   if n in files:
    files.remove(n)
    if m.isfile():diff(n,t.extractfile(m).read(),(k/n).read_bytes())
 for n in sorted(files):
  if n.startswith(('drivers/','include/','arch/arm64/')) and not n.split('/')[-1].startswith('.'):diff(n,b'',(k/n).read_bytes())

