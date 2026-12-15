#!/bin/sh
set -eu
cd /tmp/q11
sha256sum -c overlay.sha256 >/dev/null
backup=/etc/q10/p11-backup
mkdir -p "$backup"
chmod 700 "$backup"
if [ ! -e "$backup/original.tar" ];then
 (cd /; for p in $(awk '{print $2}' /tmp/q11/overlay.sha256) lib/q10/SHA256SUMS;do if [ -f "$p" ];then echo "$p";fi;done > /tmp/q11/existing; tar cf "$backup/original.tar" -T /tmp/q11/existing)
fi
for p in $(awk '{print $2}' overlay.sha256);do cp -p "$p" "/$p.p11"; mv -f "/$p.p11" "/$p";done
cd /lib/q10
sha256sum *.ko >SHA256SUMS.p11
mv SHA256SUMS.p11 SHA256SUMS
sha256sum -c SHA256SUMS >/dev/null
cd /
sha256sum -c /tmp/q11/overlay.sha256
sync
/etc/init.d/rpcd reload
sleep 2
ubus -v list q10 | grep -E 'voice|answer'
ubus call q10 power
ubus call q10 phone
cat /sys/class/udc/*/current_speed
