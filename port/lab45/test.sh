#!/bin/bash
set -euo pipefail
ulimit -c 0
cd "$(dirname "$0")/../.."
mkdir -p out/lab45
python3 port/lab45/test-role.py
t=$(mktemp -d out/lab45/unit.XXXXXX)
cd port/lab45
t=../../$t
sed -n '/^struct q10_power {/,/^ int verify,.*};/p' q10_power.c > "$t/test-struct.h"
sed '/^static DEVICE_ATTR_WO(window)/,$d' policy.c > "$t/window-test.h"
for test in port adc cell;do
 gcc -I"$t" -g -O1 -fsanitize=undefined -fno-sanitize-recover=undefined "test-$test.c" -o "$t/test-$test"
 "$t/test-$test"
done
if [ -e test-bench.py ];then python3 test-bench.py;fi

python3 test-boot.py

python3 test-service.py
echo "DVFS shutdown and recovery OK"
