#!/bin/bash
set -euo pipefail
ulimit -c 0
cd "$(dirname "$0")/../.."
mkdir -p out/lab31
python3 port/lab31/test-control.py
python3 port/lab31/test-ct.py
python3 port/lab31/test-tail.py
python3 port/lab31/test-flow.py
t=$(mktemp -d out/lab31/unit.XXXXXX)
cd port/lab31
t=../../$t
sed -n '/^struct q10_power {/,/^ int verify,.*};/p' q10_power.c > "$t/test-struct.h"
for test in port adc;do
 gcc -I"$t" -g -O1 -fsanitize=undefined -fno-sanitize-recover=undefined "test-$test.c" -o "$t/test-$test"
 "$t/test-$test"
done
if [ -e test-bench.py ];then python3 test-bench.py;fi

python3 test-boot.py

python3 test-service.py
echo "DVFS shutdown and recovery OK"
