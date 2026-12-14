#!/bin/sh
set -eu
S=/root/q10-product-stage
# Isolated image staging directory; never touch the running package database.
[ -d "$S/usr/sbin" ] && [ "$S" = /root/q10-product-stage ]
rm -f "$S/lib/apk/db/installed" "$S/lib/apk/db/scripts.tar" "$S/lib/apk/db/triggers" "$S/etc/apk/world"
cp /etc/apk/repositories.d/distfeeds.list "$S/etc/apk/repositories.d/distfeeds.list"
mkdir -p "$S/var/cache/apk"
apk --root "$S" --initdb --no-scripts --allow-untrusted add /tmp/q10-kernel-capabilities.apk /tmp/chinadns-ng-2025.08.09-r1.apk /tmp/dns2socks-2.1-r3.apk /tmp/tcping-0.3-r1.apk
apk --root "$S" --no-scripts --force-overwrite add base-files busybox ca-bundle dropbear apk-mbedtls firewall4 fstools fwtool getrandom jshn jsonfilter logd mtd netifd nftables-json odhcp6c odhcpd-ipv6only openwrt-keyring procd procd-seccomp procd-ujail rpcd rpcd-mod-file rpcd-mod-iwinfo rpcd-mod-luci rpcd-mod-rpcsys rpcd-mod-rrdns rpcd-mod-ucode ubox ubus ubusd uci uclient-fetch ucode uhttpd uhttpd-mod-ubus urandom-seed urngd usign luci-base luci-compat luci-lib-jsonc luci-lua-runtime luci-mod-admin-full luci-app-firewall luci-app-package-manager luci-proto-ipv6 luci-proto-wireguard luci-theme-bootstrap luci-i18n-base-zh-cn luci-i18n-firewall-zh-cn luci-i18n-package-manager-zh-cn wifi-scripts iw iwinfo wireless-regdb dnsmasq-full ip-full bash curl coreutils coreutils-base64 coreutils-nohup coreutils-timeout lua lyaml microsocks resolveip ruby ruby-yaml unzip wireguard-tools frpc frps luci-app-frpc luci-app-frps luci-i18n-frpc-zh-cn luci-i18n-frps-zh-cn xray-core v2ray-geoip v2ray-geosite iptables-nft ip6tables-nft ipset tcpdump-mini
for name in 25.12+_luci-app-passwall-26.12.1-r1.apk 25.12+_luci-i18n-passwall-zh-cn-26.12.1.apk luci-app-openclash-0.48.002.apk luci-theme-argon-3.2.1-r1.apk luci-app-argon-config-3.2.1-r1.apk luci-i18n-argon-config-zh-cn-3.2.1-r1.apk;do
 wget -q -O "/tmp/$name" "http://127.0.0.1:18080/files/$name"
 apk --root "$S" --no-scripts --allow-untrusted add "/tmp/$name"
 rm "/tmp/$name"
done
echo Q10_PRODUCT_PACKAGES_READY
