#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
dst=$PWD/out/p14
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w" | tee "$dst/last"
src=$PWD/port/product14
cd "$dst"
r=$w/root
cp -a stage "$r"
f=$w/Q10-features
mkdir -p "$f"
python3 "$src/apply.py" "$r" "$f"
cp -a repo "$f/"
cp "$src/install.sh" "$f/"
(cd "$f"; find files repo -type f -print |sort |xargs sha256sum >SHA256SUMS; sha256sum log-base >>SHA256SUMS; sh -n install.sh; sha256sum -c SHA256SUMS >/dev/null)
(cd "$r";sha256sum -c etc/q10/payload.SHA256SUMS; cd lib/q10;sha256sum -c SHA256SUMS >/dev/null)
sh -n "$r/etc/init.d/q10-terminal"
sh -n "$r/usr/libexec/q10-flow"
tar czf Q10-features.tar.gz -C "$w" Q10-features
cd /home/ma/q10-kernel612
sed -n '/^mkfs.ubifs /,$p' scripts/build_q10_product12.sh |sed 's/p12/p14/g;s/P12/P14/g' >"$w/ubi.sh"
. "$w/ubi.sh"
