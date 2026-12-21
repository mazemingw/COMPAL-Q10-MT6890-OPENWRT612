#!/bin/sh
set -eu
umask 077
grep -q ' /tmp tmpfs ' /proc/mounts
[ "$(uname -r)" = 6.12.118-q10-openwrt-product2 ]
base=/
dest=/tmp
if [ "$#" -eq 2 ] && [ "$1" = --preflight ]; then
 base=$PWD/files
 dest=$2
fi
cd "$dest"
[ ! -e q10-cell ] && [ ! -L q10-cell ] || exit 1
(cd "$base" && sha256sum -c etc/q10/payload.SHA256SUMS)
tar -xzf "$base/lib/q10/q10-cell-common.tar.gz"
cd q10-cell
chmod 700 .
sha256sum -c SHA256SUMS >/dev/null
"$base/usr/sbin/q10-factory-ro"
n=root/mnt/vendor/nvdata/md/NVRAM
[ -s "$n/INFO_FILE" ] && [ -d "$n/CALIBRAT" ] && [ -d "$n/NVD_IMEI" ] || {
 echo Q10_LOCAL_NVDATA_INCOMPLETE; exit 1
}
# Never follow links in the factory tree.
find root/mnt/vendor -type l >links
[ ! -s links ] || { echo Q10_UNSUPPORTED_VENDOR_LINKS; exit 1; }
: >PROTECTED.SHA256SUMS
for sub in CALIBRAT NVD_IMEI; do
 find "$n/$sub" -type f >list
 [ -s list ] || { echo Q10_EMPTY_PROTECTED_DIRECTORY; exit 1; }
 while IFS= read -r file; do
  sha256sum "$file" >>PROTECTED.SHA256SUMS
 done <list
done
sha256sum -c PROTECTED.SHA256SUMS >/dev/null
rm -f list links
echo Q10_LOCAL_FACTORY_READY
