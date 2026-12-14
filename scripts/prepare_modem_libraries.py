"""Resolve and archive the stock ELF closure offline, without executing it."""
from pathlib import Path
import hashlib,json,sys,posixpath
from audit_modem_userspace import elf
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'OPENWRT/firmware-analysis/python-libs'))
from dissect.squashfs import SquashFS
dest=ROOT/'reference/q10-modem-userspace';dest.mkdir(parents=True,exist_ok=True)
manifest=json.loads((ROOT/'rootfs/official.manifest.json').read_text())
source=ROOT/'rootfs/official.squashfs'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='0da95fab29e9faa97369a38eec9fcee8b8f434804b9faaffe3891d543793e957'
queue=['/usr/bin/'+n for n in ['nvram_daemon','ccci_fsd','ccci_mdinit','mtk_netagent','mipc_wan_cli']]
files={};aliases={};missing=set()
def resolve(path):
    seen=set()
    while 'symlink' in manifest.get(path,{}):
        assert path not in seen;seen.add(path)
        link=manifest[path]['symlink'];target=posixpath.normpath(posixpath.join(posixpath.dirname(path),link))
        aliases[path]=target;path=target
    return path
with source.open('rb') as stream:
    fs=SquashFS(stream)
    while queue:
        path=resolve(queue.pop(0))
        if path in files:continue
        node=fs.get(path);data=node.open().read()
        assert hashlib.sha256(data).hexdigest()==manifest[path]['sha256']
        info=elf(data);files[path]=dict(sha256=manifest[path]['sha256'],bytes=len(data),**info)
        target=dest/path.lstrip('/');assert target.resolve().is_relative_to(dest.resolve())
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        for name in info['needed']:
            matches=[p+'/'+name for p in ['/lib','/usr/lib'] if p+'/'+name in manifest]
            if not matches:missing.add(name)
            else:queue.append(matches[0])
        if info['interpreter']:queue.append(info['interpreter'])
result={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'files':files,'symlinks_as_metadata_only':aliases,'missing_dependencies':sorted(missing),'binaries_executed':False,'runtime_symbol_compatibility_tested':False}
(dest/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
assert not missing,sorted(missing)
print('Stock modem library closure archived:',len(files),'files; no missing DT_NEEDED libraries. Not executed.')
