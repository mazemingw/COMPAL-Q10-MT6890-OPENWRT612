#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
out=$PWD/out/lab17
base=$(cat out/p20/tree)
echo "a5d6cd44845b4ce4d4ec5b767e15efc5d8f5059c97e7303837131f7198a15a0c  $base/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$out/tree" ];then
 k=$(mktemp -d $out/q10-lab17.XXXXXX)
 cp -a "$base/." "$k/"
 echo "$k" >"$out/tree"
fi
k=$(cat "$out/tree")
[[ "$k" == $out/q10-lab17.?????? ]]
# P20 updater, modem tools and kmods require this exact UTS_RELEASE.
# Use Kbuild's version field for the Lab revision.
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab17 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab17
"$k/scripts/config" --file "$k/.config" -e CPU_FREQ -e CPU_FREQ_DEFAULT_GOV_SCHEDUTIL -e CPU_FREQ_GOV_SCHEDUTIL -d CPU_FREQ_DEFAULT_GOV_PERFORMANCE
make -s -C "$k" olddefconfig >"$out/config-update.log" 2>&1
grep -qx CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y "$k/.config"
"$k/scripts/diffconfig" "$base/.config" "$k/.config" |tee "$out/config.delta"
make -s -C "$k" -j10 Image modules >"$out/kernel.log" 2>&1 || { tail -12 "$out/kernel.log";exit 1; }
test -s "$k/Module.symvers"
cmp "$base/include/generated/utsrelease.h" "$k/include/generated/utsrelease.h"
cp "$k/.config" "$out/config"
cp "$k/arch/arm64/boot/Image" "$out/Image"
cp out/p20/p20-fdt.dtb "$out/p20-fdt.dtb"
# Software OTG control as on the SGM7220 reference board. No GPIO41 override.
grep -qa 'q10-lab17@mt6890' "$out/Image"
grep -qa '#Lab17 SMP' "$out/Image"
Q10_KERNEL_OUTPUT=out/lab17 python3 scripts/probe_p12.py >"$out/probe.log" 2>&1 || { tail -5 "$out/probe.log";exit 1; }
sha256sum "$out/Image" "$out/p20-fdt.dtb"
