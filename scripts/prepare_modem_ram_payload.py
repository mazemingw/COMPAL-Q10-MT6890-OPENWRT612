"""Private RAM-root payload from original Q10 files and authenticated backups.

Does not mount, contact Q10, start vendor programs or change any source backup.
"""
from pathlib import Path,PurePosixPath
import json,hashlib,gzip,shutil,os,tarfile,posixpath
ROOT=Path(__file__).resolve().parents[1];os.umask(0o077)
out=ROOT/'out/modem-data';stage=out/'ram-payload';root=stage/'root'
assert not stage.exists(),'Refuse to overwrite a payload'
root.mkdir(parents=True)
vendor=ROOT/'reference/q10-modem-userspace'
libs=json.loads((vendor/'manifest.json').read_text())
def target(name):
    p=root/name.lstrip('/');assert p.resolve().is_relative_to(root.resolve());p.parent.mkdir(parents=True,exist_ok=True);return p
def relative_link(name,value):
    # Convert absolute in-device links to relative links bounded by RAM root.
    resolved=posixpath.normpath(posixpath.join(posixpath.dirname('/'+name.lstrip('/')),value))
    assert resolved.startswith('/') and resolved!='/'
    dest=target(name);link=posixpath.relpath(resolved,posixpath.dirname('/'+name.lstrip('/')))
    assert not dest.exists() and not dest.is_symlink();dest.symlink_to(link)
for name,info in libs['files'].items():
    data=(vendor/name.lstrip('/')).read_bytes();assert hashlib.sha256(data).hexdigest()==info['sha256']
    p=target(name);p.write_bytes(data);p.chmod(0o755)
for name,value in libs['symlinks_as_metadata_only'].items():relative_link(name,value)
extracted=json.loads((out/'extraction-manifest-private.json').read_text())
protected=[]
for partition,info in extracted['partitions'].items():
    source=out/('committed-'+partition)
    for name,meta in info['files'].items():
        parts=PurePosixPath(name).parts;volume=parts[1]
        mount={'protect1':'protect_f','protect2':'protect_s','nvcfg':'nvcfg','nvdata':'nvdata'}[volume]
        rel='mnt/vendor/'+mount+'/'+PurePosixPath(*parts[2:]).as_posix()
        data=(source/name).read_bytes();assert hashlib.sha256(data).hexdigest()==meta['sha256']
        p=target(rel);p.write_bytes(data);p.chmod(0o600)
        if any(token in parts for token in ['CALIBRAT','NVD_IMEI']):protected.append(rel)
    for name,value in info['symlinks'].items():
        parts=PurePosixPath(name).parts;mount={'protect1':'protect_f','protect2':'protect_s','nvcfg':'nvcfg','nvdata':'nvdata'}[parts[1]]
        relative_link('mnt/vendor/'+mount+'/'+PurePosixPath(*parts[2:]).as_posix(),value)
assert len(protected)==136,len(protected)
backup=out/'backups';manifest=json.loads((backup/'manifest.json').read_text())
raw_names=['nvram','para','proinfo','md1img_a']
for item in manifest['partitions']:
    if item['name'] not in raw_names:continue
    data=gzip.decompress((backup/item['file']).read_bytes())
    assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256']
    name='md1img' if item['name']=='md1img_a' else item['name']
    p=target('dev/block/'+name);p.write_bytes(data);p.chmod(0o600)
    relative_link('dev/block/by-name/'+name,'../'+name)
for name in raw_names:
    assert target('dev/block/'+('md1img' if name=='md1img_a' else name)).is_file()
relative_link('mnt/sncfg/para','/dev/block/para')
for name in ['mnt/vendor/mdota','mnt/vendor/mdota2','mnt/vendor/mdlpm','data/ccci_cfg','tmp','run','var/run/ubus','proc','sys','root','dev/pts']:
    target(name+'/.keep').write_bytes(b'')
target('etc/passwd').write_text('root:x:0:0:root:/root:/bin/sh\n')
target('etc/group').write_text('root:x:0:\n')
target('etc/TZ').write_text('UTC0\n')
target('etc/config/system').write_text("config system\n option hostname 'Q10-CELL'\n option timezone 'UTC0'\n")
target('etc/config/netagent').write_text("config netagent 'property'\n")
busybox=ROOT/'out/openwrt-modem1/busybox'
target('bin/busybox').write_bytes(busybox.read_bytes());target('bin/busybox').chmod(0o755)
for name in ['sh','cat','cp','mv','mkdir','ln','rm','sleep','echo','chmod','touch']:
    relative_link('bin/'+name,'busybox')
files={};links={}
for p in root.rglob('*'):
    rel=p.relative_to(root).as_posix()
    if p.is_symlink():links[rel]=os.readlink(p)
    elif p.is_file():files[rel]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
record=dict(files=files,symlinks=links,protected=protected,source_journal_replayed=False,
    device_files_provided=False,modem_daemons_started=False,source_flash_writes=False)
(stage/'manifest-private.json').write_text(json.dumps(record,indent=2)+'\n')
(stage/'SHA256SUMS').write_text(''.join(v['sha256']+'  root/'+name+'\n' for name,v in sorted(files.items())))
(stage/'PROTECTED.SHA256SUMS').write_text(''.join(files[name]['sha256']+'  root/'+name+'\n' for name in sorted(protected)))
archive=out/'q10-modem-ram-private.tar.gz'
with tarfile.open(archive,'w:gz',compresslevel=1,dereference=False) as tar:
    tar.add(stage,arcname='q10-cell',recursive=True)
(out/'payload-summary.json').write_text(json.dumps(dict(archive_bytes=archive.stat().st_size,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),file_count=len(files),unpacked_file_bytes=sum(v['bytes'] for v in files.values()),protected_file_count=len(protected),contains_private_device_data=True,vendor_programs_executed=False),indent=2)+'\n')
print((out/'payload-summary.json').read_text())
