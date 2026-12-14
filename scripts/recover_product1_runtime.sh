#!/bin/sh
set -eu
mkdir -p /etc/q10/disabled
if [ -f /www/luci-static/resources/view/status/include/11_upgrades.js ];then mv /www/luci-static/resources/view/status/include/11_upgrades.js /etc/q10/disabled/asu-status.js;fi
if [ -f /usr/share/luci/menu.d/luci-app-attendedsysupgrade.json ];then mv /usr/share/luci/menu.d/luci-app-attendedsysupgrade.json /etc/q10/disabled/asu-menu.json;fi
uci set attendedsysupgrade.client.login_check_for_upgrades=0
uci set attendedsysupgrade.client.auto_search=0
uci commit attendedsysupgrade
case "$(cat /sys/kernel/ccci/boot | cut -c5)" in
 0)
  q10-modem-pmic-probe
  set -- /sys/bus/spmi/devices/*/q10_rf/status
  [ "$#" = 1 ];echo 1 >"${1%status}apply"
  q10-modem-ram-start
  ;;
 4) :;;
 *) echo Unexpected_modem_state;exit 1;;
esac
R=/tmp/q10-cell/root
pidof mtk_netagent >/dev/null || setsid chroot "$R" /usr/bin/mtk_netagent </dev/null >/tmp/q10-mtk_netagent.log 2>&1 &
pidof crid >/dev/null || setsid chroot "$R" /usr/bin/crid </dev/null >/tmp/q10-crid.log 2>&1 &
ifup cellular
sleep 8
cat /sys/kernel/ccci/boot
cat /sys/bus/platform/devices/q10_cpu_clock/pll_hz
ifstatus cellular
ifstatus cellular6
