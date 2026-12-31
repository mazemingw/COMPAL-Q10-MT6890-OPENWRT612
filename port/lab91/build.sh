#!/bin/bash
# Build Lab91 kernel, module set and signed root filesystem as a single release.
set -euo pipefail
cd "$(dirname "$0")/../.."
src=$PWD/port/lab89
out=$PWD/out/lab91
dock=$PWD/port/lab91
base=$(cat out/lab86/last)
ubi_base=$(cat out/lab61/last)
tools=$(cat out/lab56/last)
echo "d53ef46647f4eb6e2bc86602738ba64e9f358ea07ea5192de992fc1f76a294ee  $base/images/rootfs-p20.ubi" | sha256sum -c -
echo "0d3828842a94aeba6fce00358bf9053bd090dacd87193b8093b270c57010baaf  $base/root/usr/libexec/q10-image" | sha256sum -c -
mkdir -p "$out"
w=$(mktemp -d "${Q10_ROOT_WORKDIR:-$out}/build.XXXXXX")
echo "$w" >"$out/current"
r="$w/root"
dst="$w/images"
mkdir "$dst" "$w/check" "$w/p19"
cp -a "$base/root" "$r"
test "$(modinfo -F version "$out/modules/q10_qdma_flow.ko")" = 89.0
abi=$(cat "$out/kernel.release")
test "$abi" = 6.12.118-q10-openwrt-nvmex-P20-Lab91
for f in "$r"/lib/q10/*.ko; do
 n=$(basename "$f")
 install -m 644 "$out/modules/$n" "$f"
 test "$(modinfo -F vermagic "$f" | cut -d' ' -f1)" = "$abi"
done
(cd "$r/lib/q10"; sha256sum *.ko > SHA256SUMS;sha256sum -c SHA256SUMS)
install -m 755 "$out/q10-image.arm64" "$r/usr/libexec/q10-image"


Q10_AUTORATE_OUT="$out" bash "$src/auto.sh"
cmp "$out/q10-autorate" out/lab89/q10-autorate
install -m755 "$out/q10-autorate" "$r/usr/libexec/"
python3 "$src/patch.py" "$r"
python3 "$dock/patch.py" "$r"
python3 "$dock/finish.py" "$r"
aarch64-linux-gnu-gcc -Wall -Wextra -Werror -Os -static -s "$dock/zero.c" -o "$r/usr/libexec/q10-zero"
install -m755 "$dock/zero.init" "$r/etc/init.d/q10-zero"
for rc in S16 K85;do ln -s ../init.d/q10-zero "$r/etc/rc.d/${rc}q10-zero";done
python3 "$dock/test-zero.py" "$r"
python3 "$dock/test-diag.py" "$r"
# q10-diag is a compiled helper now. Do not parse it as a shell script.
aarch64-linux-gnu-gcc -Wall -Wextra -Werror -Os -static -s "$dock/diag.c" -o "$r/usr/sbin/q10-diag"
python3 port/lab10/cache.py "$r"
for f in header.ut themes/argon/head.ut; do
 grep -q 'luci.js?v=.*-q10-lab91-' "$r/usr/share/ucode/luci/template/$f"
done
qemu-aarch64 -L "$r" "$r/usr/bin/ucode" -T -c -o "$w/footer.uc" "$r/usr/share/ucode/luci/template/footer.ut"
qemu-aarch64 -L "$r" "$r/usr/bin/lua5.1" -e "assert(loadfile('$r/usr/lib/q10/q10-ppe.lua'))"
for f in etc/init.d/{log,q10-zero,q10-services,q10-hardware} usr/sbin/{q10-charge-p16,q10-usb-up,q10-usb-config,q10-host-lan,q10-role} usr/libexec/q10-sim-read usr/sbin/{q10-qdma-flow,q10-qdma-trial,q10-usb-up,q10-sim-watch,q10-ports,q10-wait-power} usr/libexec/{q10-ppe-control,q10-sqm,q10-flow,q10-md-recover,q10-cell-watch,q10-wifi-watch,rpcd/q10,rpcd/q10-uplink-probe};do
 sh -n "$r/$f"
 qemu-aarch64 -L "$r" "$r/bin/busybox" sh -n "$r/$f"
done
python3 port/lab86/test-recovery.py "$r"
python3 port/lab86/test-sim.py "$r"
python3 "$src/test_modes.py" "$r"
python3 "$dock/test-boot.py" "$r"
diff -qr --no-dereference "$base/root" "$r" > "$w/changes" || test "$?" = 1
. "$ubi_base/ubi61.sh"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
cp "$(cat out/lab86/last)/root/usr/libexec/q10-image" "$w/p19/"
cp "$r/usr/libexec/q10-image" "$dst/"
sed 's/nvmex-P20\/P20/nvmex-P20-Lab91\/P20/;s/P19_REJECTS_P20_OK/LAB86_REJECTS_LAB89_OK/' "$tools/sign28.sh" >"$w/sign89.sh"
(cd "$dst"; . "$w/sign89.sh")
for lab in 87 88 89 89-compat 89e 90; do
 install -m755 "out/lab$lab/q10-image.arm64" "$w/p19/check-$lab"
 if qemu-aarch64 "$w/p19/check-$lab" offline "$dst/Q10-P20-LuCI.ubi" >"$w/reject-$lab" 2>&1;then exit 1;fi
 grep -q '签名' "$w/reject-$lab" || { cat "$w/reject-$lab"; exit 1; }
 echo "PASS Lab$lab rejects Lab91"
done
if qemu-aarch64 "$r/usr/libexec/q10-image" offline out/lab89/Lab89-LuCI.ubi >"$w/reject-b" 2>&1;then exit 1;fi
grep -q '签名' "$w/reject-b"
echo "PASS Lab91 rejects original Lab89"
if qemu-aarch64 "$r/usr/libexec/q10-image" offline out/lab89-compat/Lab89D-LuCI.ubi >"$w/reject-d" 2>&1;then exit 1;fi
grep -q '签名' "$w/reject-d"
echo "PASS Lab91 rejects Lab89D"
if qemu-aarch64 "$r/usr/libexec/q10-image" offline out/lab89e/Lab89E-LuCI.ubi >"$w/reject-e" 2>&1;then exit 1;fi
grep -q '签名' "$w/reject-e"
echo "PASS Lab91 rejects Lab89E"
if qemu-aarch64 "$r/usr/libexec/q10-image" offline out/lab90/Lab90-LuCI.ubi >"$w/reject-90-back" 2>&1;then exit 1;fi
grep -q '签名' "$w/reject-90-back"
echo "PASS Lab91 rejects Lab90"
cp "$dst/Q10-P20-LuCI.ubi" "$out/Lab91-LuCI.ubi"
cp "$dst/rootfs-p20.ubi" "$out/rootfs.ubi"
printf '%s\n' "$w" > "$out/last"
cp "$w/changes" "$out/changes.txt"
(cd "$out"; sha256sum rootfs.ubi Lab91-LuCI.ubi >final-check; cat final-check)
