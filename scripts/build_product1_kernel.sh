#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
R="$PWD"; K="$R/build/product1/linux-6.12.118"; O="$R/out/product1-kernel"; D="$R/build/product1/nandx"
mkdir -p "$O" "$R/build/product1"
if [ ! -e "$K/Makefile" ];then cp -a --reflink=auto build/openwrt-store1/linux-6.12.118 "$K";fi
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
(cd "$K" && scripts/config --set-str LOCALVERSION '-q10-openwrt-product1' --set-str INITRAMFS_SOURCE '')
python3 - "$K" <<'PY'
import subprocess,sys
k=sys.argv[1]
features='BRIDGE_VLAN_FILTERING NF_LOG_SYSLOG NF_CONNTRACK_ZONES NETFILTER_XT_MATCH_LIMIT NETFILTER_XT_MATCH_MAC NETFILTER_XT_TARGET_LOG NETFILTER_XT_TARGET_TCPMSS IP_NF_TARGET_REJECT IP6_NF_TARGET_REJECT NETFILTER_XT_MATCH_TIME NETFILTER_XT_MATCH_STATE NETFILTER_XT_TARGET_CT NETFILTER_XT_MATCH_DSCP NETFILTER_XT_TARGET_DSCP NETFILTER_XT_MATCH_LENGTH NETFILTER_XT_MATCH_STATISTIC NETFILTER_XT_MATCH_TCPMSS NETFILTER_XT_TARGET_CLASSIFY IP_NF_TARGET_ECN NETFILTER_XT_MATCH_ECN NETFILTER_XT_MATCH_HL NETFILTER_XT_TARGET_HL NETFILTER_XT_NAT CRYPTO_CHACHA20 CRYPTO_POLY1305 CRYPTO_CURVE25519 NF_CT_NETLINK NETLINK_DIAG NF_FLOW_TABLE NF_FLOW_TABLE_INET NFT_FLOW_OFFLOAD IPV6_ROUTER_PREF IPV6_ROUTE_INFO WIREGUARD CRYPTO_CHACHA20_NEON CRYPTO_POLY1305_NEON TUN IPV6_MULTIPLE_TABLES IP_MULTIPLE_TABLES IP_ADVANCED_ROUTER NF_TABLES_INET NF_TABLES_IPV4 NF_TABLES_IPV6 NF_TABLES_NETDEV NFT_TPROXY NFT_SOCKET NFT_FIB_INET NFT_FIB_IPV4 NFT_FIB_IPV6 NFT_REDIR NFT_MASQ NFT_NAT NFT_CT NFT_COUNTER NFT_LOG NFT_REJECT NFT_REJECT_INET NFT_REJECT_IPV4 NFT_REJECT_IPV6 NFT_COMPAT NF_TPROXY_IPV4 NF_TPROXY_IPV6 NF_SOCKET_IPV4 NF_SOCKET_IPV6 NF_CONNTRACK_EVENTS NF_CT_NETLINK NETFILTER_NETLINK_LOG NETFILTER_XTABLES IP_SET IP_SET_HASH_IP IP_SET_HASH_NET IP_SET_HASH_IPPORT IP_SET_HASH_NETPORT IP_SET_LIST_SET NETFILTER_XT_SET NETFILTER_XT_MATCH_SOCKET NETFILTER_XT_TARGET_TPROXY NETFILTER_XT_TARGET_MARK NETFILTER_XT_MATCH_MARK NETFILTER_XT_TARGET_CONNMARK NETFILTER_XT_MATCH_CONNMARK NETFILTER_XT_MATCH_MULTIPORT NETFILTER_XT_MATCH_COMMENT NETFILTER_XT_MATCH_CONNTRACK NETFILTER_XT_TARGET_REDIRECT NETFILTER_XT_TARGET_MASQUERADE IP_NF_IPTABLES IP_NF_FILTER IP_NF_NAT IP_NF_MANGLE IP_NF_RAW IP6_NF_IPTABLES IP6_NF_FILTER IP6_NF_NAT IP6_NF_MANGLE IP6_NF_RAW INET_DIAG INET_TCP_DIAG INET_UDP_DIAG BRIDGE_NETFILTER DEBUG_FS'.split()
for f in features:subprocess.run([k+'/scripts/config','--file',k+'/.config','--enable',f],check=True)
PY
make -C "$K" olddefconfig
make -C "$K" -j8 vmlinux modules
python3 scripts/prepare_nand_repartition1.py "$D" "$O/storage"
make -C "$K" -j8 M="$D" modules
cp "$D/q10_pmt_repartition1.ko" "$D/q10_nandx_repartition1.ko" "$O/"
for M in port/usb-guard port/rf-pmic port/product1;do make -C "$K" -j8 M="$R/$M" modules;done
cp port/usb-guard/q10_usb_guard.ko port/rf-pmic/q10_rf_pmic.ko port/product1/q10_cpu_clock.ko "$O/"
cp "$K/drivers/usb/mtu3/mtu3.ko" "$K/drivers/usb/gadget/udc/dummy_hcd.ko" "$K/drivers/spmi/spmi-mtk-pmif.ko" "$K/drivers/pci/controller/pcie-mediatek-gen3.ko" "$K/drivers/phy/mediatek/phy-mtk-pcie.ko" "$O/"
N="$R/build/openwrt-store1/nxp-mwifiex"
python3 scripts/prepare_nxp_compat.py "$N" "$K" "$O"
mapfile -t args < out/openwrt-store1/driver-make.args
extra=$(cat "$O/cfg80211-extra.arg")
make -C "$K" -j8 M="$N" PWD="$N" KERNELDIR="$K" "$extra" "${args[@]}" modules
cp "$N/mlan.ko" "$N/moal.ko" "$O/"
cp port/mt6890-q10-product1.dts "$K/arch/arm64/boot/dts/mediatek/"
grep -q mt6890-q10-product1.dtb "$K/arch/arm64/boot/dts/mediatek/Makefile" || printf '\ndtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10-product1.dtb\n' >> "$K/arch/arm64/boot/dts/mediatek/Makefile"
make -C "$K" mediatek/mt6890-q10-product1.dtb
cp "$K/.config" "$O/config"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-product1.dtb" "$O/"
make -s -C "$K" kernelrelease > "$O/kernelrelease"
(cd "$O" && sha256sum *.ko > modules.SHA256SUMS)
echo Q10_PRODUCT1_KERNEL_MODULES_READY
