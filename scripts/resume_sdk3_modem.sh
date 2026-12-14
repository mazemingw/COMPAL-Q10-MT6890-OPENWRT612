#!/bin/sh
set -eu
exec >/tmp/q10/sdk3-modem-recovery.log 2>&1
set -- /sys/bus/spmi/devices/*/q10_rf/status
[ "$#" = 1 ] && [ -f "$1" ]
echo 1 >"${1%status}apply"
q10-modem-ram-start
R=/tmp/q10-cell/root
if ! pidof mtk_netagent >/dev/null;then setsid chroot "$R" /usr/bin/mtk_netagent </dev/null >/tmp/q10-mtk_netagent.log 2>&1 & fi
if ! pidof crid >/dev/null;then setsid chroot "$R" /usr/bin/crid </dev/null >/tmp/q10-crid.log 2>&1 & fi
echo modem-ready >/tmp/q10/state
q10-control restore </dev/null || logger -t q10 'Saved radio control could not be restored'
ifdown cellular
sleep 2
ifup cellular
echo Q10_MODEM_RECOVERY_STARTED
