#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/lab11
out=$PWD/out/lab11
base=$(cat out/lab10/last)
orig=$(cat out/p20-r4/last)
echo "70d6b639717478e84bfc809924a76d71ee2626f70ef04adb1c16f5bfd665596c  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$out/build.XXXXXX")
echo "$w"
dst="$w/images";mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
install -m644 "$out/q10_power.ko" "$r/lib/q10/q10_power.ko"
install -m644 "$out/mtu3-host.ko" "$r/lib/q10/host/mtu3.ko"
install -m755 "$src/q10-otg" "$r/usr/sbin/q10-otg"
# Resolve against the signed 25.12.6 repository indexes and cached packages.
qemu-aarch64 -L "$r" "$r/usr/bin/apk" --root "$r" --arch aarch64_generic --no-scripts --no-network --cache-dir "$out/cache" --repositories-file "$out/repositories" add usbutils
ln -s /usr/libexec/lsusb-usbutils "$r/usr/bin/lsusb"
qemu-aarch64 -L "$r" "$r/usr/libexec/lsusb-usbutils" --version |grep 019
python3 "$src/patch.py" "$r"
python3 port/lab10/cache.py "$r"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
for f in "$r"/usr/sbin/{q10-bench,q10-otg,q10-ports} "$r"/usr/libexec/rpcd/q10 "$r"/etc/init.d/q10-services;do sh -n "$f";done
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"|cut -d' ' -f2|cut -d/ -f9-
! grep -E "(/etc/(shadow|passwd|config/)|/usr/sbin/q10-charge)" "$w/changes"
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
ln Q10-P20-LuCI.ubi "$out/Lab11-LuCI.ubi"
