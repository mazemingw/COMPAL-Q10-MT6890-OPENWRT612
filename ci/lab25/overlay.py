"""Assemble the text files of the Lab25 OpenWrt overlay in a fresh directory."""
import json
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
src = here.parents[1] / 'port/lab25'
dest = Path(sys.argv[1])
shutil.copytree(here / 'overlay', dest)
for name, source in json.loads((here / 'overlay.json').read_text()).items():
    target = dest / name
    target.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(src / source, target)
for f in dest.rglob('*'):
    if f.is_file():
        data = f.read_bytes()
        if f.suffix == '.json':
            json.loads(data)
        f.chmod(0o755 if data.startswith(b'#!') else 0o644)
rc = dest / 'etc/rc.d'
rc.mkdir()
for link in ('K12q10-services', 'S15q10-hardware', 'S99q10-services'):
    (rc / link).symlink_to('../init.d/' + link[3:])
