#!/bin/sh
set -eu
ip link add q10-wg-check type wireguard
umask 077
wg genkey >/tmp/q10-wg-check.key
wg set q10-wg-check private-key /tmp/q10-wg-check.key
wg show q10-wg-check
ip link delete q10-wg-check
rm /tmp/q10-wg-check.key
ip tuntap add dev q10-tun-check mode tun
ip link delete q10-tun-check
echo Q10_WIREGUARD_TUN_KERNEL_PASS
ping -c 1 -W 3 1.1.1.1
ping6 -c 1 -W 4 2606:4700:4700::1111
ifstatus cellular6
ifstatus lan
uci set wireless.radio0.channel=153
uci commit wireless
wifi reload radio0
sleep 5
iw dev uap0 info
