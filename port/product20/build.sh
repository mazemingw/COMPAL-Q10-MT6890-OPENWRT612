#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
src=$PWD/port/product20
dst=$PWD/out/p20
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w"|tee "$dst/last"
cp -a "$(cat out/p18/last)/root" "$w/root"
r=$w/root
k=$(cat "$dst/tree")
wdrv=$w/drv
mkdir "$wdrv"
cp "$src"/{q10_power.c,policy.c,charge.c,batadc.h} "$wdrv"/
echo 'obj-m := q10_power.o' > "$wdrv/Makefile"
make -s -C "$k" M="$wdrv" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp "$wdrv/q10_power.ko" "$dst/modules/"
python3 "$src/policy-test.py"
cd "$dst"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
pub=$(openssl pkey -in "$key" -pubout -outform DER|tail -c32 |od -An -tx1 -v|tr -d " \n")
[ "${#pub}" -eq 64 ]
export GOROOT=/home/ma/q10-kernel612/out/p14/gotools/usr/lib/go-1.22
export PATH="$GOROOT/bin:$PATH"
CGO_ENABLED=0 GOARCH=arm64 go build -trimpath -ldflags="-s -w -X main.pub=$pub" -o q10-image "$src/upgrade.go"
sq=../p12/sq/sqlite-amalgamation-3550000
if [ ! -f sqlite3.o ] || [ "$sq/sqlite3.c" -nt sqlite3.o ];then
 aarch64-linux-gnu-gcc -Os -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_THREADSAFE=0 -DSQLITE_OMIT_DEPRECATED -c "$sq/sqlite3.c" -o sqlite3.o
fi
aarch64-linux-gnu-gcc -Os -static -s -Wall -Wextra -Werror -I"$sq" "$src/identity.c" sqlite3.o -lm -o q10-identity
python3 "$src/apply.py" "$r"
for f in "$r"/{usr/libexec/q10-update,usr/sbin/q10-charge,usr/sbin/q10-md-check,usr/sbin/q10-usb-peer,usr/sbin/q10-host-lan,usr/sbin/q10-sim-watch,usr/sbin/q10-sim-diag,lib/netifd/proto/q10cell.sh,usr/libexec/rpcd/q10,etc/init.d/q10-services};do sh -n "$f";done
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
cd /home/ma/q10-kernel612
sed -n '/^mkfs.ubifs /,$p' scripts/build_q10_product12.sh |sed 's/p12/p20/g;s/P12/P20/g' >"$w/ubi.sh"
. "$w/ubi.sh"
cd "$dst"
printf 'COMPAL-Q10/v1/44/mt6890/6.12.118-q10-openwrt-nvmex-P20/P20/%s/%s' "$(stat -c %s rootfs-p20.ubi)" "$(sha256sum rootfs-p20.ubi|cut -d' ' -f1)" > "$w/msg"
printf 'Q10S\000\000\000\024' >footer
openssl pkeyutl -sign -inkey "$key" -rawin -in "$w/msg" >>footer
cat rootfs-p20.ubi footer >Q10-P20-LuCI.ubi
if qemu-aarch64 ../p19/q10-image offline Q10-P20-LuCI.ubi;then echo old_version_accepted;exit 1;fi
echo P19_REJECTS_P20_OK
qemu-aarch64 ./q10-image offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi | cut -d' ' -f1 >verified.sha256
tar cf artifacts.tar rootfs-p20.ubi footer
