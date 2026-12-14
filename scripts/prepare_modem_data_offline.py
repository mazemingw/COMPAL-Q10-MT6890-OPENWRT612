"""Extract only local authenticated backups into a private offline directory.

UBI Reader reads the committed UBIFS tree; it does not replay the journal.
Nothing here contacts the router, mounts a filesystem, or starts modem daemons.
"""
from pathlib import Path
import gzip,hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[1]
os.umask(0o077)
out=ROOT/'out/modem-data';backups=out/'backups'
manifest=json.loads((backups/'manifest.json').read_text())
records={}
for p in manifest['partitions']:
    if p['name'] not in ['protect','nvdata']:continue
    data=gzip.decompress((backups/p['file']).read_bytes())
    assert len(data)==p['bytes'] and hashlib.sha256(data).hexdigest()==p['sha256']
    image=out/(p['name']+'.ubi');image.write_bytes(data)
    dest=out/('committed-'+p['name']);log=out/(p['name']+'-extract.log')
    assert not dest.exists(),'Refuse to overwrite an extraction; review existing results'
    with log.open('wb') as stream:
        subprocess.run([str(ROOT/'tools/ubi-analysis/bin/ubireader_extract_files'),'-p','262144','-o',str(dest),str(image)],stdout=stream,stderr=subprocess.STDOUT,check=True)
    files={};links={};protected={'CALIBRAT':0,'NVD_IMEI':0}
    for f in dest.rglob('*'):
        rel=f.relative_to(dest).as_posix()
        if f.is_symlink():links[rel]=os.readlink(f)
        elif f.is_file():
            b=f.read_bytes();files[rel]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
            for token in protected:
                if token in f.parts:protected[token]+=1
    records[p['name']]=dict(source_sha256=p['sha256'],files=files,symlinks=links,protected_file_counts=protected)
summary={'source_ecc_data_backups_verified':True,'journal_replayed':False,'router_contacted':False,'modem_daemons_started':False,'partitions':records}
(out/'extraction-manifest-private.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:dict(file_count=len(v['files']),protected_file_counts=v['protected_file_counts']) for k,v in records.items()},indent=2))
