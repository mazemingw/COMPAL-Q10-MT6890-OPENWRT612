#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
cd /home/ma/q10-kernel612
base=$(cat out/p20-charge/last)
echo "5210d05367b4678d69dfc4f356f1fa63dcf8c1c8c463b56b6137ab9c745afc96  out/p20-charge/Q10-P20-LuCI.ubi" | sha256sum -c -
echo "2ff24b8d478ddea9e9fd0ddcbe3dafe6dcb5ed8426376d4d0c5ce69b2eb8de68  $base/root/usr/sbin/q10-charge" | sha256sum -c -
echo "02edd9b1fcb93776ebabc9309fca2e752dc4730e273f0e66f8330d3305f91add  $src/q10-charge" | sha256sum -c -
mkdir -p out/p20-r4
w=$(mktemp -d "$PWD/out/p20-r4/build.XXXXXX")
echo "$w"
dst="$w/images"
mkdir "$dst"
r="$w/root"
cp -a "$base/root" "$r"
sh -n "$src/q10-charge"
install -m755 "$src/q10-charge" "$r/usr/sbin/q10-charge"
about="$r/www/luci-static/resources/view/q10/about.js"
sed -i 's/P20 R3/P20 R4/;s/沿用 P19 充电控制，修复 USB 拔线后状态残留和充电端口复检时序。/充电端口最多复检三次，等待电池条件满足后再计次。连续确认专用充电口后尝试 9 V，并核验实际输入电压。/' "$about"
grep -q 'P20 R4' "$about"
grep -q '最多复检三次' "$about"
grep -q 'command /usr/sbin/q10-charge' "$r/etc/init.d/q10-services"
(cd "$r/lib/q10"; sha256sum -c SHA256SUMS >/dev/null)
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"
test "$(wc -l <"$w/changes")" = 2
sed "s@\['usr/sbin/q10-voice'@['usr/sbin/q10-charge','usr/sbin/q10-voice'@" "$base/ubi.sh" > "$w/ubi.sh"
. "$w/ubi.sh"
cmp "$src/q10-charge" "$w"/check/*/rootfs/usr/sbin/q10-charge
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
sed -n '/^printf .COMPAL-Q10\/v1/,$p' port/product20/build.sh >"$w/sign.sh"
grep -q 'qemu-aarch64 ./q10-image offline' "$w/sign.sh"
cd "$dst"
. "$w/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > ../../last
