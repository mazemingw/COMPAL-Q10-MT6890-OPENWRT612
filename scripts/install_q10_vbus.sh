#!/bin/sh
# CAT Q10, PRODUCT8 OTG kernel and verified original module. No reload or reboot.
set -eu
cd /lib/q10
old=9e0f46a52c0d4e9e4f5028998f84d98af5408d626823e5adca388e7fa90d636f
new=c19aa22c1e53e338dc384eb882a75c3c516572a7a56d89e840640ec45c5c8e6e
backup=/etc/q10/backup-mtu3-20261215
[ "$(uname -r)" = 6.12.118-q10-openwrt-product2 ]
[ "$(tr -d '\000' </proc/device-tree/usb@11201000/dr_mode)" = otg ]
[ "$(readlink -f /lib/modules/$(uname -r)/mtu3.ko)" = /lib/q10/mtu3.ko ]
[ ! -e /etc/q10/usb2-recovery ]
[ -f mtu3.ko ] && [ ! -L mtu3.ko ] || exit 1
sha256sum -c SHA256SUMS >/dev/null
echo "$old  mtu3.ko" | sha256sum -c -
echo "$new  /tmp/q10-vbus/mtu3.ko" | sha256sum -c -
[ "$(grep -c '  mtu3\.ko$' SHA256SUMS)" = 1 ]
mkdir -m 700 "$backup"
cp -p mtu3.ko SHA256SUMS "$backup/"
echo "$old  $backup/mtu3.ko" | sha256sum -c -
sync
rollback(){
 trap - EXIT INT TERM
 cp -p "$backup/mtu3.ko" .mtu3-rollback && mv -f .mtu3-rollback mtu3.ko
 cp -p "$backup/SHA256SUMS" .sums-rollback && mv -f .sums-rollback SHA256SUMS
 sync
 echo Q10_ROLLED_BACK
 exit 1
}
trap rollback EXIT INT TERM
cp /tmp/q10-vbus/mtu3.ko .mtu3-vbus
chmod 644 .mtu3-vbus
echo "$new  .mtu3-vbus" | sha256sum -c -
sed "s/^$old  mtu3\.ko$/$new  mtu3.ko/" SHA256SUMS >.sums-vbus
grep -q "^$new  mtu3\.ko$" .sums-vbus
mv -f .mtu3-vbus mtu3.ko
mv -f .sums-vbus SHA256SUMS
sync
sha256sum -c SHA256SUMS
trap - EXIT INT TERM
echo Q10_VBUS_SAVED
cat /sys/class/udc/*/state /sys/class/udc/*/current_speed
