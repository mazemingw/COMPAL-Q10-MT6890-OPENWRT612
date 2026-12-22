#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
o=$(realpath "$PWD/out/lab45")
b=$(cat out/lab28/tree)
echo "5370bfee339f5624b54fa3819ecb8d89c2631c1905c2cf4e53999d55cd552c34  $b/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "$o/q10-lab45.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(realpath "$(cat "$o/tree")")
[[ "$k" == $o/q10-lab45.?????? ]]
cp port/lab45/ppe/{q10-edma,egress,q10-init,tail,arbitrate,account}.inc "$k/drivers/net/q10ppe/"
sed -i -E 's/PPE Lab(28|31|32)/PPE Lab45/g' "$k/drivers/net/q10ppe/selftest.inc"
python3 port/lab45/extend.py "$k"
python3 port/lab45/hook.py "$k/net/netfilter/nft_flow_offload.c"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab45 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab45
src=$PWD/port/lab45
python3 "$src/ccmni.py" "$k"
t=$k/drivers/q10
cp "$src"/{q10_impe_clock,q10_sgm7220,q10_power,p16-power,p16-charge,adc,charge,fast,limits,otg,policy,reference,q10_vusb,q10_usb_switch,q10_usb_guard}.c "$src"/{batadc,usb-board,cell50e,soc50e,eta}.h "$t"
echo 'obj-y += q10_impe_clock.o q10_sgm7220.o q10_power.o p16-power.o q10_usb_guard.o q10_vusb.o q10_usb_switch.o' >"$t/Makefile"
# Lab23's loaded TPHY machine code matches this built-in provider byte for byte.
echo "6e8debb9696016afd60324b710c4456da984de93821c36587ba827368b35d58d  $k/drivers/phy/mediatek/phy-mtk-tphy.c"|sha256sum -c -
u=$k/drivers/usb/mtu3
cp out/lab9/mtu3.TpylFp/{mtu3_*.c,*.h,Makefile} "$u/"
(cd "$u";python3 "$src/mtu3.py")
sed 's/late_initcall_sync(xhci_mtk_init);/module_init(xhci_mtk_init);/' "$b/drivers/usb/host/xhci-mtk.c" >"$k/drivers/usb/host/xhci-mtk.c"
sh -n "$src/init"
sed "s|^file /init .*|file /init $src/init 755 0 0|" out/p20/initramfs.list >"$o/initramfs.list"
"$k/scripts/config" --file "$k/.config" -e NET_SCH_CAKE -e NET_SCH_INGRESS -e NET_CLS_MATCHALL -e NET_ACT_MIRRED -e IFB -e CRYPTO_GCM -e CRYPTO_CHACHA20POLY1305 -e CRYPTO_AES_ARM64_CE_BLK -e CRYPTO_GHASH_ARM64_CE -e CRYPTO_SHA2_ARM64_CE -e Q10_RT9467 -e USB_MTU3 -e USB_XHCI_MTK -e SPMI_MTK_PMIF -e PHY_MTK_TPHY --set-str INITRAMFS_SOURCE "$o/initramfs.list"
make -s -C "$k" olddefconfig
grep -qx 'CONFIG_Q10_RT9467=y' "$k/.config"
for n in Q10_RT9467 USB_MTU3 USB_MTU3_DUAL_ROLE USB_XHCI_MTK SPMI_MTK_PMIF PHY_MTK_TPHY;do grep -qx "CONFIG_$n=y" "$k/.config";done
skip='^(# )?CONFIG_(NET_SCH_CAKE[ =]|NET_SCH_INGRESS[ =]|NET_CLS_MATCHALL[ =]|NET_ACT_MIRRED[ =]|IFB[ =]|NET_REDIRECT[ =])|^CONFIG_(USB_MTU3|USB_XHCI_MTK|SPMI_MTK_PMIF|INITRAMFS_SOURCE)='
diff -B <(grep -vE "$skip" "$b/.config" |grep -vE '^(# )?CONFIG_CRYPTO_') <(grep -vE "$skip" "$k/.config"|grep -vE '^(# )?CONFIG_CRYPTO_')
for c in NET_SCH_CAKE NET_SCH_INGRESS NET_CLS_MATCHALL NET_ACT_MIRRED IFB CRYPTO_GCM CRYPTO_CHACHA20POLY1305 CRYPTO_AES_ARM64_CE_BLK CRYPTO_GHASH_ARM64_CE CRYPTO_SHA2_ARM64_CE NFT_TPROXY NFT_SOCKET TUN;do grep -qx "CONFIG_$c=y" "$k/.config";done
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -15 "$o/kernel.log";exit 1; }
aarch64-linux-gnu-objdump -d --disassemble=qpoll_rx "$k/vmlinux" > "$o/qpoll_rx.asm"
if grep -q 'bl.*<qdeliver>' "$o/qpoll_rx.asm";then
 test "$(grep -c 'bl.*<qdeliver>' "$o/qpoll_rx.asm")" = 1
 aarch64-linux-gnu-objdump -d --disassemble=qdeliver "$k/vmlinux" >> "$o/qpoll_rx.asm"
