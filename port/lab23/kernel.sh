#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
o=$PWD/out/lab23
b=$(cat out/lab22/tree)
echo "2e5924e5fbde9207c33a51ff8dd6510ad35fa2097fd7651f79d4e3a6ef04b29b  $b/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "$o/q10-lab23.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(cat "$o/tree")
[[ "$k" == $o/q10-lab23.?????? ]]
sed -i 's/lab=22 /lab=23 /g;s/PPE Lab22/PPE Lab23/g' "$k/drivers/net/q10ppe/"{q10-init.inc,selftest.inc}
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab23 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab23
src=$PWD/port/lab23
echo "c92a4d268e310124265fe4d3f469042a4d02c35f488fa155ffe8c745cbba051a  port/sdk3/q10_i2c_sdk.c" |sha256sum -c -
echo "1c92864dfb4c563632fc5363a092ed6dad32a4e80be576561fdb6b367b58230f  $b/drivers/i2c/busses/i2c-mt65xx.c"|sha256sum -c -
# Same driver identity; adopt SDK APDMA sync and MT6890 completion IRQ routing.
sed 's/"q10-i2c-sdk"/"i2c-mt65xx"/' port/sdk3/q10_i2c_sdk.c >"$k/drivers/i2c/busses/i2c-mt65xx.c"
t=$k/drivers/q10
mkdir -p "$t"
cp "$src"/{q10_impe_clock,q10_sgm7220,q10_power,adc,charge,fast,limits,otg,policy,reference}.c "$src"/batadc.h "$t"
echo 'obj-y += q10_impe_clock.o q10_sgm7220.o q10_power.o' >"$t/Makefile"
cp "$b/drivers/Kconfig" "$k/drivers/Kconfig"
cat >>"$k/drivers/Kconfig" <<'EOF'

config Q10_RT9467
 bool "Compal Q10 early RT9467 and SGM7220"
 depends on I2C_MT65XX=y && EXTCON_USB_GPIO=y && USB_ROLE_SWITCH=y && POWER_SUPPLY=y && SPMI=y && OF
EOF
cp "$b/drivers/Makefile" "$k/drivers/Makefile"
echo 'obj-$(CONFIG_Q10_RT9467) += q10/' >>"$k/drivers/Makefile"
sh -n "$src/init"
sed "s|^file /init .*|file /init $src/init 755 0 0|" out/p20/initramfs.list >"$o/initramfs.list"
"$k/scripts/config" --file "$k/.config" -e Q10_RT9467 --set-str INITRAMFS_SOURCE "$o/initramfs.list"
make -s -C "$k" olddefconfig
grep -qx 'CONFIG_Q10_RT9467=y' "$k/.config"
diff -B <(grep -v '^CONFIG_INITRAMFS_SOURCE=' "$b/.config") <(grep -vE '^CONFIG_(Q10_RT9467|INITRAMFS_SOURCE)=' "$k/.config")
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -15 "$o/kernel.log";exit 1; }
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/lab22/p20-fdt.dtb "$o/p20-fdt.dtb"
dt="$o/p20-fdt.dtb"
cc=/i2c@11c44000/typec@47
fdtput -c "$dt" "$cc"
fdtput -t s "$dt" "$cc" compatible compal,q10-sgm7220
fdtput -t x "$dt" "$cc" reg 47
grep 'drivers/q10/' "$k/modules.builtin" >"$o/builtin.log"
for driver in q10_impe_clock q10_sgm7220 q10_power;do grep -q "/$driver.ko$" "$o/builtin.log";done
aarch64-linux-gnu-nm -n "$k/vmlinux" |grep -E 'q10_power_driver|q10_impe_init|__initcall.*q10_sgm7220| ref_work$|mtk_i2c_driver_init' >>"$o/builtin.log"
grep -qa 'Lab23 built-in RT9467' "$o/Image"
grep -qa 'bc12-recover' "$o/Image"
grep -qa '#Lab23 SMP' "$o/Image"
grep -qa 'lab=23 ' "$o/Image"
Q10_KERNEL_OUTPUT=out/lab23 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -10 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
