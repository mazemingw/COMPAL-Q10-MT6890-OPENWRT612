#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/p20r5
out=$PWD/out/p20r5
t=$(cat "$out/compiled")
base=$(cat out/p20-r4/last)
echo "ea82f6476e0c876df8df57e27c7a0346a387e9619a125454b34935945f426a6b  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$out/build.XXXXXX")
echo "$w"
dst="$w/images"; mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
install -D -m644 "$t/mtu3-host.ko" "$r/lib/q10/host/mtu3.ko"
(cd "$r/lib/q10";sha256sum host/mtu3.ko >>SHA256SUMS;sha256sum -c SHA256SUMS >/dev/null)
install -m755 "$t/coremark" "$r/usr/bin/coremark"
install -D -m644 "$t/coremark-main/LICENSE.md" "$r/usr/share/licenses/coremark/LICENSE.md"
install -m755 "$src"/q10-{bench,data,host-lan,txpower} "$r/usr/sbin/"
python3 "$src/patch.py" "$r"
for f in "$r"/usr/sbin/q10-{bench,data,host-lan,txpower,usb-up,ports,control-redial,autostart} "$r"/lib/netifd/proto/q10cell.sh "$r"/etc/init.d/q10-services "$r"/usr/libexec/rpcd/q10;do sh -n "$f";done
echo "02edd9b1fcb93776ebabc9309fca2e752dc4730e273f0e66f8330d3305f91add  $r/usr/sbin/q10-charge" |sha256sum -c -
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
echo "$w" > "$out/staged"
[ "$1" = sign ] || exit 0
. "$base/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
mkdir -p "$w/p19";cp out/p19/q10-image "$w/p19/"
cd "$dst"
. "$base/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > "$out/last"
cp Q10-P20-LuCI.ubi "$out/R5-LuCI.ubi"
