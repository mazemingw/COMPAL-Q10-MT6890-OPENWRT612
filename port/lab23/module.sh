#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab23
k=$(cat "$out/tree")
cmp "$k/.config" "$out/config"
t=$(mktemp -d "$out/modules.XXXXXX")
src=$PWD/port/lab23
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
mkdir "$t/mtu3"
cp out/lab9/mtu3.TpylFp/{mtu3_*.c,*.h,Makefile} "$t/mtu3"
(cd "$t/mtu3";python3 "$src/mtu3.py")
make -s -C "$k" M="$t/mtu3" -j8 modules
for f in "$t"/mtu3/mtu3.ko;do
 aarch64-linux-gnu-strip --strip-debug -o "$out/$(basename "$f")" "$f"
 test "$(modinfo -F vermagic "$f")" = '6.12.118-q10-openwrt-nvmex-P20 SMP mod_unload aarch64'
 test -z "$(modinfo -F depends "$f")"
done
echo "$t" >"$out/modules"
echo LAB23_MODULES_OK
