#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
d=$PWD/out/ppe
k=$(cat "$d/tree")
[ "$k" = /dev/shm/q10-ppe-$(id -u)-linux-6.12.118 ]
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
export KBUILD_BUILD_USER=q10-ppe-lab5 KBUILD_BUILD_HOST=mt6890
if [ "$1" = prepare ];then
 python3 port/ppe/prepare.py
 "$k"/scripts/config --file "$k/.config" -e MTK_TINYSYS_MEDMCU_SUPPORT
 make -s -C "$k" olddefconfig
 grep -q '^CONFIG_HW_NAT=y' "$k/.config"
fi
if [ "$1" = full ];then set -- Image;else set -- drivers/misc/mediatek/ drivers/net/q10ppe/ drivers/rpmsg/;fi
make -k -s -C "$k" -j10 "$@" >"$d/k.log" 2>&1 || { grep -E 'error:|undefined reference|No rule|Error [0-9]$' "$d/k.log" |head -28;exit 1; }
echo OK
