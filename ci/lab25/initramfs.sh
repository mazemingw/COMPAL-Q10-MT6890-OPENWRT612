#!/usr/bin/env bash
set -euo pipefail
k=$1
work=$2
out=$3
input=$4
d="$work/early"
mkdir "$d"
cp port/lab25/init "$out/q10-root" "$out"/external/q10_{pmt,nandx}_repartition1.ko "$d/"
cp "$input"/{busybox,regulatory.db,regulatory.db.p7s} "$d/"
for f in "$d"/*; do test -s "$f"; done
LC_ALL=C aarch64-linux-gnu-readelf -h "$d/busybox" | grep -q AArch64
if aarch64-linux-gnu-readelf -l "$d/busybox" | grep INTERP; then
    echo 'Expected a static ARM64 BusyBox' >&2
    exit 1
fi
sed "s|@INPUT@|$d|g" ci/initramfs.list >"$work/early.list"
"$k/scripts/config" --file "$k/.config" --set-str INITRAMFS_SOURCE "$work/early.list" -e INITRAMFS_COMPRESSION_GZIP
make -s -C "$k" olddefconfig
make -s -C "$k" -j"$JOBS" Image
grep -aFq Q10_LAB25_CONFIG_DEFER_FAILED "$k/usr/initramfs_data.cpio"
