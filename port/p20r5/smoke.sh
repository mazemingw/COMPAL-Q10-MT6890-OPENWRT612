#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
out=$PWD/out/p20r5
t=$(mktemp -d "$out/test.XXXXXX")
echo "$t" > "$out/test"
r=$(cat "$out/staged")/root
i=$t/initrd
mkdir -p "$i"/{dev,sys,proc,tmp}
cp -a "$r"/{etc,sbin,bin,lib,usr,var} "$i"/
cp port/p20r5/test-init "$i/init"
chmod 755 "$i/init"
(cd "$i";find .|cpio -o -H newc --quiet >"$t/a.cpio")
timeout 155 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 1600 -smp 2 -kernel out/p20r5/Image -append 'console=ttyAMA0 rdinit=/init panic=-1' -initrd "$t/a.cpio" -nographic -nic none -no-reboot >"$t/log" 2>&1 || :
tail -24 "$t/log"
grep -q '^R5_OK' "$t/log"
