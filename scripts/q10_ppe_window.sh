#!/bin/sh
# Temporary procd-controlled Lab42P/Lab43/Lab44 test. No commit and no firewall reload.
set -eu
umask 077
lock=/tmp/q10-lab42p-window
case "${1:-}" in
 stop) [ -d "$lock" ] && touch "$lock/stop"; exit 0;;
 start) ;;
 *) exit 2;;
esac
[ "$(cat /tmp/q10-ppe-mode)" = disabled ]
[ -z "$(uci changes firewall)" ]
! uci -q get firewall.q10ppe >/dev/null || exit 1
[ "$(uci -q get 'firewall.@defaults[0].flow_offloading')" = 1 ]
[ "$(uci -q get 'firewall.@defaults[0].flow_offloading_hw')" = 0 ]
[ "$(uci -q get openclash.config.enable)" != 1 ]
grep -q '^md1:4 ' /sys/kernel/ccci/boot
pidof q10-ppe-control >/dev/null
pidof ccci_fsd >/dev/null
[ ! -e /tmp/q10/md-exception ] && [ ! -e /etc/q10/md-reboot.used ] || exit 1
grep -Eq 'lab=(42|43|44) ' /proc/q10_ppe_status
mkdir "$lock"
setsid sh -c '
 set -eu
 lock=/tmp/q10-lab42p-window
 cleanup(){
  if [ "$(uci -q get firewall.q10ppe)" = q10_ppe ] && [ "$(uci -q get firewall.q10ppe.enabled)" = 1 ];then
   uci -q revert firewall.q10ppe || logger -t q10-window "check uncommitted PPE settings"
  fi
  rm -f "$lock/stop"
  rmdir "$lock"
 }
 trap cleanup EXIT
 trap "exit 1" INT TERM HUP
 uci -q batch <<EOF
set firewall.q10ppe=q10_ppe
set firewall.q10ppe.enabled=1
EOF
 i=0
 while [ "$i" -lt 300 ] && [ ! -e "$lock/stop" ];do
  grep -q "^md1:4 " /sys/kernel/ccci/boot || break
  case "$(cat /tmp/q10-ppe-mode)" in driver|modem|crash|stalled) break;; esac
  sleep 2
  i=$((i+2))
 done
' </dev/null >/dev/null 2>&1 &
