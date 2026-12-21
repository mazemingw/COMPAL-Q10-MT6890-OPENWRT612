#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/lab10
out=$PWD/out/lab10
base=$(cat out/lab9/last)
orig=$(cat out/p20-r4/last)
echo "20dfa9aa3e2d097a4d6c3a9c6a80602ceb4a5647be9d9285baa2c985a1de137a  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$out/build.XXXXXX")
echo "$w"
dst="$w/images";mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
install -m755 "$out/coremark" "$r/usr/bin/coremark"
install -m755 "$src/q10-bench" "$r/usr/sbin/q10-bench"
python3 "$src/patch.py" "$r"
python3 "$src/cache.py" "$r"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
for f in "$r"/usr/sbin/q10-bench "$r"/usr/libexec/rpcd/q10 "$r"/etc/init.d/q10-services;do sh -n "$f";done
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"|cut -d' ' -f2|cut -d/ -f9-
test "$(wc -l <"$w/changes")" = 9
echo "$w" > "$out/staged"
cp "$r"/www/luci-static/resources/{q10layout.js,view/q10/overview.js,view/q10/about.js,view/status/include/10_system.js,view/status/include/29_ports.js,view/status/include/16_q10_battery.js} "$out"
. "$orig/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
mkdir -p "$w/p19";cp out/p19/q10-image "$w/p19/"
cd "$dst"
. "$orig/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > "$out/last"
cp Q10-P20-LuCI.ubi "$out/Lab10-LuCI.ubi"
