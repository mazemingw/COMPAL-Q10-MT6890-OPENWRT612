"""Materialize STORE1 userspace into a standalone writable UBIFS root tree.

Run on Linux build host only. Produces a staging tree, not a flashable package.
"""
from pathlib import Path
import os,shutil,shlex,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'out/repartition-root';dest=out/'root';out.mkdir(parents=True,exist_ok=True)
assert not dest.exists(),'Refusing to overwrite an existing root staging tree'
dest.mkdir()
entries=0
for line in (ROOT/'out/openwrt-store1/initramfs.list').read_text().splitlines():
 fields=shlex.split(line);kind,path=fields[:2]
 assert path.startswith('/') and '..' not in Path(path).parts
 target=dest/path.lstrip('/')
 if path in ['/init','/lib/preinit/81_q10_persist']:continue
 if kind=='nod':continue
 if kind=='dir':target.mkdir(parents=True,exist_ok=True);target.chmod(int(fields[2],8))
 elif kind=='file':
  target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(fields[2],target);target.chmod(int(fields[3],8))
 elif kind=='slink':
  target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(fields[2])
 else:raise ValueError(kind)
 entries+=1
# The vendor programs still use their isolated tmpfs and bind allowlist.
setup=dest/'usr/sbin/q10-modem-ram-setup';s=setup.read_text()
old="grep -q ' / tmpfs ' /proc/mounts || { [ -r /tmp/q10/persistent ] && grep -q ' / overlay ' /proc/mounts; }"
assert old in s
s=s.replace(old,"grep -q ' / ubifs ' /proc/mounts || { echo Root_not_UBIFS; exit 1; }")
setup.write_text(s);setup.chmod(0o755)
os.chmod(dest/'etc/shadow',0o600)
(out/'manifest.json').write_text(json.dumps(dict(stage='rootfs_staging_only',entries=entries,filesystem='UBIFS direct writable root',contains_private_device_data=True,credentials='user requested root password and WiFi password',flashable=False,boot_tested=False),indent=2)+'\n')
print('Prepared',entries,'root filesystem entries for direct UBIFS root')
