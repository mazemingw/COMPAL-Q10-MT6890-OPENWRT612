#!/bin/sh
# Read-only interval probe. Run over SSH with sh -s 10 < q10_ppe_delta.sh.
# All counts are device-wide and include unrelated traffic.
set -eu
n=${1:-10}
case "$n" in ''|*[!0-9]*) exit 2;; esac
[ "$n" -ge 1 ] && [ "$n" -le 300 ] || exit 2
[ -r /proc/q10_ppe_status ] || { echo "No PPE diagnostics";exit 1; }
sample(){
 grep -q '^md1:4 ' /sys/kernel/ccci/boot || return 1
 echo "mode=$(cat /tmp/q10-ppe-mode) sec=$(cut -d' ' -f1 /proc/uptime)"
 echo "ccmni_rx_bytes=$(cat /sys/class/net/ccmni2/statistics/rx_bytes)"
 cat /proc/q10_ppe_status
 echo END
}
{ sample && sleep "$n" && sample; } | awk '
BEGIN {
 s=0
 count=split("bind_transitions edma_rx lan_queued edma_drops usb_bound usb_queued wifi_bound wifi_queued ext_bound ext_queued v6_bound v6_queued udp_bound udp_queued flow_stalls soft_drop hard_drop tail_control tail_expired tx_pressure tcp_retry tcp_rebound wait_timeout ccmni_rx_bytes",fields," ")
}
/^END$/ {s++;next}
{
 for (i=1;i<=NF;i++){
  split($i,x,"=")
  if(x[1]=="mode" || x[2]~/^[0-9.]+$/) val[s,x[1]]=x[2]
 }
}
END{
 if(s!=2 || val[1,"sec"]<=val[0,"sec"]) {print "Incomplete sample";exit 1}
 if ((0,"ppe_ip_bytes") in val) {
  count2=split("ppe_ip_bytes usb_ip_bytes wifi_ip_bytes ext_ip_bytes udp_ip_bytes v6_ip_bytes ct_ip_bytes tail_ack_ok tail_data_ok tail_extended tail_ack_expired tail_data_expired repeat_seq repeat_ack probe_state probe_policy probe_tuple bind_no_wait bind_changed bind_recheck",extra," ")
  for(i=1;i<=count2;i++) fields[++count]=extra[i]
 }
 for(i=1;i<=count;i++){
  k=fields[i]
  if(!((0,k) in val) || !((1,k) in val) || val[1,k]+0 < val[0,k]+0) {print "Counter missing or reset:",k;exit 1}
  delta[k]=val[1,k]-val[0,k]
 }
 printf "mode=%s->%s paused=%s->%s elapsed=%.2fs\n",val[0,"mode"],val[1,"mode"],val[0,"paused"],val[1,"paused"],val[1,"sec"]-val[0,"sec"]
 for (i=1;i<=count;i++) printf "%s=%.0f%s",fields[i],delta[fields[i]],(i%4 && i<count?" ":"\n")
 if("ppe_ip_bytes" in delta) {
  secs=val[1,"sec"]-val[0,"sec"]
  printf "PPE IP Mbps %.2f (USB %.2f WiFi %.2f Ethernet %.2f) ccmni2 total Mbps %.2f\n",delta["ppe_ip_bytes"]*8e-6/secs,delta["usb_ip_bytes"]*8e-6/secs,delta["wifi_ip_bytes"]*8e-6/secs,delta["ext_ip_bytes"]*8e-6/secs,delta["ccmni_rx_bytes"]*8e-6/secs
 }
 if(delta["hard_drop"] || delta["flow_stalls"]) print "Review faults/stalls"
 else if(delta["lan_queued"]) print "EDMA forwarded packets during the interval"
 else print "No EDMA forwarding observed during the interval"
}'
