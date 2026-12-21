#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ "$(cat /etc/q10/features-version)" = P14 ] && [ "$(uname -r)" = 6.12.118-q10-openwrt-product2 ] || exit 1
[ -s /lib/q10/q10-cell-common.tar.gz ] && [ "$(cat /sys/class/mtd/mtd43/name)" = rootfs_a ] && [ "$(cat /sys/class/mtd/mtd43/size)" = 501219328 ] || exit 1
grep -q ' / ubifs ' /proc/mounts || exit 1
sha256sum -c SHA256SUMS || exit 1
b=/etc/q10/pre-upgrade
mkdir -p "$b"
for n in platform.sh do_stage2;do
 if [ -f "/lib/upgrade/$n" ] && [ ! -f "$b/$n" ];then cp -p "/lib/upgrade/$n" "$b/$n";fi
done
while read -r sum f; do
 case "$f" in files/*) dst=/${f#files/};; *) exit 1;;esac
 mkdir -p "$(dirname "$dst")"
 cp -p "$f" "$dst.new"
 mv -f "$dst.new" "$dst"
done <SHA256SUMS
rm -f /tmp/luci-indexcache*
sync
echo 'P14 bridge installed. Reboot and use HTTPS. This does not update the kernel.'
