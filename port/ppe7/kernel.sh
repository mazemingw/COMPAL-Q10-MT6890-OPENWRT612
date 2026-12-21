#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/ppe7
base=$(cat out/ppe6/tree)
echo "bf3e4ce8912c550983bc64968132fa9b7f83dca3b62b2e7e25bad6d262517f64  $base/arch/arm64/boot/Image" | sha256sum -c -
if [ ! -f "$out/tree" ];then
 k=$(mktemp -d /dev/shm/q10-lab7.XXXXXX)
 cp -a "$base/." "$k/"
 echo "$k" > "$out/tree"
fi
k=$(cat "$out/tree")
[[ "$k" == /dev/shm/q10-lab7.?????? ]]
python3 port/ppe7/kernel.py "$base" "$k"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-ppe-lab7 KBUILD_BUILD_HOST=mt6890
make -s -C "$k" -j10 Image > "$out/k.log" 2>&1 || { grep -E 'error:|undefined reference|Error [12]' "$out/k.log" | head -25;exit 1; }
cmp "$base/.config" "$k/.config"
cp "$k/.config" "$out/config"
cp "$k/arch/arm64/boot/Image" "$out/Image"
grep -qa 'q10-ppe-lab7@mt6890' "$out/Image"
grep -qa 'wifi_queued=' "$out/Image"
Q10_KERNEL_OUTPUT=out/ppe7 python3 scripts/probe_p12.py
sha256sum "$out/Image"
