#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
o=$PWD/out/lab22
b=$(cat out/lab21/tree)
echo "c69874702a1b7626a1286c62060cdedc2c7323f5dc5cd5d1157b558c7b9f11ce  $b/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "$o/q10-lab22.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(cat "$o/tree")
[[ "$k" == $o/q10-lab22.?????? ]]
sed -i 's/lab=21 /lab=22 /g;s/PPE Lab21/PPE Lab22/g' "$k/drivers/net/q10ppe/"{q10-init.inc,selftest.inc}
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab22 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab22
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -15 "$o/kernel.log";exit 1; }
cmp "$b/.config" "$k/.config"
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/lab21/p20-fdt.dtb "$o/p20-fdt.dtb"
dt="$o/p20-fdt.dtb"
fdtput "$dt" /usb@11201000 usb-role-switch
fdtput -t x "$dt" /i2c@11c44000/charger@5b extcon "$(fdtget -t x "$dt" /extcon_usb phandle)"
grep -qa '#Lab22 SMP' "$o/Image"
grep -qa 'lab=22 ' "$o/Image"
Q10_KERNEL_OUTPUT=out/lab22 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -10 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
