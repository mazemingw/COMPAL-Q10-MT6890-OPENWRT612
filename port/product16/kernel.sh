#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
d=$PWD/out/p16
k=$PWD/build/p16-linux-6.12.118
r=$(cat out/p15/last)/root
if [ ! -e "$k" ];then cp -a --reflink=auto build/p15-linux-6.12.118 "$k";fi
mkdir -p "$d/modules"
# Only a local release label change on otherwise identical, unsigned P15 module objects.
old=6.12.118-q10-openwrt-product2
new=6.12.118-q10-openwrt-nvmex-P16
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
for name in q10_nandx_repartition1 q10_pmt_repartition1;do cmp "$r/lib/q10/$name.ko" out/product2-kernel/$name.ko;done
sed "s|$PWD/out/product2-kernel/\\(q10_.*\\.ko\\)|$d/modules/\\1|" out/product2-kernel/initramfs.list >"$d/initramfs.list"
test "$(grep -c /p16/modules/ "$d/initramfs.list")" = 2
"$k/scripts/config" --file "$k/.config" --set-str LOCALVERSION "-q10-openwrt-nvmex-P16" --set-str INITRAMFS_SOURCE "$d/initramfs.list"
KBUILD_BUILD_USER=nvmex make -C "$k" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j8 olddefconfig Image >"$d/kernel.log" 2>&1 || { tail -18 "$d/kernel.log";exit 1; }
diff <(grep -vE '^CONFIG_(LOCALVERSION|INITRAMFS_SOURCE)=' out/p15/config) <(grep -vE '^CONFIG_(LOCALVERSION|INITRAMFS_SOURCE)=' "$k/.config")
grep -F "$new" "$k/include/generated/utsrelease.h"
cp "$k/arch/arm64/boot/Image" "$d/Image";cp "$k/.config" "$d/config"
Q10_KERNEL_OUTPUT=out/p16 python3 scripts/probe_p12.py
tar cf "$d/kernel.tar" -C "$d" Image config qemu-placement-test.json
