#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
o=$PWD/out/lab19
b=$(cat out/lab18/tree)
echo "16e8bfddcabddcaa656e46ab2ce352d3c4e80e6db9dda6f7654d48d6008cd759  $b/arch/arm64/boot/Image"|sha256sum -c -
echo "6ccee89a1cac37ff437082c20a67c897a63d689fc67ff54ba2153541e62970b9  out/ppe/ppe-lab5-kernel-overlay.tar.gz"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "$o/q10-lab19.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(cat "$o/tree")
[[ "$k" == $o/q10-lab19.?????? ]]
if [ ! -s "$o/overlay" ]; then
 mkdir -p "$o/base5"
 tar xzf out/ppe/ppe-lab5-kernel-overlay.tar.gz -C "$o/base5"
 tar xzf out/ppe/ppe-lab5-kernel-overlay.tar.gz --exclude=.config -C "$k"
 cp "$b"/.config "$k"/.config
 "$k/scripts/config" --file "$k/.config" -e MTK_TINYSYS_MEDMCU_SUPPORT
 cp "$b/net/bridge/br_device.c" "$o/base5/bridge-original.c"
 mkdir -p "$o/base6/net/bridge"
 cp -a "$o/base5/." "$o/base6/"
 cp "$b/net/bridge/br_device.c" "$o/base6/net/bridge/"
 dir=drivers/net/q10ppe
 cp port/ppe6/snapshot.inc "$k/$dir/"
 sed -e 's/lab=5 /lab=6 /' -e '/^static int qstatus/i #include "snapshot.inc"' -e '/proc_create_single("q10_ppe_status"/a\	proc_create_single("q10_ppe_snapshot", 0400, NULL, q6sample);' "$o/base5/$dir/q10-init.inc" > "$o/base6/$dir/q10-init.inc"
 echo ok >"$o/overlay"
fi
python3 port/ppe7/kernel.py "$o/base6" "$k"
if test -f port/lab19/install.py;then python3 port/lab19/install.py "$o/base6" "$k";fi
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab19 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab19
make -s -C "$k" olddefconfig >"$o/conf.log" 2>&1
"$k/scripts/diffconfig" "$b/.config" "$k/.config" | tee "$o/config.delta"
grep -qx CONFIG_HW_NAT=y "$k/.config"
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -25 "$o/kernel.log";exit 1; }
cmp "$b/include/generated/utsrelease.h" "$k/include/generated/utsrelease.h"
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/ppe/q10-ppe-usb.dtb "$o/p20-fdt.dtb"
grep -qa '#Lab19 SMP' "$o/Image"
Q10_KERNEL_OUTPUT=out/lab19 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -8 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
