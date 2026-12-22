#!/bin/bash
# Run in a disposable network namespace with private /tmp and /run.
set -eu
test "$(readlink /proc/self/ns/net)" != "$(readlink /proc/1/ns/net)"
ip link add ccmni2 type dummy
ip link set ccmni2 up
sed -e '/^trap /,$d' -e "s|/usr/libexec/q10-tc|$(command -v tc)|" -e 's|/proc/q10_ppe_status|/tmp/ppe|' port/lab45/q10-sqm >/tmp/test
. /tmp/test
enabled=1
pct=
cfg(){
 case "$1" in
  q10ppe.down) echo 100;;
  q10ppe.up) echo 20;;
  q10ppe.percent) echo "$pct";;
  q10ppe.sqm) echo "$enabled";;
  *) echo 0;;
 esac
}
timeout(){ echo ccmni2; }
jsonfilter(){ cat; }
logger(){ echo "$*"; }
echo 'paused=1 ' >/tmp/ppe
tick
grep -qx 'active ccmni2 90000 18000 90' "$d/status"
tick
queues ccmni2
queues q10ifb
pct=80
tick
grep -qx 'active ccmni2 80000 16000 80' "$d/status"
echo 'paused=0 ' >/tmp/ppe
tick
grep -q '^conflict ' "$d/status"
test ! -e /sys/class/net/q10ifb
echo 'paused=1 ' >/tmp/ppe
tc qdisc add dev ccmni2 root handle 123: fq_codel
tick
grep -q '^occupied ' "$d/status"
queues ccmni2|grep 'fq_codel 123:'
tc qdisc del dev ccmni2 root
tick
enabled=0
tick
test ! -e /sys/class/net/q10ifb
if queues ccmni2|grep -E 'ingress|cake';then exit 1;fi
echo 'PASS SQM default, reconfigure, conflict, foreign qdisc, cleanup'
