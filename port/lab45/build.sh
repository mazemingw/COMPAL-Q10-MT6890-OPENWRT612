#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
src=$PWD/port/lab45
edition=Lab45
out=$PWD/out/lab45
base=$(cat out/lab28/last)
orig=$(cat out/p20-r4/last)
echo "8a6b98a6e9a5f830d0837b402a6977042e21f9d8798f02ae94453a0069abe243  $base/images/Q10-P20-LuCI.ubi" |sha256sum -c -
w=$(mktemp -d "$(realpath "$out")/build.XXXXXX")
echo "$w"
mkdir -p "$w/check"
dst="$w/images";mkdir "$dst"
r="$w/root";cp -a "$base/root" "$r"
qemu-aarch64 -L "$r" "$r/usr/libexec/lsusb-usbutils" --version |grep 019
bash "$src/build-history.sh"
aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Werror -static -s "$src/voice.c" -o "$out/q10-voice"
qemu-aarch64 "$out/q10-voice" --selftest
python3 "$src/patch.py" "$r"
python3 "$src/nightfall.py" "$r"
test -x "$r/usr/sbin/q10-voice"
qemu-aarch64 "$r/usr/sbin/q10-voice" --selftest
python3 port/lab10/cache.py "$r"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
for f in "$r"/usr/sbin/{q10-dvfs,q10-bench,q10-otg,q10-ports} "$r"/usr/libexec/rpcd/q10 "$r"/etc/init.d/q10-services;do sh -n "$f";done
for checkfile in q10-sqm q10-ui-watch q10-ppe-delta q10-md-recover q10-forward-check;do sh -n "$r/usr/libexec/$checkfile";done
 sh -n "$r/usr/libexec/q10-ppe-control"
 cp "$r/www/luci-static/resources/view/q10/ppe.js" "$out/"
