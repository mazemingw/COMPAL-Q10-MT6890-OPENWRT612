#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab22
k=$(cat "$out/tree")
cmp "$k/.config" "$out/config"
t=$(mktemp -d "$out/modules.XXXXXX")
src=$PWD/port/lab22
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
mkdir "$t/mtu3" "$t/power"
cp out/lab9/mtu3.TpylFp/{mtu3_*.c,*.h,Makefile} "$t/mtu3"
(cd "$t/mtu3";python3 "$src/mtu3.py")
cp "$src"/*.{c,h} "$t/power"
echo 'obj-m := q10_power.o q10_sgm7220.o' >"$t/power/Makefile"
make -s -C "$k" M="$t/mtu3" -j8 modules
if [ "$1" = usb ];then exit;fi
make -s -C "$k" M="$t/power" -j4 modules
for f in "$t"/mtu3/mtu3.ko "$t"/power/q10_{power,sgm7220}.ko;do
 aarch64-linux-gnu-strip --strip-debug -o "$out/$(basename "$f")" "$f"
 test "$(modinfo -F vermagic "$f")" = '6.12.118-q10-openwrt-nvmex-P20 SMP mod_unload aarch64'
 test -z "$(modinfo -F depends "$f")"
done
echo "$t" >"$out/modules"
echo LAB22_MODULES_OK
