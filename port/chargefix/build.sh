#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
dst=$PWD/out/p20-charge
base=$(cat out/p20-term/last)
mkdir -p "$dst"
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w" > "$dst/last"
r="$w/root"
cp -a "$base/root" "$r"
cmp "$r/usr/sbin/q10-charge" "$(cat out/p19/last)/root/usr/sbin/q10-charge"
for f in charge.c policy.c q10_power.c power.lua;do cmp "port/product19/$f" "port/product20/$f";done
sh -n port/chargefix/q10-charge
install -m755 port/chargefix/q10-charge "$r/usr/sbin/q10-charge"
sed -i "s/P20 TerminalFix/P20 R3/;s/修复命令行终端/沿用 P19 充电控制，修复 USB 拔线后状态残留和充电端口复检时序。修复命令行终端/" "$r/www/luci-static/resources/view/q10/about.js"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
cp "$base/ubi.sh" "$w/ubi.sh"
. "$w/ubi.sh"
sed -n '/^printf .COMPAL-Q10\/v1/,$p' port/product20/build.sh >"$w/sign.sh"
cd "$dst"
. "$w/sign.sh"
sha256sum Q10-P20-LuCI.ubi |cut -d' ' -f1 >verified.sha256
sha256sum Q10-P20-LuCI.ubi q10-image
