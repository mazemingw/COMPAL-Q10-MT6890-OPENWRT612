#!/bin/sh
uname -r
cat /proc/version
cat /tmp/q10/state
grep -E 'UBI_IOCDET|Q10_.*FAILED|FACTORY_READY|DATA_UNCHANGED' /tmp/q10/autostart.log | tail -8
[ -r /proc/q10_ppe_status ] || { echo 'Q10 PPE lab driver not present'; exit 1; }
cat /proc/q10_ppe_status
for i in /sys/class/udc/*/current_speed; do [ ! -r "$i" ] || cat "$i"; done
for i in /sys/class/net/usb0 /sys/class/net/ccmni*; do
 [ -r "$i/statistics/rx_bytes" ] || continue
 printf '%s rx_bytes=%s tx_bytes=%s\n' "$(basename "$i")" "$(cat "$i/statistics/rx_bytes")" "$(cat "$i/statistics/tx_bytes")"
done
echo "flow_offloading=$(uci -q get 'firewall.@defaults[0].flow_offloading')"
dmesg | grep -Ei 'Q10 PPE|Q10 MED|MEDMCU.*(ready|fail|error|Init_End|TABLE_ADDR)|emimpu.*(fail|probed)|q10-ppe-lab|assign PIT_NAT memory fail' | tail -30
