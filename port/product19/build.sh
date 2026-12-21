#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
src=$PWD/port/product19
dst=$PWD/out/p19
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
python3 "$src/apply.py" "$r"
for f in "$r"/{usr/libexec/q10-update,usr/sbin/q10-charge,usr/sbin/q10-md-check,usr/sbin/q10-usb-peer,usr/sbin/q10-host-lan,usr/sbin/q10-sim-watch,usr/sbin/q10-sim-diag,lib/netifd/proto/q10cell.sh,usr/libexec/rpcd/q10,etc/init.d/q10-services};do sh -n "$f";done
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
cd /home/ma/q10-kernel612
sed -n '/^mkfs.ubifs /,$p' scripts/build_q10_product12.sh |sed 's/p12/p19/g;s/P12/P19/g' >"$w/ubi.sh"
. "$w/ubi.sh"
cd "$dst"
printf 'COMPAL-Q10/v1/44/mt6890/6.12.118-q10-openwrt-nvmex-P19/P19/%s/%s' "$(stat -c %s rootfs-p19.ubi)" "$(sha256sum rootfs-p19.ubi|cut -d' ' -f1)" > "$w/msg"
printf 'Q10S\000\000\000\023' >footer
openssl pkeyutl -sign -inkey "$key" -rawin -in "$w/msg" >>footer
cat rootfs-p19.ubi footer >Q10-P19-LuCI.ubi
if qemu-aarch64 ../p18/q10-image offline Q10-P19-LuCI.ubi;then echo old_version_accepted;exit 1;fi
echo P18_REJECTS_P19_OK
qemu-aarch64 ./q10-image offline Q10-P19-LuCI.ubi
tar cf artifacts.tar rootfs-p19.ubi footer
