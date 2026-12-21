#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
base=$(cat out/p20/last)
dst=$PWD/out/p20-term
mkdir -p "$dst"
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w" >"$dst/last"
r=$w/root
cp -a "$base/root" "$r"
p=$w/patch
mkdir -p "$p"
tar xzf out/termfix/terminal.tgz -C "$p"
(cd "$p"; sha256sum -c SHA256SUMS;sh -n q10term)
v=$r/www/luci-static/resources
install -m700 "$p/q10-pty" "$r/usr/libexec/"
install -m700 "$p/q10term" "$r/usr/libexec/rpcd/"
install -m644 "$p/q10-pty-admin.json" "$r/usr/share/rpcd/acl.d/"
install -m644 "$p/terminal.js" "$v/view/q10/"
mkdir -p "$v/q10-term"
install -m644 "$p/q10-term/"* "$v/q10-term/"
sed -i "s/COMPAL CAT Q10 · P20'/COMPAL CAT Q10 · P20 TerminalFix'/;s/IMEI \\/ 工厂调试适配/修复命令行终端重复重连，HTTP 和 HTTPS 共用 LuCI 管理员登录。IMEI \\/ 工厂调试适配/" "$v/view/q10/about.js"
grep -q TerminalFix "$v/view/q10/about.js"
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
cp out/p20/q10-image "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
cp "$base/ubi.sh" "$w/ubi.sh"
sed -n '/^printf .COMPAL-Q10\/v1/,$p' port/product20/build.sh > "$w/sign.sh"
test -s "$w/sign.sh"
. "$w/ubi.sh"
cd "$dst"
. "$w/sign.sh"
sha256sum Q10-P20-LuCI.ubi | cut -d' ' -f1 >verified.sha256
sha256sum artifacts.tar Q10-P20-LuCI.ubi