sh -n "$r/usr/libexec/q10-flow"
for f in usr/libexec/q10-summary usr/libexec/q10-fsd-watch usr/libexec/q10-taier usr/sbin/q10-charge-p16 usr/sbin/q10-modem-ram-start;do sh -n "$r/$f";test -x "$r/$f";done
qemu-aarch64 "$r/usr/bin/taierspeedtest" -version
cp "$r/www/luci-static/resources/view/q10/taier.js" "$out/" 
cp "$r"/lib/q10/{q10_dvfs.ko,q10_rate.ko} "$out"
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"|cut -d' ' -f2|cut -d/ -f9-
if grep -E "(/etc/(shadow|passwd|config/))" "$w/changes" |grep -vE "/etc/config/(q10usb|wireless|nlbwmon|luci) ";then exit 1;fi
for f in "$r"/usr/sbin/{q10-usb-config,q10-usb-up,q10-charge,q10-role,q10-modem-pmic-probe,q10-wait-power,q10-autostart};do sh -n "$f";done
test "$(wc -l <"$w/changes")" -le 82
if [ "${1-}" = stage ];then exit;fi
echo "$w" > "$out/staged"
cp "$r"/www/luci-static/resources/{view/status/index.js,q10summary.js,q10layout.js,q10-phone-header.js,view/q10/flow.js,view/q10/sms.js,view/q10/power.js,view/q10/overview.js,view/q10/about.js,view/q10/dial.js,view/status/include/10_system.js,view/status/include/15_q10_radio.js,view/status/include/29_ports.js,view/status/include/16_q10_battery.js} "$out"
# The extractor records the inode modes without applying them on the host.
sed "s|for f in \['usr/sbin/q10-charge'|for f in ['usr/libexec/q10-sqm','usr/libexec/q10-tc','sbin/rpcd','usr/libexec/q10-ui-watch','usr/libexec/q10-ppe-delta','usr/libexec/q10-ppe-control','usr/libexec/q10-md-recover','usr/libexec/q10-forward-check','usr/libexec/q10-fsd-watch','usr/sbin/q10-wait-power','usr/sbin/q10-autostart','usr/sbin/q10-charge'|" "$orig/ubi.sh" > "$w/ubi23.sh"
grep -q q10-wait-power "$w/ubi23.sh"
sed -i '/^ubinize /a rm -- "$w/p20.ubifs"' "$w/ubi23.sh"
sed -i 's|^cp "$w/p20.ubi"|ln "$w/p20.ubi"|' "$w/ubi23.sh"
sed -i "s|w/'check'|(w/'check').resolve()|g" "$w/ubi23.sh"
. "$w/ubi23.sh" 
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
mkdir -p "$w/p19";cp out/p19/q10-image "$w/p19/"
cd "$dst"
sed '/^tar cf artifacts.tar /d' "$orig/sign.sh" > "$w/sign28.sh"
. "$w/sign28.sh" 
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
for check in "$w"/check/*/rootfs;do
 for file in etc/config/luci usr/lib/lua/luci/i18n/nightfall.zh-cn.lmo usr/share/ucode/luci/template/themes/nightfall/{header,footer,sysauth}.ut www/luci-static/nightfall/{cascade.css,nightfall.js} www/luci-static/resources/{menu-nightfall.js,view/nightfall/login.js};do cmp "$check/$file" "$r/$file";done
 for dir in www/luci-static usr/share/ucode/luci/template/themes;do
  for variant in dark light;do test "$(readlink "$check/$dir/nightfall-$variant")" = nightfall;done
 done
 test "$(readlink "$check/etc/rc.d/K12q10-services")" = ../init.d/q10-services
 grep -A8 "^config wifi-device 'radio0'" "$check/etc/config/wireless" |grep -q "option disabled '0'"
 grep -A8 "^config wifi-device 'radio1'" "$check/etc/config/wireless" |grep -q "option disabled '1'"
 for file in sbin/rpcd usr/libexec/q10-tc usr/libexec/q10-sqm usr/sbin/q10-sim-watch usr/libexec/q10-ui-watch usr/libexec/q10-ppe-delta usr/libexec/q10-md-recover usr/libexec/q10-forward-check etc/uci-defaults/luci-openclash etc/uci-defaults/luci-app-passwall usr/lib/lua/luci/controller/passwall.lua www/luci-static/resources/view/status/include/15_q10_radio.js; do cmp "$check/$file" "$r/$file";done
  for file in usr/libexec/q10-ppe-control usr/lib/q10/q10-ppe.lua usr/share/luci/menu.d/luci-app-q10-ppe.json www/luci-static/resources/view/q10/ppe.js;do cmp "$check/$file" "$r/$file";done
 test -x "$r/usr/sbin/q10-history"
 echo LAB45_5G_ON_2G_OFF
 for file in usr/sbin/q10-voice usr/lib/q10/q10-voice.lua etc/config/wireless etc/config/nlbwmon etc/sysctl.d/92-q10-traffic.conf www/luci-static/resources/view/status/index.js www/luci-static/resources/q10summary.js usr/libexec/q10-summary usr/libexec/q10-fsd-watch usr/libexec/q10-taier usr/libexec/q10-taier-meter usr/share/luci/menu.d/luci-app-q10-imei.json usr/share/luci/menu.d/luci-app-q10.json usr/bin/taierspeedtest usr/sbin/q10-charge-p16 usr/sbin/q10-modem-ram-start usr/share/luci/menu.d/luci-app-q10-taier.json usr/share/rpcd/acl.d/luci-app-q10.json www/luci-static/resources/view/q10/taier.js usr/libexec/q10-flow www/luci-static/resources/view/q10/flow.js usr/libexec/rpcd/q10 usr/sbin/q10-modem-pmic-probe usr/sbin/q10-wait-power usr/sbin/q10-autostart usr/sbin/q10-bench www/luci-static/resources/{view/q10/{overview,power,dial}.js,q10-phone-header.js,view/status/include/16_q10_battery.js} usr/lib/q10/{q10-phone,q10-radio,q10-power}.lua usr/sbin/q10-charge lib/q10/q10_rate.ko lib/q10/q10_dvfs.ko usr/sbin/q10-dvfs etc/init.d/q10-services etc/init.d/q10-hardware www/luci-static/resources/view/status/include/10_system.js www/luci-static/resources/view/status/include/29_ports.js usr/sbin/q10-ports usr/sbin/q10-role usr/sbin/q10-usb-config usr/sbin/q10-usb-up etc/config/q10usb usr/lib/q10/q10-sms.lua usr/lib/q10/q10-history.lua usr/sbin/q10-history www/luci-static/resources/view/q10/sms.js www/luci-static/resources/view/firewall/zones.js etc/config/firewall;do
  cmp "$check/$file" "$r/$file"
 done
 for n in q10_power q10_sgm7220 q10_impe_clock q10_i2c_sdk mtu3 q10_tphy_sdk q10_usb_guard q10_usb_switch q10_vusb spmi-mtk-pmif xhci-mtk-hcd;do
  test ! -e "$check/lib/q10/$n.ko"
  test ! -L "$check/lib/modules/6.12.118-q10-openwrt-nvmex-P20/$n.ko"
 done
 test -x "$r/usr/sbin/q10-wait-power"
 test ! -e "$check/www/luci-static/resources/air6"
 test ! -e "$check/www/luci-static/resources/view/q10/air6.js"
 test ! -e "$check/usr/share/luci/menu.d/luci-app-q10-air6.json"
 grep -q '5G模组' "$check/usr/share/luci/menu.d/luci-app-q10.json"
 grep -q '基带与USB' "$check/usr/share/luci/menu.d/luci-app-q10.json"
done
test ! -e "$r/lib/q10/q10_mcprobe.ko"
test -z "$(find "$r/lib" -name 'lab45*.ko' -o -name 'lab17*.ko')"
grep -q '/usr/sbin/q10-dvfs auto' "$r/etc/init.d/q10-services"
if grep -R -E 'mcprobe|mcu17|q10_dvfs' "$r/etc/init.d";then exit 1;fi
echo LAB45_READBACK_OK
echo "$w" > "$out/last"
ln Q10-P20-LuCI.ubi "$w/latest.ubi"
mv -f "$w/latest.ubi" "$out/$edition-LuCI.ubi"
