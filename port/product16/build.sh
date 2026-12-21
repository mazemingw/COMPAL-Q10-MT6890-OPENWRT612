#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
src=$PWD/port/product16
dst=$PWD/out/p16
w=$(mktemp -d "$dst/build.XXXXXX")
echo "$w"|tee "$dst/last"
cd "$dst"
mkdir -p "$HOME/.local/share/q10-signing"
chmod 700 "$HOME/.local/share/q10-signing"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
if [ ! -f "$key" ];then (umask 077;openssl genpkey -algorithm ED25519 -out "$key");fi
pub=$(openssl pkey -in "$key" -pubout -outform DER|tail -c32 |od -An -tx1 -v|tr -d " \n")
[ "${#pub}" -eq 64 ]
CGO_ENABLED=0 GOARCH=arm64 go build -trimpath -ldflags="-s -w -X main.pub=$pub" -o q10-image "$src/upgrade.go"
cp -a "$(cat ../p15/last)/root" "$w/root"
bash "$src/modules.sh"
r=$w/root
python3 "$src/apply.py" "$r"
for f in "$r"/usr/sbin/q10-sim-watch "$r"/usr/libexec/q10-update "$r"/lib/upgrade/platform.sh "$r"/etc/init.d/q10-terminal "$r"/etc/hotplug.d/dhcp/*q10*;do sh -n "$f";done
(cd "$r/lib/q10";sha256sum -c SHA256SUMS >/dev/null)
qemu-aarch64 "$r/usr/sbin/q10-voice" --selftest
qemu-aarch64 "$r/etc/openclash/core/clash_meta" -v
sh -n "$r/usr/sbin/q10-charge"
cd /home/ma/q10-kernel612
sed -n '/^mkfs.ubifs /,$p' scripts/build_q10_product12.sh |sed 's/p12/p16/g;s/P12/P16/g' >"$w/ubi.sh"
. "$w/ubi.sh"
cd "$dst"
printf 'COMPAL-Q10/v1/44/mt6890/6.12.118-q10-openwrt-nvmex-P16/P16/%s/%s' "$(stat -c %s rootfs-p16.ubi)" "$(sha256sum rootfs-p16.ubi|cut -d' ' -f1)" > "$w/msg"
printf 'Q10S\000\000\000\020' >footer
openssl pkeyutl -sign -inkey "$key" -rawin -in "$w/msg" >>footer
cat rootfs-p16.ubi footer >Q10-P16-LuCI.ubi
qemu-aarch64 ./q10-image offline Q10-P16-LuCI.ubi
tar cf artifacts.tar rootfs-p16.ubi footer
