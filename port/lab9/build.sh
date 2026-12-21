#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/lab9
out=$PWD/out/lab9
base=$(cat out/p20r5/last)
orig=$(cat out/p20-r4/last)
echo "5230114cfd528ff634b806bc4ebf1f26dae40604b8c6055bd5d5e80d015fe049  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$out/build.XXXXXX")
echo "$w"
dst="$w/images"; mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
echo "02edd9b1fcb93776ebabc9309fca2e752dc4730e273f0e66f8330d3305f91add  $r/usr/sbin/q10-charge" |sha256sum -c -
install -m644 "$out/mtu3.ko" "$r/lib/q10/mtu3.ko"
install -m755 "$src/q10-charge" "$r/usr/sbin/"
python3 "$src/patch.py" "$r"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
for f in "$r"/usr/sbin/q10-charge "$r"/usr/libexec/rpcd/q10;do sh -n "$f";done
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
test "$(wc -l <"$w/changes")" = 9
echo "$w" > "$out/staged"
cp "$r"/www/luci-static/resources/view/{q10/overview,q10/power,q10/about,status/include/16_q10_battery}.js "$out"
. "$orig/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
mkdir -p "$w/p19";cp out/p19/q10-image "$w/p19/"
cd "$dst"
. "$orig/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > "$out/last"
cp Q10-P20-LuCI.ubi "$out/Lab9-LuCI.ubi"
