#!/bin/sh
set -eu
[ "$(uci -q get firewall.q10_cell.name)" = q10_cell ]
uci set firewall.q10_ipv6_probe=rule
uci set firewall.q10_ipv6_probe.name=Q10-IPv6-Control
uci set firewall.q10_ipv6_probe.src=q10_cell
uci set firewall.q10_ipv6_probe.proto=icmp
uci set firewall.q10_ipv6_probe.family=ipv6
uci set firewall.q10_ipv6_probe.target=ACCEPT
uci set firewall.q10_dhcp6_probe=rule
uci set firewall.q10_dhcp6_probe.name=Q10-DHCPv6-Client
uci set firewall.q10_dhcp6_probe.src=q10_cell
uci set firewall.q10_dhcp6_probe.proto=udp
uci set firewall.q10_dhcp6_probe.dest_port=546
uci set firewall.q10_dhcp6_probe.family=ipv6
uci set firewall.q10_dhcp6_probe.target=ACCEPT
fw4 check
/etc/init.d/firewall reload
ip -6 addr replace 240a:42d2:0:4d39:18f0:94e5:7592:98d3/64 dev ccmni1
ip -6 route replace default via fe80::1 dev ccmni1
ping6 -c 3 -W 3 2606:4700:4700::1111
uci commit firewall
ip -6 addr show dev ccmni1
ip -6 route show default
