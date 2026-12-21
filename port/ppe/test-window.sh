#!/bin/sh
set -eu
grep -q 'stage=4 errno=0 .*binding_enabled=1' /proc/q10_ppe_status
rule=$(nft -a list chain inet fw4 forward |grep 'flow add @ft # handle' |sed 's/^[[:space:]]*//')
handle=${rule##* }
case "$handle" in ''|*[!0-9]*)exit 1;;esac
[ "$rule" = "meta l4proto { tcp, udp } flow add @ft # handle $handle" ]
h=$handle
restore() {
 trap - EXIT INT TERM HUP
 echo 0 > /proc/q10_ppe_enable || true
 if nft -a list chain inet fw4 forward |grep -F 'q10_lab5_window' |grep -q "# handle $h$"; then
 nft "replace rule inet fw4 forward handle $h meta l4proto { tcp, udp } flow add @ft"
 fi
}
trap restore EXIT
trap 'exit 1' INT TERM HUP
nft "replace rule inet fw4 forward handle $h meta l4proto { tcp, udp } ct original proto-src != 52836-52855 flow add @ft comment \"q10_lab5_window\""
echo "100s test window, TCP source 52836-52855"
for i in $(seq 1 20);do sleep 5;cat /proc/q10_ppe_status;done
