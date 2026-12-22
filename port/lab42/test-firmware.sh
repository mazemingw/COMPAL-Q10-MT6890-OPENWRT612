#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
o=out/lab42
r=$(cat "$o/last")/root
src=port/lab42
{
 bash "$src/test.sh"
 qemu-aarch64 -L "$r" "$r/usr/bin/lua" "$src/test-cell.lua" "$r/usr/lib/q10/q10-radio.lua"
 python3 "$src/test-early.py"
 python3 "$src/test-summary.py"
 python3 "$src/test-sms.py"
 python3 "$src/test-bridge.py"
} 2>&1 | tee "$o/test.log"
