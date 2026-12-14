#!/bin/sh
set -eu
B=/etc/q10/before-wifi-auth-fix
mkdir -p "$B"
for file in network wireless dhcp firewall;do [ -f "$B/$file" ] || cp "/etc/config/$file" "$B/$file";done
[ "$(uci get firewall.@zone[0].name)" = lan ]
wifi down
n=0;while pidof hostapd >/dev/null;do n=$((n+1));[ "$n" -le 15 ] || exit 1;sleep 1;done
uci set network.lan.device=uap0
uci delete network.lan.ipaddr
uci set network.lan.ipaddr=192.168.79.1
uci set network.lan.netmask=255.255.255.0
uci set network.lan2=interface
uci set network.lan2.device=muap0
uci set network.lan2.proto=static
uci set network.lan2.ipaddr=192.168.78.1
uci set network.lan2.netmask=255.255.255.0
uci set network.lan2.ip6assign=64
uci set network.lan2.force_link=1
uci set wireless.default_radio1.network=lan2
uci set dhcp.lan2=dhcp
uci set dhcp.lan2.interface=lan2
uci set dhcp.lan2.start=100
uci set dhcp.lan2.limit=150
uci set dhcp.lan2.leasetime=12h
uci set dhcp.lan2.dhcpv4=server
uci set dhcp.lan2.dhcpv6=server
uci set dhcp.lan2.ra=server
uci add_list firewall.@zone[0].network=lan2
uci commit network;uci commit wireless;uci commit dhcp;uci commit firewall
ip link set uap0 nomaster 2>/dev/null || true
ip link set muap0 nomaster 2>/dev/null || true
ubus call network reload
wifi up
sleep 3
ip addr show uap0
ip addr show muap0
/etc/init.d/dnsmasq restart
/etc/init.d/firewall reload
