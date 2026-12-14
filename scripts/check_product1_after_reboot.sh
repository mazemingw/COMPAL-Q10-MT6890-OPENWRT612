#!/bin/sh
set -eu
uptime
for name in usb lan cellular cellular6;do
 [ "$(ifstatus "$name" | jsonfilter -e '@.up')" = true ]
 echo "$name: UP"
done
iw dev uap0 info
iw dev muap0 info
cat /sys/kernel/ccci/boot
cat /sys/bus/platform/devices/q10_cpu_clock/pll_hz
ping -c 1 -W 3 1.1.1.1
ping6 -c 1 -W 4 2606:4700:4700::1111
test ! -e /www/luci-static/resources/view/status/include/11_upgrades.js
test ! -e /usr/share/luci/menu.d/luci-app-attendedsysupgrade.json
echo Q10_FIX1_REBOOT_AUTOSTART_PASS
