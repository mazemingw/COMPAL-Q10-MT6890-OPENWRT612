#!/bin/bash
set -euo pipefail
ulimit -c 0
cd /home/ma/q10-kernel612
python3 port/lab24/test-control.py
t=$(mktemp -d out/lab24/unit.XXXXXX)
cd port/lab24
t=../../$t
sed -n '/^struct q10_power {/,/^ int verify,.*};/p' q10_power.c > "$t/test-struct.h"
for test in port adc;do
 gcc -I"$t" -g -O1 -fsanitize=undefined -fno-sanitize-recover=undefined "test-$test.c" -o "$t/test-$test"
 "$t/test-$test"
done
if [ -e test-bench.py ];then python3 test-bench.py;fi

python3 test-boot.py
