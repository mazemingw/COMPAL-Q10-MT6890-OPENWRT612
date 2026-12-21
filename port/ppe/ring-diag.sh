#!/bin/sh
# Q10 P20 Lab1. Execute locally from /tmp; the binary trailer is a kernel module.
run_diag() {
set -eu
export LC_ALL=C
[ "$(uname -r)" = '6.12.118-q10-openwrt-nvmex-P20' ] &&
grep -q 'q10-ppe-lab1@mt6890' /proc/version &&
[ -f /sys/firmware/devicetree/base/compal,med-lab ] &&
[ ! -e /sys/firmware/devicetree/base/ppe@15100000/compal,usb-downlink ] &&
grep -q 'med_ready=1 .*binding_enabled=0' /proc/q10_ppe_status ||
{ echo 'STOP: requires Lab1 01-med with MED ready. No need to flash back for this.'; exit 1; }
if grep -q '^q10_ring_ro ' /proc/modules; then echo 'STOP: module already present'; exit 1; fi
x=$(mktemp -d /tmp/q10-lab.XXXXXX)
trap 'rm -f "$x/q10_ring_ro.ko"; rmdir "$x"' EXIT
tail -c @SIZE@ "$0" > "$x/q10_ring_ro.ko"
echo "@HASH@  $x/q10_ring_ro.ko" | sha256sum -c - || exit 1
snapshot() {
 cat /proc/q10_ppe_status
 for d in /sys/class/net/ccmni*; do
  [ -e "$d/statistics/rx_packets" ] || continue
  printf '%s rx=%s tx=%s drops=%s\n' "$(basename "$d")" "$(cat "$d/statistics/rx_packets")" "$(cat "$d/statistics/tx_packets")" "$(cat "$d/statistics/rx_dropped")"
 done
 if insmod "$x/q10_ring_ro.ko"; then
  dmesg | grep 'q10-ring-ro:' | tail -2
  rmmod q10_ring_ro || exit 1
 else echo 'module unavailable'; fi
}
snapshot
ip -4 route get 223.5.5.5 2>/dev/null | awk '{for(i=1;i<NF;i++)if($i=="dev")print "IPv4 out=" $(i+1)}'
if grep -Eiq ':1EC2 ' /proc/net/udp /proc/net/udp6; then echo 'UDP 7874 socket=yes'; else echo 'UDP 7874 socket=no'; fi
for t in 223.5.5.5 119.29.29.29; do
 if ping -c 2 -W 2 "$t" >/dev/null 2>&1; then echo "ping $t OK"; else echo "ping $t failed"; fi
done
for t in 127.0.0.1 223.5.5.5; do
 if nslookup www.baidu.com "$t" >/dev/null 2>&1; then echo "DNS $t OK"; else echo "DNS $t failed"; fi
done
snapshot
echo 'Q10_DIAG_END'
}
run_diag
exit 0
