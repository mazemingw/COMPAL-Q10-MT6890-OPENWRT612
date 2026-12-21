#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
d=$PWD/out/p19
k=/dev/shm/q10-p19-$(id -u)-linux-6.12.118
r=$(cat out/p18/last)/root
if [ ! -e "$k" ];then cp -a --reflink=auto build/p16-linux-6.12.118 "$k";fi
mkdir -p "$d/modules"
# Reuse unchanged ABI-compatible external modules. Rebuild q10_power in build.sh.
old=6.12.118-q10-openwrt-nvmex-P16
new=6.12.118-q10-openwrt-nvmex-P19
for f in "$r"/lib/q10/*.ko;do
 n=$(basename "$f")
 case "$(modinfo -F vermagic "$f")" in "$old "*) ;; *store1*) continue;; *) exit 1;;esac
 [ -z "$(modinfo -F signer "$f")" ]
 aarch64-linux-gnu-objcopy --dump-section .modinfo="$d/orig" --dump-section .text="$d/text" "$f" "$d/work.o"
 LC_ALL=C sed "s/vermagic=$old /vermagic=$new /g" "$d/orig" >"$d/modinfo"
 aarch64-linux-gnu-objcopy --update-section .modinfo="$d/modinfo" "$f" "$d/modules/$n"
 aarch64-linux-gnu-objcopy --dump-section .text="$d/verify" "$d/modules/$n" "$d/work.o"
 cmp "$d/text" "$d/verify"
 test "$(modinfo -F vermagic "$d/modules/$n")" = "$new SMP mod_unload aarch64"
done
echo "$k" > "$d/tree"
sed "s|$PWD/out/product2-kernel/\\(q10_.*\\.ko\\)|$d/modules/\\1|" out/product2-kernel/initramfs.list >"$d/initramfs.list"
test "$(grep -c /p19/modules/ "$d/initramfs.list")" = 2
"$k/scripts/config" --file "$k/.config" --set-str LOCALVERSION "-q10-openwrt-nvmex-P19" --set-str INITRAMFS_SOURCE "$d/initramfs.list"
drivers="USB_PEGASUS USB_RTL8150 USB_LAN78XX USB_NET_CDC_EEM USB_NET_SR9700 USB_NET_SR9800 USB_NET_SMSC75XX USB_NET_SMSC95XX USB_NET_MCS7830 USB_NET_CH9200 USB_NET_AQC111"
for opt in $drivers;do "$k/scripts/config" --file "$k/.config" -e "$opt";done
KBUILD_BUILD_USER=nvmex make -C "$k" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig >"$d/conf.log" 2>&1
diff -u out/p16/config "$k/.config" >"$d/conf.diff" || :
for opt in $drivers;do grep -x "CONFIG_$opt=y" "$k/.config";done
KBUILD_BUILD_USER=nvmex make -C "$k" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j10 Image >"$d/kernel.log" 2>&1 || { tail -18 "$d/kernel.log";exit 1; }
grep -F "$new" "$k/include/generated/utsrelease.h"
cp "$k/arch/arm64/boot/Image" "$d/Image";cp "$k/.config" "$d/config"
Q10_KERNEL_OUTPUT=out/p19 python3 scripts/probe_p12.py
tar cf "$d/kernel.tar" -C "$d" Image config qemu-placement-test.json
