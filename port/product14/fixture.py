import io,tarfile,gzip,hashlib
def tar(files,short=False):
 f=io.BytesIO()
 with tarfile.open(fileobj=f,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for k,b in files.items():
   m=tarfile.TarInfo(k)
   if b is None:m.type=tarfile.DIRTYPE;m.mode=0o755
   else:m.size=len(b)
   t.addfile(m,io.BytesIO(b or b''))
  n=f.tell()
 return gzip.compress(f.getvalue()[:n if short else None])
d=tar({'usr/':None,'usr/share/':None,'usr/share/q10-fixture':b'test\n'})
info=b'pkgname = q10-fixture\npkgver = 1.0-r1\npkgdesc = test\nurl = https://openwrt.org\nsize = 4096\narch = aarch64_generic\nlicense = MIT\ndatahash = '+hashlib.sha256(d).hexdigest().encode()+b'\n'
open('fixture.apk','wb').write(tar({'.PKGINFO':info},True)+d)
for arch in ('all','x86_64'):
 c=tar({'./control':('Package: q10-sample\nVersion: 2.0-1\nDepends: libc\nArchitecture: '+arch+'\nDescription: Fixture\n').encode()})
 open(arch+'.ipk','wb').write(tar({'./debian-binary':b'2.0\n','./control.tar.gz':c,'./data.tar.gz':d}))
