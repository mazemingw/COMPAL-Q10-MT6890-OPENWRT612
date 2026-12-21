#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
out=$PWD/out/lab20
t=$(mktemp -d /dev/shm/q10-test18.XXXXXX)
echo "$t" > "$out/test"
r=$(cat "$out/staged")/root
i=$t/initrd
mkdir -p "$i"/{dev,sys,proc,tmp}
cp -a "$r"/{etc,sbin,bin,lib,usr,var} "$i"/
cp port/lab20/test-init "$i/init"
chmod 755 "$i/init"
(cd "$i";find .|cpio -o -H newc --quiet >"$t/a.cpio")
timeout 245 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 1600 -smp 4 -kernel out/lab20/Image -append 'console=ttyAMA0 rdinit=/init panic=-1' -initrd "$t/a.cpio" -nographic -nic none -no-reboot >"$t/log" 2>&1 || :
tail -24 "$t/log"
grep -q '^LAB20_OK' "$t/log"
