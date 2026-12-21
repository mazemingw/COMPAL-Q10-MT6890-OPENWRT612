#!/bin/sh
set -eu
cd /home/ma/q10-kernel612
dst=$PWD/out/p13fix
mkdir -p "$dst"
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w" | tee "$dst/last"
cp -a out/p12/build.gesIDG/root "$w/root"
r=$w/root
aarch64-linux-gnu-gcc -Wall -Werror -Os -static -s port/product13/factory.c -o "$r/usr/sbin/q10-factory-ro"
python3 port/product13/repack.py "$w"
for f in "$r/usr/sbin/q10-autostart" "$r/usr/sbin/q10-provision" "$w/Q10-fix/install.sh";do sh -n "$f";done
(cd "$w/Q10-fix";sha256sum -c CHECKSUMS)
(cd "$r";sha256sum -c etc/q10/payload.SHA256SUMS)
tar czf "$dst/Q10-fix.tar.gz" -C "$w" Q10-fix
if qemu-aarch64 "$r/usr/sbin/q10-factory-ro";then exit 1;fi
sed -n '/^mkfs.ubifs /,$p' scripts/build_q10_product12.sh |sed 's/p12/p13/g;s/P12/P13/g' >"$w/ubi.sh"
. "$w/ubi.sh"
