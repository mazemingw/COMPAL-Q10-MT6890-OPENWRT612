#!/bin/sh
set -eu
cd /home/ma/q10-kernel612
dst=$PWD/out/p12
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w"
cp -a out/q10-vbus-compare/p11.jJ5XrK/root "$w/root"
r=$w/root
tar -xf "$dst/overlay.tar" -C "$r"
(cd "$r";sha256sum -c "$dst/overlay.sha256")
python3 scripts/p12_root.py "$r"
(cd "$r/lib/q10"; sha256sum -c SHA256SUMS >/dev/null;test "$(wc -l < SHA256SUMS)" = 25)
cmp "$r/lib/modules/6.12.118-q10-openwrt-product2/mtu3.ko" out/q10-vbus-compare/mtu3.ko
qemu-aarch64 "$r/usr/sbin/q10-voice" --selftest
mkfs.ubifs -U -F -r "$r" -m 4096 -e 253952 -c 1950 -o "$w/p12.ubifs"
sed "s|^image=.*|image=$w/p12.ubifs|" out/p9-root/ubinize-p9.cfg >"$w/p12.cfg"
ubinize -p 262144 -m 4096 -s 4096 -O 4096 -o "$w/p12.ubi" "$w/p12.cfg"
tools/ubi-analysis/bin/python3 - "$w" <<'PY'
from ubireader.ubifs import output
from ubireader.scripts.ubireader_extract_files import main
from pathlib import Path
import sys,os,stat,hashlib
w=Path(sys.argv[1]);s=w/'root'
modes={}
def record(path,inode):
 p=Path(path).relative_to(w/'check')
 modes['/'.join(p.parts[2:])]=inode['ino'].mode
output._set_file_perms=record
sys.argv=['ubireader_extract_files','-k','-o',str(w/'check'),str(w/'p12.ubi')]
try:main()
except SystemExit as e:assert not e.code
r=next((w/'check').glob('*/rootfs'))
for f in ['usr/sbin/q10-voice','sbin/procd','bin/busybox','etc/init.d/q10-hardware','usr/sbin/q10-usb-up','usr/sbin/q10-usb-config','etc/shadow']:
 print(f,oct(modes[f]))
 assert modes[f] == (s/f).stat().st_mode
 assert (modes[f]&0o100 if f!='etc/shadow' else not modes[f]&0o077)
for p in s.rglob('*'):
 q=r/p.relative_to(s)
 if p.is_symlink():assert os.readlink(p)==os.readlink(q),p
 elif p.is_file():assert p.read_bytes()==q.read_bytes(),p
 else:assert q.is_dir(),q
print('P12 READBACK OK',len(modes))
PY
cp "$w/p12.ubi" "$dst/rootfs-p12.ubi"
sha256sum "$dst/rootfs-p12.ubi"
