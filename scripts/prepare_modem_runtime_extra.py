"""Extract only new Q10 helpers; never overwrite a running shared library."""
from pathlib import Path
import hashlib,io,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'OPENWRT/firmware-analysis/python-libs'))
from dissect.squashfs import SquashFS
source=ROOT/'rootfs/official.squashfs'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='0da95fab29e9faa97369a38eec9fcee8b8f434804b9faaffe3891d543793e957'
manifest=json.loads((ROOT/'rootfs/official.manifest.json').read_text(encoding='utf-8'))
names=['/usr/bin/cricli','/usr/bin/crid','/usr/bin/atcli','/usr/lib/libcri_client.so','/usr/lib/libfake_vendorlib.so']
out=ROOT/'out/modem-data';records={}
with source.open('rb') as stream:
 fs=SquashFS(stream)
 with tarfile.open(out/'q10-modem-extra-new-only.tar.gz','w:gz') as tar:
  for name in names:
   data=fs.get(name).open().read();digest=hashlib.sha256(data).hexdigest()
   assert digest==manifest[name]['sha256']
   item=tarfile.TarInfo(name.lstrip('/'));item.size=len(data)
   item.mode=0o755 if '/bin/' in name else 0o644
   tar.addfile(item,io.BytesIO(data));records[name]=dict(bytes=len(data),sha256=digest)
 data=fs.get('/etc/default_apn.json').open().read()
 assert hashlib.sha256(data).hexdigest()==manifest['/etc/default_apn.json']['sha256']
 (out/'default_apn.json').write_bytes(data)
(out/'modem-extra-new-only-manifest.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),files=records,archive_sha256=hashlib.sha256((out/'q10-modem-extra-new-only.tar.gz').read_bytes()).hexdigest(),scope='New helpers only; reused original libc/dependency closure is not overwritten'),indent=2)+'\n',encoding='utf-8')
print('Five original runtime helpers extracted and hash checked')
