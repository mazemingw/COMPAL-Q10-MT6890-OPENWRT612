#!/bin/sh
set -eu
cd /home/ma/q10-kernel612
dst=$PWD/out/q10-vbus-compare
p9=out/p9-root/1541505599/rootfs
w=$(mktemp -d "$dst/p11.XXXXXX")
echo "$w"
cp -a out/sdk3-root/root "$w/root"
r=$w/root
m=$r/lib/q10
links=$r/lib/modules/6.12.118-q10-openwrt-product2
install -m644 "$dst/mtu3.ko" "$m/"
for k in xhci-mtk-hcd.ko q10_usb_switch.ko; do
 install -m644 "$p9/lib/q10/$k" "$m/"
 ln -s "../../q10/$k" "$links/$k"
done
install -m755 "$p9/usr/sbin/q10-usb-up" "$r/usr/sbin/"
(cd "$m"; LC_ALL=C sha256sum *.ko >SHA256SUMS; sha256sum -c "$dst/live.SHA256SUMS" >/dev/null; test "$(wc -l < SHA256SUMS)" = 25)
cmp "$links/mtu3.ko" "$dst/mtu3.ko"
test ! -e "$r/etc/q10/usb2-recovery"
(cd "$r"; sha256sum -c <<'EOF'
efd3869b4ad5b601e29ee0da0d8f431f012b6d5e74977cc9da2e0bb61aa619c0  usr/sbin/q10-usb-up
4b7b08faacc804c75a7987f213418bcef2678e1e4e3245fb7b706f196534afd9  usr/sbin/q10-usb-config
43bb4d4e3143788e365af523d055f2890aebdc8483c12c8070cd23610001e844  etc/init.d/q10-hardware
EOF
)
tar -xf "$dst/overlay.tar" -C "$r"
(cd "$r"; sha256sum -c "$dst/overlay.sha256"; test -x usr/sbin/q10-voice)
(cd "$m"; LC_ALL=C sha256sum *.ko >SHA256SUMS; sha256sum -c "$dst/live11.SHA256SUMS" >/dev/null)
qemu-aarch64 "$r/usr/sbin/q10-voice" --selftest
python3 - "$r/etc/q10-build.json" <<'META'
import json,sys
f=sys.argv[1]
d=json.load(open(f))
d.update(stage='PRODUCT11',usb='Q10 SS VBUS fix, hotload verified',battery_i2c='RT9467 TS_BAT via calibrated ADC 11/6',voice='experimental CCCI payload + LuCI HTTPS RPC; live audio not certified',sms='PDU SMS + unread badge')
open(f,'w').write(json.dumps(d,indent=2))
META
mkfs.ubifs -U -F -r "$r" -m 4096 -e 253952 -c 1950 -o "$w/p11.ubifs"
sed "s|^image=.*|image=$w/p11.ubifs|" out/p9-root/ubinize-p9.cfg >"$w/p11.cfg"
ubinize -p 262144 -m 4096 -s 4096 -O 4096 -o "$w/p11.ubi" "$w/p11.cfg"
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
sys.argv=['ubireader_extract_files','-k','-o',str(w/'check'),str(w/'p11.ubi')]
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
print('P11 READBACK OK',len(modes))
PY
cp "$w/p11.ubi" "$dst/rootfs-p11.ubi"
sha256sum "$dst/rootfs-p11.ubi"
