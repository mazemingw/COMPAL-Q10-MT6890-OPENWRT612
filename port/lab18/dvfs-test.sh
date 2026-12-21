#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
o=$PWD/out/lab18
t=$(mktemp -d /dev/shm/q10-dvfs.XXXXXX)
echo "$t" > "$o/dvfs-test"
r=$(cat out/lab17/last)/root
mkdir -p "$t/i"/{tmp,dev,sys,proc}
cp -a "$r"/{lib,bin,sbin,usr} "$t/i/"
cp "$o"/{lab18_sim.ko,q10_dvfs.ko} "$t/i/"
cp port/lab18/dvfs-init "$t/i/init"; chmod 755 "$t/i/init"
(cd "$t/i"; find . |cpio -o -H newc --quiet >"$t/initrd")
timeout 45 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 1200 -smp 4 -kernel "$o/Image" -append 'console=ttyAMA0 rdinit=/init panic=-1' -initrd "$t/initrd" -nographic -nic none -no-reboot >"$t/log" 2>&1 || :
tail -25 "$t/log"
grep -q '^DVFS_POLICY_OK' "$t/log"
! grep -Eq "WARNING: CPU:|Kernel panic|BUG:|Oops:" "$t/log"
