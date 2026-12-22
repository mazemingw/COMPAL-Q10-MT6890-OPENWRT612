#!/bin/sh
# Read-only regression snapshot for the P20 software and PPE test images.
# No AT writes, identifiers, route changes, service restarts or control writes.
set -eu
md=$(sed -n 's/^md1:\([0-9]*\).*/\1/p' /sys/kernel/ccci/boot)
echo "kernel=$(uname -v | cut -d' ' -f1) uptime=$(cut -d. -f1 /proc/uptime) md=${md:-unknown}"
for iface in cellular cellular6; do
 state=$(ifstatus "$iface" 2>/dev/null || echo '{}')
 up=$(printf '%s' "$state" | jsonfilter -e '@.up' || :)
 dev=$(printf '%s' "$state" | jsonfilter -e '@.l3_device' || :)
 echo "$iface up=${up:-unknown} dev=${dev:-unknown}"
 if [ "$iface" = cellular ];then wan=$dev;online=$up;fi
done
if [ -x /usr/libexec/q10-flow ];then /usr/libexec/q10-flow;fi
if [ -r /proc/q10_ppe_status ] && [ "$md" = 4 ];then
 awk '{for(i=1;i<=NF;i++)if($i~/^(stage|errno|med_ready|binding_enabled|profile|usb_bound|wifi_bound|usb_queued|wifi_queued|peer_fail|udp_gaps|tcp_rebound|retry_sw|tcp_stalls|edma_drop|ct_synced)=-?[0-9]+$/)printf "%s ",$i} END{print ""}' /proc/q10_ppe_status
else
 echo "PPE status unavailable"
fi
for dev in ccmni2 br-lan; do
 printf '%s' "$dev"
 for k in rx_packets tx_packets rx_dropped tx_dropped rx_errors tx_errors; do
  file=/sys/class/net/$dev/statistics/$k
  if [ -r "$file" ];then printf ' %s=%s' "$k" "$(cat "$file")";fi
 done
 printf '\n'
done
if [ "$md" != 4 ] || ! pidof ccci_fsd >/dev/null || ! pidof ccci_mdinit >/dev/null;then
 echo "BLOCKED modem or file service not ready"
 exit 2
fi
if [ "$online" != true ] || [ "$wan" != ccmni2 ];then
 echo "BLOCKED cellular IPv4 not ready"
 exit 3
fi
echo "READY for a forwarding probe"
