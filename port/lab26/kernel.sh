#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
o=$PWD/out/lab26
b=$(cat out/lab25/tree)
echo "2817133ca51e5cce77d11ad8eb683b3bff9677dd995c95a2c7959dd9194cdb5d  $b/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "/dev/shm/q10-lab26.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(cat "$o/tree")
[[ "$k" == /dev/shm/q10-lab26.?????? ]]
cp ci/linux/drivers/net/q10ppe/q10-edma.inc "$k/drivers/net/q10ppe/"
sed -i 's/lab=25 /lab=26 /g;s/PPE Lab25/PPE Lab26/g' "$k/drivers/net/q10ppe/"{q10-init.inc,selftest.inc}
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab26 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab26
src=$PWD/port/lab26
t=$k/drivers/q10
cp "$src"/{q10_impe_clock,q10_sgm7220,q10_power,adc,charge,fast,limits,otg,policy,reference,q10_vusb,q10_usb_switch,q10_usb_guard}.c "$src"/{batadc,usb-board}.h "$t"
echo 'obj-y += q10_impe_clock.o q10_sgm7220.o q10_power.o q10_usb_guard.o q10_vusb.o q10_usb_switch.o' >"$t/Makefile"
# Lab23's loaded TPHY machine code matches this built-in provider byte for byte.
echo "6e8debb9696016afd60324b710c4456da984de93821c36587ba827368b35d58d  $k/drivers/phy/mediatek/phy-mtk-tphy.c"|sha256sum -c -
u=$k/drivers/usb/mtu3
cp out/lab9/mtu3.TpylFp/{mtu3_*.c,*.h,Makefile} "$u/"
(cd "$u";python3 "$src/mtu3.py")
sed 's/late_initcall_sync(xhci_mtk_init);/module_init(xhci_mtk_init);/' "$b/drivers/usb/host/xhci-mtk.c" >"$k/drivers/usb/host/xhci-mtk.c"
sh -n "$src/init"
sed "s|^file /init .*|file /init $src/init 755 0 0|" out/p20/initramfs.list >"$o/initramfs.list"
"$k/scripts/config" --file "$k/.config" -e Q10_RT9467 -e USB_MTU3 -e USB_XHCI_MTK -e SPMI_MTK_PMIF -e PHY_MTK_TPHY --set-str INITRAMFS_SOURCE "$o/initramfs.list"
make -s -C "$k" olddefconfig
grep -qx 'CONFIG_Q10_RT9467=y' "$k/.config"
for n in Q10_RT9467 USB_MTU3 USB_MTU3_DUAL_ROLE USB_XHCI_MTK SPMI_MTK_PMIF PHY_MTK_TPHY;do grep -qx "CONFIG_$n=y" "$k/.config";done
skip='^CONFIG_(USB_MTU3|USB_XHCI_MTK|SPMI_MTK_PMIF|INITRAMFS_SOURCE)='
diff -B <(grep -vE "$skip" "$b/.config") <(grep -vE "$skip" "$k/.config")
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -15 "$o/kernel.log";exit 1; }
aarch64-linux-gnu-objdump -d --disassemble=qpoll_rx "$k/vmlinux" > "$o/qpoll_rx.asm"
test "$(grep -c 'bl.*<__dev_queue_xmit>' "$o/qpoll_rx.asm")" = 1
echo 'EDMA ARM64 single TX OK'
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/lab25/p20-fdt.dtb "$o/p20-fdt.dtb"
grep -E 'drivers/q10/|/(mtu3|phy-mtk-tphy|spmi-mtk-pmif|xhci-mtk-hcd)\.ko$' "$k/modules.builtin" >"$o/builtin.log"
for driver in mtu3 phy-mtk-tphy spmi-mtk-pmif xhci-mtk-hcd q10_usb_guard q10_vusb q10_usb_switch q10_impe_clock q10_sgm7220 q10_power;do grep -q "/$driver.ko$" "$o/builtin.log";done
aarch64-linux-gnu-nm -n "$k/vmlinux" |grep -E 'q10_power_driver|q10_impe_init|__initcall.*q10_sgm7220| ref_work$|mtk_i2c_driver_init|__initcall.*(q10_mtu3_init|mtk_tphy_driver_init|mtk_spmi_driver_init|xhci_mtk_init)' >>"$o/builtin.log"
grep -qa 'Lab26 built-in RT9467' "$o/Image"
grep -qa 'Lab26 built-in MTU3 ready' "$o/Image"
grep -qa 'bc12-recover' "$o/Image"
grep -qa '#Lab26 SMP' "$o/Image"
grep -qa 'lab=26 ' "$o/Image"
Q10_KERNEL_OUTPUT=out/lab26 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -10 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
