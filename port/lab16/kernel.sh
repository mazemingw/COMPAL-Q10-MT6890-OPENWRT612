#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
out=$PWD/out/lab16
base=$(cat out/p20/tree)
echo "a5d6cd44845b4ce4d4ec5b767e15efc5d8f5059c97e7303837131f7198a15a0c  $base/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$out/tree" ];then
 k=$(mktemp -d $out/q10-lab16.XXXXXX)
 cp -a "$base/." "$k/"
 echo "$k" >"$out/tree"
fi
k=$(cat "$out/tree")
[[ "$k" == $out/q10-lab16.?????? ]]
# P20 updater, modem tools and kmods require this exact UTS_RELEASE.
# Use Kbuild's version field for the Lab revision.
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab16 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab16
make -s -C "$k" -j10 Image >"$out/kernel.log" 2>&1 || { tail -12 "$out/kernel.log";exit 1; }
cmp "$base/.config" "$k/.config"
cmp "$base/include/generated/utsrelease.h" "$k/include/generated/utsrelease.h"
cp "$k/.config" "$out/config"
cp "$k/arch/arm64/boot/Image" "$out/Image"
cp out/p20/p20-fdt.dtb "$out/p20-fdt.dtb"
# Single owner: q10_power drives GPIO41 under its OTG interlocks.
dt="$out/p20-fdt.dtb"
node=/i2c@11c44000/charger@5b
test "$(fdtget -ts "$dt" "$node" compatible)" = compal,q10-rt9467-telemetry
ctl=$(fdtget -tu "$dt" /pinctrl@10005000 phandle)
fdtput -tu "$dt" "$node" usb-drvbus-gpios "$ctl" 41 0
test "$(fdtget -tu "$dt" "$node" usb-drvbus-gpios)" = "$ctl 41 0"
grep -qa 'q10-lab16@mt6890' "$out/Image"
grep -qa '#Lab16 SMP' "$out/Image"
Q10_KERNEL_OUTPUT=out/lab16 python3 scripts/probe_p12.py >"$out/probe.log" 2>&1 || { tail -5 "$out/probe.log";exit 1; }
sha256sum "$out/Image" "$out/p20-fdt.dtb"
