#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 ci/lab25/test-xmit.py
bash port/lab25/test.sh
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
gcc -Wall -Werror -O2 port/lab18/test-steps.c -o "$tmp/test-steps"
"$tmp/test-steps"
python3 ci/lab25/overlay.py "$tmp/overlay"
ui="$tmp/overlay/www/luci-static/resources"
mkdir "$tmp/views"
cp "$ui"/q10layout.js "$ui"/view/q10/*.js "$ui"/view/status/include/*.js "$tmp/views/"
Q10_VIEW_DIR="$tmp/views" node port/lab25/check-views.cjs
node port/lab25/test.cjs
cmp ci/init port/lab25/init
