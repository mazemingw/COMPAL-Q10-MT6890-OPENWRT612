"""Build a private boot payload; LK already loads the original modem firmware.

Remove only the unused 80 MiB md1img RAM copy. Preserve all protected bytes.
"""
from pathlib import Path
import tarfile,json,hashlib,io,gzip
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'out/openwrt-store1';out.mkdir(parents=True,exist_ok=True)
source=ROOT/'out/modem-data/q10-modem-ram-private.tar.gz'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='c67e71fe243b4c83a56be199a971e9b7cc16048361b2fc3b8ac003d84a953f5a'
entries={}
with tarfile.open(source) as tar:
 for member in tar:
  if member.name in ['q10-cell/root/dev/block/md1img','q10-cell/root/dev/block/by-name/md1img']:continue
  entries[member.name]=(member,tar.extractfile(member).read() if member.isfile() else None)
for archive in [ROOT/'out/modem-data/q10-vendor-md.tar.gz',ROOT/'out/modem-data/q10-modem-extra-new-only.tar.gz']:
 with tarfile.open(archive) as tar:
  for member in tar:
   data=tar.extractfile(member).read() if member.isfile() else None
   member.name='q10-cell/root/'+member.name.removeprefix('./')
   entries[member.name]=(member,data)
def put(name,data,mode=0o600):
 item=tarfile.TarInfo(name);item.size=len(data);item.mode=mode;entries[name]=(item,data)
put('q10-cell/root/etc/default_apn.json',(ROOT/'out/modem-data/default_apn.json').read_bytes())
put('q10-cell/root/etc/config/network',b"config interface 'wan'\n option proto 'mipc'\n option apn 'cbnet'\n option auto_conf '0'\n")
manifest=json.loads(entries['q10-cell/manifest-private.json'][1])
manifest['files'].pop('dev/block/md1img');manifest['symlinks'].pop('dev/block/by-name/md1img',None)
files={}
for name,(member,data) in entries.items():
 if name.startswith('q10-cell/root/') and member.isfile():
  files[name.removeprefix('q10-cell/root/')]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
manifest['files']=files;manifest['modem_firmware_source']='Original LK-loaded md1img_a; no md1img RAM file'
put('q10-cell/manifest-private.json',(json.dumps(manifest,indent=2)+'\n').encode())
put('q10-cell/SHA256SUMS',''.join(x['sha256']+'  root/'+n+'\n' for n,x in sorted(files.items())).encode())
protected=entries['q10-cell/PROTECTED.SHA256SUMS'][1]
assert len(protected.splitlines())==136
for line in protected.decode().splitlines():
 digest,name=line.split();assert hashlib.sha256(entries['q10-cell/'+name][1]).hexdigest()==digest
target=out/'q10-cell-private.tar.gz'
with target.open('wb') as raw:
 with gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=9,mtime=0) as gz:
  with tarfile.open(fileobj=gz,mode='w|') as tar:
   for name,(member,data) in sorted(entries.items()):
    member.uid=member.gid=0;member.uname=member.gname='';member.mtime=0
    tar.addfile(member,io.BytesIO(data) if data is not None else None)
summary=dict(contains_private_device_data=True,archive_bytes=target.stat().st_size,archive_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),file_count=len(files),unpacked_file_bytes=sum(x['bytes'] for x in files.values()),protected_files=136,protected_bytes_unchanged=True,md1img_ram_file_omitted=True)
(out/'private-payload-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
