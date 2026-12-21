#!/bin/bash
set -euo pipefail
ulimit -c 0
cd "$(dirname "$0")/../.."
mkdir -p out/lab36
python3 port/lab36/test-control.py
python3 port/lab36/test-ct.py
python3 port/lab36/test-tail.py
python3 port/lab36/test-flow.py
python3 port/lab36/test-profile.py
python3 port/lab36/test-role.py
t=$(mktemp -d out/lab36/unit.XXXXXX)
cd port/lab36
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
