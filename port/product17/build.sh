#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
src=$PWD/port/product17
dst=$PWD/out/p17
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w"|tee "$dst/last"
cp -a "$(cat out/p16/last)/root" "$w/root"
r=$w/root
mkdir "$w/drv"
cp "$src"/*.c "$w/drv/"
echo 'obj-m := q10_power.o' >"$w/drv/Makefile"
make -s -C build/p16-linux-6.12.118 M="$w/drv" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp "$w/drv/q10_power.ko" "$dst/"
test "$(modinfo -F vermagic "$dst/q10_power.ko")" = "6.12.118-q10-openwrt-nvmex-P16 SMP mod_unload aarch64"
cd "$dst"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
pub=$(openssl pkey -in "$key" -pubout -outform DER|tail -c32 |od -An -tx1 -v|tr -d " \n")
[ "${#pub}" -eq 64 ]
export GOROOT=/home/ma/q10-kernel612/out/p14/gotools/usr/lib/go-1.22
export PATH="$GOROOT/bin:$PATH"
CGO_ENABLED=0 GOARCH=arm64 go build -trimpath -ldflags="-s -w -X main.pub=$pub" -o q10-image "$src/upgrade.go"
mkdir "$r/www/luci-static/resources/air6"
tar xzf air6.tar.gz -C "$r/www/luci-static/resources/air6"
python3 "$src/apply.py" "$r"
for f in "$r"/{usr/sbin/q10-charge,usr/sbin/q10-sim-watch,usr/sbin/q10-sim-diag,lib/netifd/proto/q10cell.sh,usr/libexec/rpcd/q10,etc/init.d/q10-services};do sh -n "$f";done
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
cd /home/ma/q10-kernel612
sed -n '/^mkfs.ubifs /,$p' scripts/build_q10_product12.sh |sed 's/p12/p17/g;s/P12/P17/g' >"$w/ubi.sh"
. "$w/ubi.sh"
cd "$dst"
printf 'COMPAL-Q10/v1/44/mt6890/6.12.118-q10-openwrt-nvmex-P16/P17/%s/%s' "$(stat -c %s rootfs-p17.ubi)" "$(sha256sum rootfs-p17.ubi|cut -d' ' -f1)" > "$w/msg"
printf 'Q10S\000\000\000\021' >footer
openssl pkeyutl -sign -inkey "$key" -rawin -in "$w/msg" >>footer
cat rootfs-p17.ubi footer >Q10-P17-LuCI.ubi
qemu-aarch64 ../p16/q10-image offline Q10-P17-LuCI.ubi
qemu-aarch64 ./q10-image offline Q10-P17-LuCI.ubi
tar cf artifacts.tar rootfs-p17.ubi footer
