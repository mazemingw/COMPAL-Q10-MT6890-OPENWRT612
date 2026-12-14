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
cat >/tmp/q10-ipv6-probe <<'EOF'
#!/bin/sh
printf '%s %s\n' "$(date -u +%s)" "$*" >>/tmp/q10-ipv6-events2
printf 'ADDRESSES=%s\nRA_ADDRESSES=%s\nPREFIXES=%s\nRA_ROUTES=%s\nRA_DNS=%s\n' "$ADDRESSES" "$RA_ADDRESSES" "$PREFIXES" "$RA_ROUTES" "$RA_DNS" >>/tmp/q10-ipv6-events2
EOF
chmod 755 /tmp/q10-ipv6-probe
/root/q10-product-stage/usr/libexec/timeout-coreutils 25 odhcp6c -N try -P 0 -t 20 -s /tmp/q10-ipv6-probe ccmni1 >/tmp/q10-ipv6-client2.log 2>&1 || true
cat /tmp/q10-ipv6-events2
uci delete firewall.q10_ipv6_probe
uci delete firewall.q10_dhcp6_probe
/etc/init.d/firewall reload
