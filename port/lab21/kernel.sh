#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
o=$PWD/out/lab21
b=$(cat out/lab19/tree)
echo "e69dc56a58af7d0a2dbdcc7e179e5890d4c231fe2190f41e39816e1305aba3fe  $b/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "$o/q10-lab21.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(cat "$o/tree")
[[ "$k" == $o/q10-lab21.?????? ]]
sed -i 's/lab=19 /lab=21 /g;s/PPE Lab19/PPE Lab21/g' "$k/drivers/net/q10ppe/"{q10-init.inc,selftest.inc}
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab21 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab21
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -15 "$o/kernel.log";exit 1; }
cmp "$b/.config" "$k/.config"
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/lab19/p20-fdt.dtb "$o/p20-fdt.dtb"
grep -qa '#Lab21 SMP' "$o/Image"
grep -qa 'lab=21 ' "$o/Image"
Q10_KERNEL_OUTPUT=out/lab21 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -10 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
