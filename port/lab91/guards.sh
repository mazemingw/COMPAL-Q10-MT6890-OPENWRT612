#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
k=$(cat out/source-lab91.tree)
r="$(cat out/lab86/last)/root"
for t in cap direct base power;do python3 port/lab91/test-$t.py "$k";done
python3 port/lab91/test-early.py "$k" "$r"
python3 port/lab73-compat/test-role.py
python3 port/lab88/test_handoff.py "$k"
python3 port/lab89/test_isolation.py "$k"
