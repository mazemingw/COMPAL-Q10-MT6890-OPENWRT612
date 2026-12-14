#!/bin/sh
set -eu
D=/lib/modules/$(uname -r)
mkdir -p "$D"
while read -r hash name;do
 case "$name" in */*|'') continue;;*.ko) [ -f "/lib/q10/$name" ] && ln -sf "../../q10/$name" "$D/$name";;esac
done </lib/q10/SHA256SUMS
sync
(sleep 2;reboot) >/tmp/q10-reboot.log 2>&1 </dev/null &
echo Q10_RESTART_FOR_AUTOSTART_CHECK
