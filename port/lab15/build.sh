#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/lab15
out=$PWD/out/lab15
base=$(cat out/lab11/last)
orig=$(cat out/p20-r4/last)
echo "de5978f79f8f99599659d9e762db6cfadb80390cb24518c5dbeb8547e1e15304  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$out/build.XXXXXX")
echo "$w"
dst="$w/images";mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
install -m644 "$out/q10_power.ko" "$r/lib/q10/q10_power.ko"
install -m644 "$out/mtu3-host.ko" "$r/lib/q10/host/mtu3.ko"
qemu-aarch64 -L "$r" "$r/usr/libexec/lsusb-usbutils" --version |grep 019
python3 "$src/patch.py" "$r"
python3 port/lab10/cache.py "$r"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
for f in "$r"/usr/sbin/{q10-bench,q10-otg,q10-ports} "$r"/usr/libexec/rpcd/q10 "$r"/etc/init.d/q10-services;do sh -n "$f";done
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"|cut -d' ' -f2|cut -d/ -f9-
if grep -E "(/etc/(shadow|passwd|config/))" "$w/changes";then exit 1;fi
test "$(wc -l <"$w/changes")" = 16
echo "$w" > "$out/staged"
cp "$r"/www/luci-static/resources/{q10layout.js,view/q10/overview.js,view/q10/about.js,view/q10/dial.js,view/status/include/10_system.js,view/status/include/29_ports.js,view/status/include/16_q10_battery.js} "$out"
. "$orig/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
mkdir -p "$w/p19";cp out/p19/q10-image "$w/p19/"
cd "$dst"
. "$orig/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > "$out/last"
ln Q10-P20-LuCI.ubi "$w/latest.ubi"
mv -f "$w/latest.ubi" "$out/Lab15-LuCI.ubi"