fi
test "$(grep -c 'bl.*<__dev_queue_xmit>' "$o/qpoll_rx.asm")" = 1
echo 'EDMA ARM64 single TX OK'
aarch64-linux-gnu-objdump -dr "$k/drivers/misc/mediatek/ccmni/ccmni.o" > "$o/ccmni.asm"
grep -q 'R_AARCH64_CALL26.*netif_receive_skb_list_internal' "$o/ccmni.asm"
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/lab28/p20-fdt.dtb "$o/p20-fdt.dtb"
grep -E 'drivers/q10/|/(mtu3|phy-mtk-tphy|spmi-mtk-pmif|xhci-mtk-hcd)\.ko$' "$k/modules.builtin" >"$o/builtin.log"
for driver in mtu3 phy-mtk-tphy spmi-mtk-pmif xhci-mtk-hcd q10_usb_guard q10_vusb q10_usb_switch q10_impe_clock q10_sgm7220 q10_power;do grep -q "/$driver.ko$" "$o/builtin.log";done
aarch64-linux-gnu-nm -n "$k/vmlinux" |grep -E 'q10_power_driver|q10_impe_init|__initcall.*q10_sgm7220| ref_work$|mtk_i2c_driver_init|__initcall.*(q10_mtu3_init|mtk_tphy_driver_init|mtk_spmi_driver_init|xhci_mtk_init)' >>"$o/builtin.log"
grep -qa 'Lab45 built-in RT9467' "$o/Image"
grep -qa 'Lab45 built-in MTU3 ready' "$o/Image"
grep -qa 'bc12-recover' "$o/Image"
grep -qa '#Lab45 SMP' "$o/Image"
grep -qa 'flow_stalls=' "$o/Image"
grep -qa 'compal,q10-rt9467-p16legacy' "$o/Image"
grep -qa 'tail_queued=' "$o/Image"
grep -qa 'sw_return=' "$o/Image"
aarch64-linux-gnu-objdump -d --disassemble=nft_flow_offload_eval "$k/vmlinux" > "$o/flow.asm"
grep -q 'bl.*<q10_ppe_defer>' "$o/flow.asm"
grep -qa 'ct_synced=' "$o/Image"
for marker in q10_ppe_profile 'udp_gaps=' 'tcp_rebound=' 'tcp_age=';do grep -qa "$marker" "$o/Image";done
grep -qa 'ppe_ip_bytes=' "$o/Image"
grep -q 'q43_ccmni_stats' "$o/ccmni.asm"
grep -qa 'lab=45 '  "$o/Image"
Q10_KERNEL_OUTPUT=out/lab45 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -10 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
