#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/lab22
out=$PWD/out/lab22
base=$(cat out/lab21/last)
orig=$(cat out/p20-r4/last)
echo "35304fb73186df49a941cda287f4ee50f5eacf8793f127513d5170635390546f  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$out/build.XXXXXX")
echo "$w"
dst="$w/images";mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
qemu-aarch64 -L "$r" "$r/usr/libexec/lsusb-usbutils" --version |grep 019
python3 "$src/patch.py" "$r"
python3 port/lab10/cache.py "$r"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
for f in "$r"/usr/sbin/{q10-dvfs,q10-bench,q10-otg,q10-ports} "$r"/usr/libexec/rpcd/q10 "$r"/etc/init.d/q10-services;do sh -n "$f";done
sh -n "$r/usr/libexec/q10-ppe-control"
cp "$r"/lib/q10/{q10_dvfs.ko,q10_rate.ko,q10_power.ko} "$out"
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"|cut -d' ' -f2|cut -d/ -f9-
if grep -E "(/etc/(shadow|passwd|config/))" "$w/changes" |grep -v "/etc/config/q10usb ";then exit 1;fi
for f in "$r"/usr/sbin/{q10-usb-config,q10-usb-up,q10-charge,q10-role};do sh -n "$f";done
test "$(wc -l <"$w/changes")" -lt 30
if [ "${1-}" = stage ];then exit;fi
echo "$w" > "$out/staged"
cp "$r"/www/luci-static/resources/{q10layout.js,q10-phone-header.js,view/q10/flow.js,view/q10/ppe.js,view/q10/power.js,view/q10/overview.js,view/q10/about.js,view/q10/dial.js,view/status/include/10_system.js,view/status/include/29_ports.js,view/status/include/16_q10_battery.js} "$out"
. "$orig/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
mkdir -p "$w/p19";cp out/p19/q10-image "$w/p19/"
cd "$dst"
. "$orig/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
for check in "$w"/check/*/rootfs;do
 for file in lib/q10/{mtu3,q10_sgm7220}.ko usr/sbin/q10-bench www/luci-static/resources/{view/q10/{overview,power,dial}.js,q10-phone-header.js,view/status/include/16_q10_battery.js} usr/lib/q10/{q10-phone,q10-radio}.lua usr/sbin/q10-charge lib/q10/q10_power.ko lib/q10/q10_rate.ko lib/q10/q10_dvfs.ko usr/sbin/q10-dvfs etc/init.d/q10-services etc/init.d/q10-hardware www/luci-static/resources/view/status/include/10_system.js www/luci-static/resources/view/status/include/29_ports.js usr/sbin/q10-ports usr/sbin/q10-role usr/sbin/q10-usb-config usr/sbin/q10-usb-up etc/config/q10usb usr/libexec/q10-ppe-control usr/lib/q10/q10-ppe.lua www/luci-static/resources/view/q10/ppe.js usr/share/luci/menu.d/luci-app-q10-ppe.json;do
  cmp "$check/$file" "$r/$file"
 done
 test ! -e "$check/www/luci-static/resources/air6"
 test ! -e "$check/www/luci-static/resources/view/q10/air6.js"
 test ! -e "$check/usr/share/luci/menu.d/luci-app-q10-air6.json"
 grep -q '基带与USB' "$check/usr/share/luci/menu.d/luci-app-q10.json"
done
test ! -e "$r/lib/q10/q10_mcprobe.ko"
test -z "$(find "$r/lib" -name 'lab22*.ko' -o -name 'lab17*.ko')"
grep -q '/usr/sbin/q10-dvfs auto' "$r/etc/init.d/q10-services"
if grep -R -E 'mcprobe|mcu17|q10_dvfs' "$r/etc/init.d";then exit 1;fi
echo LAB22_READBACK_OK
echo "$w" > "$out/last"
ln Q10-P20-LuCI.ubi "$w/latest.ubi"
mv -f "$w/latest.ubi" "$out/Lab22-LuCI.ubi"
