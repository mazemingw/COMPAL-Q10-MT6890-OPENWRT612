#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
o=$PWD/out/lab42
b=$(cat out/lab28/tree)
echo "5370bfee339f5624b54fa3819ecb8d89c2631c1905c2cf4e53999d55cd552c34  $b/arch/arm64/boot/Image"|sha256sum -c -
if [ ! -s "$o/tree" ];then
 k=$(mktemp -d "$o/q10-lab42.XXXXXX")
 cp -a "$b/." "$k/"
 echo "$k" >"$o/tree"
fi
k=$(realpath "$(cat "$o/tree")")
[[ "$k" == $o/q10-lab42.?????? ]]
python3 port/lab42/hook.py "$k/net/netfilter/nft_flow_offload.c"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_USER=q10-lab42 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab42
src=$PWD/port/lab42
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
"$k/scripts/config" --file "$k/.config" -d MTK_TINYSYS_MEDMCU_SUPPORT -e CRYPTO_GCM -e CRYPTO_CHACHA20POLY1305 -e CRYPTO_AES_ARM64_CE_BLK -e CRYPTO_GHASH_ARM64_CE -e CRYPTO_SHA2_ARM64_CE -e Q10_RT9467 -e USB_MTU3 -e USB_XHCI_MTK -e SPMI_MTK_PMIF -e PHY_MTK_TPHY --set-str INITRAMFS_SOURCE "$o/initramfs.list"
make -s -C "$k" olddefconfig
grep -qx 'CONFIG_Q10_RT9467=y' "$k/.config"
for n in Q10_RT9467 USB_MTU3 USB_MTU3_DUAL_ROLE USB_XHCI_MTK SPMI_MTK_PMIF PHY_MTK_TPHY;do grep -qx "CONFIG_$n=y" "$k/.config";done
for feature in MTK_TINYSYS_MEDMCU_SUPPORT MTK_TINYSYS_MEDMCU_RV33_SUPPORT HW_NAT;do
 if grep -Eq "^CONFIG_$feature=(m|y)" "$k/.config"; then exit 1; fi
done
grep -qx 'CONFIG_NF_FLOW_TABLE=y' "$k/.config"
grep -qx 'CONFIG_NFT_FLOW_OFFLOAD=y' "$k/.config"
python3 - "$b/.config" "$k/.config" <<'PY'
import sys
def cfg(path):
 return {k:v for l in open(path) if l.startswith('CONFIG_') for k,v in [l.strip().split('=',1)]}
a,b=map(cfg,sys.argv[1:])
diff=[k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)]
print('Kconfig changes',sorted(diff))
for k in diff:
 assert k.startswith(('CONFIG_MTK_TINYSYS_MEDMCU','CONFIG_HW_NAT','CONFIG_RPMSG','CONFIG_CRYPTO_','CONFIG_INITRAMFS_SOURCE','CONFIG_USB_MTU3','CONFIG_USB_XHCI_MTK','CONFIG_SPMI_MTK_PMIF')),k
PY
for c in CRYPTO_GCM CRYPTO_CHACHA20POLY1305 CRYPTO_AES_ARM64_CE_BLK CRYPTO_GHASH_ARM64_CE CRYPTO_SHA2_ARM64_CE NFT_TPROXY NFT_SOCKET TUN;do grep -qx "CONFIG_$c=y" "$k/.config";done
make -s -C "$k" -j10 Image modules >"$o/kernel.log" 2>&1 || { tail -15 "$o/kernel.log";exit 1; }
aarch64-linux-gnu-nm "$k/vmlinux" >"$o/symbols"
if grep -Eq ' (q10_ppe_defer|ppe_hook_rx_modem|q10_lan_egress|q10_med_ready|qpoll_rx|dpmaif_send_med_skb_to_net)$' "$o/symbols"; then exit 1; fi
grep -q ' nft_flow_offload_eval$' "$o/symbols"
grep -i 'dpmaif' "$o/symbols" >"$o/dpmaif.log"
echo 'LAB42_DIRECT_DPMAIF_SOFTWARE_OK'
aarch64-linux-gnu-objdump -dr "$k/drivers/misc/mediatek/ccmni/ccmni.o" > "$o/ccmni.asm"
grep -q 'R_AARCH64_CALL26.*netif_receive_skb_list_internal' "$o/ccmni.asm"
cp "$k/.config" "$o/config"
cp "$k/arch/arm64/boot/Image" "$o/Image"
cp out/lab28/p20-fdt.dtb "$o/p20-fdt.dtb"
fdtput -d "$o/p20-fdt.dtb" / compal,med-lab
fdtput -r "$o/p20-fdt.dtb" /ppe@15100000
grep -E 'drivers/q10/|/(mtu3|phy-mtk-tphy|spmi-mtk-pmif|xhci-mtk-hcd)\.ko$' "$k/modules.builtin" >"$o/builtin.log"
for driver in mtu3 phy-mtk-tphy spmi-mtk-pmif xhci-mtk-hcd q10_usb_guard q10_vusb q10_usb_switch q10_impe_clock q10_sgm7220 q10_power;do grep -q "/$driver.ko$" "$o/builtin.log";done
aarch64-linux-gnu-nm -n "$k/vmlinux" |grep -E 'q10_power_driver|q10_impe_init|__initcall.*q10_sgm7220| ref_work$|mtk_i2c_driver_init|__initcall.*(q10_mtu3_init|mtk_tphy_driver_init|mtk_spmi_driver_init|xhci_mtk_init)' >>"$o/builtin.log"
grep -qa 'Lab42 50E CV verification failed' "$o/Image"
grep -qa 'Lab42 built-in RT9467' "$o/Image"
grep -qa 'Lab42 built-in MTU3 ready' "$o/Image"
grep -qa 'bc12-recover' "$o/Image"
grep -qa '#Lab42 SMP' "$o/Image"
grep -qa 'compal,q10-rt9467-p16legacy' "$o/Image"
aarch64-linux-gnu-objdump -d --disassemble=nft_flow_offload_eval "$k/vmlinux" > "$o/flow.asm"
Q10_KERNEL_OUTPUT=out/lab42 python3 scripts/probe_p12.py >"$o/probe.log" 2>&1 || { tail -10 "$o/probe.log";exit 1; }
sha256sum "$o/Image" "$o/p20-fdt.dtb"
