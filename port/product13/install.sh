#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ]
grep -q ' / ubifs ' /proc/mounts
[ -x /usr/sbin/q10-modem-ram-start ]
[ -x /usr/sbin/q10-autostart ]
sha256sum -c CHECKSUMS
if [ -f /lib/q10/q10-cell-private.tar.gz ]; then
 grep -q 'q10-cell-private.tar.gz' /usr/sbin/q10-autostart || grep -q 'q10-provision' /usr/sbin/q10-autostart || exit 1
elif [ ! -f /lib/q10/q10-cell-common.tar.gz ]; then
 echo Q10_UNSUPPORTED_VERSION; exit 1
fi
probe=$(mktemp -d /tmp/q10-read.XXXXXX)
cleanup() {
 case "$probe" in /tmp/q10-read.??????)
 if ! grep -Fq " $probe/" /proc/mounts; then rm -rf "$probe"; fi;;
 esac
}
trap cleanup EXIT
echo Q10_READ_ONLY_PREFLIGHT
sh files/usr/sbin/q10-provision --preflight "$probe" || { echo Q10_PREFLIGHT_FAILED_NO_INSTALL; exit 1; }
put() {
 cp "files/$1" "/$1.p13tmp"
 chmod "$2" "/$1.p13tmp"
 [ "$(sha256sum "files/$1" | cut -d' ' -f1)" = "$(sha256sum "/$1.p13tmp" | cut -d' ' -f1)" ]
 mv -f "/$1.p13tmp" "/$1"
}
put lib/q10/q10-cell-common.tar.gz 600
put usr/sbin/q10-factory-ro 755
put usr/sbin/q10-provision 755
put etc/q10/payload.SHA256SUMS 600
put usr/sbin/q10-autostart 755
(cd / && sha256sum -c etc/q10/payload.SHA256SUMS)
rm -f /lib/q10/q10-cell-private.tar.gz
sync
echo Q10_P13_INSTALLED_REBOOT_REQUIRED
