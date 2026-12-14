#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
K=$PWD/build/product1/linux-6.12.118
O=$PWD/out/product1-kernel
mkdir -p out/product1-empty
# Provides are explicitly backed by symbols enabled below, never foreign kmods.
python3 - "$K" <<'PY2'
import subprocess,sys
k=sys.argv[1]
import re
text=open(k+'/net/netfilter/ipset/Kconfig').read()
for name,body in re.findall(r'^config (IP_SET_[A-Z0-9_]+)\n(.*?)(?=^config |\Z)',text,re.M|re.S):
 if re.search(r'^\s+(bool|tristate)\b',body,re.M):subprocess.run([k+'/scripts/config','--file',k+'/.config','--enable',name],check=True)
for s in 'BRIDGE_VLAN_FILTERING NFT_HASH NFT_NUMGEN NF_LOG_SYSLOG NF_CONNTRACK_ZONES NETFILTER_XT_MATCH_LIMIT NETFILTER_XT_MATCH_MAC NETFILTER_XT_TARGET_LOG NETFILTER_XT_TARGET_TCPMSS IP_NF_TARGET_REJECT IP6_NF_TARGET_REJECT NETFILTER_XT_MATCH_TIME NETFILTER_XT_MATCH_STATE NETFILTER_XT_TARGET_CT NETFILTER_XT_MATCH_DSCP NETFILTER_XT_TARGET_DSCP NETFILTER_XT_MATCH_LENGTH NETFILTER_XT_MATCH_STATISTIC NETFILTER_XT_MATCH_TCPMSS NETFILTER_XT_TARGET_CLASSIFY IP_NF_TARGET_ECN NETFILTER_XT_MATCH_ECN NETFILTER_XT_MATCH_HL NETFILTER_XT_TARGET_HL NETFILTER_XT_NAT CRYPTO_CHACHA20 CRYPTO_POLY1305 CRYPTO_CURVE25519 NF_CT_NETLINK NETLINK_DIAG NF_FLOW_TABLE NF_FLOW_TABLE_INET NFT_FLOW_OFFLOAD IPV6_ROUTER_PREF IPV6_ROUTE_INFO'.split():subprocess.run([k+'/scripts/config','--file',k+'/.config','--enable',s],check=True)
PY2
make -C "$K" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make -C "$K" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j8 vmlinux modules
cp "$K/.config" "$O/config"
python3 - "$O/config" <<'PY2'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
for f in 'WIREGUARD TUN NFT_TPROXY NFT_SOCKET NF_CONNTRACK NF_CT_NETLINK NF_FLOW_TABLE NFT_FLOW_OFFLOAD NETLINK_DIAG IP_SET IP_NF_IPTABLES IP6_NF_IPTABLES'.split():assert 'CONFIG_'+f+'=y' in s,f
PY2
V=6.12.118
out/apk.static mkpkg --info name:q10-kernel-capabilities --info version:$V-r1 --info arch:aarch64_generic --info description:Networking-builtins-for-Q10-product1 --info license:GPL-2.0 --info "provides:kernel=$V kmod-tun=$V kmod-wireguard=$V kmod-crypto-chacha20=$V kmod-crypto-poly1305=$V kmod-crypto-lib-chacha20=$V kmod-crypto-lib-poly1305=$V kmod-crypto-lib-curve25519=$V kmod-udp-tunnel=$V kmod-nft-core=$V kmod-nft-fib=$V kmod-nft-nat=$V kmod-nft-offload=$V kmod-nft-tproxy=$V kmod-nft-socket=$V kmod-nft-compat=$V kmod-nf-flow=$V kmod-nf-conntrack=$V kmod-nf-conntrack6=$V kmod-nf-nat=$V kmod-nf-log=$V kmod-nf-log6=$V kmod-nf-reject=$V kmod-nf-reject6=$V kmod-nfnetlink=$V kmod-nf-conntrack-netlink=$V kmod-inet-diag=$V kmod-netlink-diag=$V kmod-ipt-core=$V kmod-ipt-conntrack=$V kmod-ipt-nat=$V kmod-ipt-ipopt=$V kmod-ip6tables=$V kmod-ipt-ipset=$V kmod-ipt-tproxy=$V kmod-ipt-socket=$V" --files out/product1-empty --output out/product1-kernel/q10-kernel-capabilities.apk
echo Q10_PRODUCT_KERNEL_CAPABILITIES_READY
