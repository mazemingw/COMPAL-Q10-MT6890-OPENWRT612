#!/bin/sh
set -eu
umask 022
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ]
[ "$(uname -r)" = 6.12.118-q10-openwrt-product2 ]
[ "$(cat /sys/class/mtd/mtd43/name)" = rootfs_a ]
[ "$(cat /sys/class/mtd/mtd43/size)" = 501219328 ]
[ -f /lib/q10/q10-cell-common.tar.gz ] && [ ! -f /lib/q10/q10-cell-private.tar.gz ] || { echo NEED_P13_MODEM_FIX_FIRST;exit 1; }
[ -x /usr/bin/apk ]
sha256sum -c SHA256SUMS >/dev/null
if [ "$(cat /etc/q10/features-version 2>/dev/null || true)" = P14 ]; then echo Q10_P14_ALREADY_INSTALLED;exit 0;fi
(cd / && sha256sum -c /tmp/Q10-features/log-base) || { echo UNSUPPORTED_LUCI_BASE;exit 1; }
[ ! -e /etc/config/ttyd ] || { echo EXISTING_TTYD_CONFIG_PRESERVED;exit 1; }
[ "$(df -k / | awk 'END{print $4}')" -gt 14336 ] || { echo LOW_FLASH_SPACE;exit 1; }
for feed in base packages luci;do
 echo "$PWD/repo/$feed/packages.adb"
done >repositories
old_ddns=0
[ ! -f /etc/config/ddns ] || old_ddns=1
apk --no-network --repositories-file "$PWD/repositories" add --no-scripts luci-app-ddns luci-i18n-ddns-zh-cn ddns-scripts-services ddns-scripts-cloudflare ddns-scripts-aliyun ddns-scripts-dnspod ddns-scripts-dnspod-v3 ddns-scripts-huaweicloud luci-app-ttyd luci-i18n-ttyd-zh-cn
for f in $(find files -type f);do
 dst=/${f#files/}
 case "$dst" in
 /etc/config/ddns) if [ "$old_ddns" = 1 ];then continue;fi;;
 /etc/q10/features-version) continue;;
 esac
 mkdir -p "$(dirname "$dst")"
 cp -p "$f" "$dst.q10new"
 mv -f "$dst.q10new" "$dst"
done
/etc/init.d/ddns enable
rm -f /tmp/luci-indexcache /tmp/luci-indexcache.* /tmp/luci-modulecache/*.gz
cp files/etc/q10/features-version /etc/q10/features-version
sync
echo Q10_P14_OK_REBOOT_REQUIRED
