#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/ppe6
base=$(cat out/ppe/tree)
echo "e5923b24f71d6b21091794823dafe67dad1ead93d28a865a870694b57c1d8284  $base/arch/arm64/boot/Image" | sha256sum -c -
echo "9e592c27bdc1d78a2d8b3931f8439bf8cd83b3cc9240caa9d929a4142b984028  $base/drivers/net/q10ppe/q10-init.inc" | sha256sum -c -
if [ ! -f "$out/tree" ];then
 k=$(mktemp -d /dev/shm/q10-lab6.XXXXXX)
 cp -a "$base/." "$k/"
 echo "$k" > "$out/tree"
fi
k=$(cat "$out/tree")
[[ "$k" == /dev/shm/q10-lab6.?????? ]]
dir=drivers/net/q10ppe
cp port/ppe6/snapshot.inc "$k/$dir/"
sed -e 's/lab=5 /lab=6 /' -e '/^static int qstatus/i #include "snapshot.inc"' -e '/proc_create_single("q10_ppe_status"/a\	proc_create_single("q10_ppe_snapshot", 0400, NULL, q6sample);' "$base/$dir/q10-init.inc" > "$k/$dir/q10-init.inc"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-ppe-lab6 KBUILD_BUILD_HOST=mt6890
make -s -C "$k" -j10 Image > "$out/k.log" 2>&1 || { tail -20 "$out/k.log"; exit 1; }
cmp "$base/.config" "$k/.config"
cp "$k/.config" "$out/config"
cp "$k/arch/arm64/boot/Image" "$out/Image"
grep -qa 'q10-ppe-lab6@mt6890' "$out/Image"
grep -qa 'q10_ppe_snapshot' "$out/Image"
Q10_KERNEL_OUTPUT=out/ppe6 python3 scripts/probe_p12.py
sha256sum "$out/Image"
