#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab10
echo '5a2e986847815a1cce658edbc59d44635a25c739e4c39bfc42f5d31313fa507d  port/p20r5/coremark.tar.gz' | sha256sum -c -
t=$(mktemp -d "$out/core.XXXXXX")
tar xzf port/p20r5/coremark.tar.gz -C "$t"
cd "$t/coremark-main"
md5sum -c coremark.md5
# Boot-time network time adjustments must not change the benchmark timer.
sed -i 's/clock_gettime(CLOCK_REALTIME,/clock_gettime(CLOCK_MONOTONIC,/' posix/core_portme.c
grep -q 'clock_gettime(CLOCK_MONOTONIC,' posix/core_portme.c
aarch64-linux-gnu-gcc -O2 -static -s -pthread -I. -Iposix -DITERATIONS=0 -DMULTITHREAD=4 -DUSE_PTHREAD=1 '-DFLAGS_STR="-O2 -static -pthread -DMULTITHREAD=4 -DUSE_PTHREAD=1"' core_main.c core_list_join.c core_matrix.c core_state.c core_util.c posix/core_portme.c -o "$out/coremark"
sha256sum "$out/coremark"
qemu-aarch64 "$out/coremark" 0 0 0x66 1000 7 1 2000 > "$out/short.log"
grep -E 'Parallel|ERROR|crcfinal|time .*secs' "$out/short.log"
grep -q '^Parallel PThreads : 4' "$out/short.log"
