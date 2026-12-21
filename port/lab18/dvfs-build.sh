#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
o=$PWD/out/lab18
k=$(cat "$o/tree")
t=$(mktemp -d "$o/dvfs.XXXXXX")
cp port/lab18/{hw.h,opp.h,measure.h,steps.h,sim.h,q10_dvfs.c,test-steps.c} "$t/"
cd "$t"
gcc -Wall -Werror -O2 test-steps.c -o test-steps
./test-steps
printf '#define Q10_SIM\n#include "q10_dvfs.c"\n' > lab18_sim.c
printf '#define Q10_VALIDATE\n#include "q10_dvfs.c"\n' > lab18_walk.c
echo 'obj-m := q10_dvfs.o lab18_sim.o lab18_walk.o' > Makefile
make -s -C "$k" M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
for file in q10_dvfs.ko lab18_sim.ko lab18_walk.ko;do
 test -z "$(modinfo -F depends "$file")"
 cp "$file" "$o/"
done
! strings q10_dvfs.ko |grep -E 'stub_temp|simulated|lab18_sim'
! aarch64-linux-gnu-nm -u lab18_sim.ko |grep -E 'ioremap|nvmem|thermal_zone'
kt=$(cat /home/ma/q10-kernel612/out/lab17/tree)
mkdir current
cp *.h lab18_walk.c q10_dvfs.c current/
echo 'obj-m := lab18_walk.o q10_dvfs.o' > current/Makefile
make -s -C "$kt" M="$t/current" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp current/lab18_walk.ko "$o/lab17_walk.ko"
cp current/q10_dvfs.ko "$o/lab17_release.ko"
sha256sum "$o/lab17_walk.ko" "$o/lab17_release.ko" "$o/q10_dvfs.ko"
modinfo q10_dvfs.ko|grep -E 'vermagic|depends'
