#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
R=$PWD;K=$R/build/product2/linux-6.12.118;O=$R/out/product2-kernel;N=$R/build/product2/nxp-mwifiex
mkdir -p build/product2 "$O"
if [ ! -f "$K/Makefile" ];then cp -a --reflink=auto build/product1/linux-6.12.118 "$K";fi
if [ ! -f "$N/Makefile" ];then cp -a reference/nxp-mwifiex "$N";fi
if [ ! -d build/product2/nandx ];then cp -a build/product1/nandx build/product2/nandx;fi
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
"$K/scripts/config" --file "$K/.config" --set-str LOCALVERSION '-q10-openwrt-product2' --set-str INITRAMFS_SOURCE ''
for feature in I2C I2C_MT65XX THERMAL THERMAL_OF POWER_SUPPLY TUN BRIDGE_VLAN_FILTERING;do "$K/scripts/config" --file "$K/.config" --enable "$feature";done
make -C "$K" olddefconfig
python3 scripts/prepare_nxp_compat.py "$N" "$K" "$O"
python3 scripts/prepare_product2_kernel.py "$K"
cp port/mt6890-q10-product2.dts "$K/arch/arm64/boot/dts/mediatek/"
grep -q mt6890-q10-product2.dtb "$K/arch/arm64/boot/dts/mediatek/Makefile" || printf '\ndtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10-product2.dtb\n' >>"$K/arch/arm64/boot/dts/mediatek/Makefile"
make -C "$K" -j8 vmlinux modules mediatek/mt6890-q10-product2.dtb
for dir in build/product2/nandx port/usb-guard port/rf-pmic port/product1 port/product2;do make -C "$K" -j8 M="$R/$dir" modules;done
mapfile -t args <out/openwrt-store1/driver-make.args
extra=$(cat "$O/cfg80211-extra.arg")
make -C "$K" -j8 M="$N" PWD="$N" KERNELDIR="$K" "$extra" "${args[@]}" modules
cp build/product2/nandx/q10*p*.ko build/product2/nandx/q10_nandx_repartition1.ko port/usb-guard/q10_usb_guard.ko port/rf-pmic/q10_rf_pmic.ko port/product1/q10_cpu_clock.ko port/product2/q10_power.ko port/product2/q10_lvts.ko "$N/mlan.ko" "$N/moal.ko" "$O/"
cp "$K/drivers/usb/mtu3/mtu3.ko" "$K/drivers/usb/gadget/udc/dummy_hcd.ko" "$K/drivers/spmi/spmi-mtk-pmif.ko" "$K/drivers/pci/controller/pcie-mediatek-gen3.ko" "$K/drivers/phy/mediatek/phy-mtk-pcie.ko" "$O/"
cp "$K/.config" "$O/config";cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-product2.dtb" "$O/"
make -s -C "$K" kernelrelease >"$O/kernelrelease"
echo Q10_PRODUCT2_KERNEL_MODULES_READY
