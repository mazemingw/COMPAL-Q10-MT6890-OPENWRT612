#!/bin/sh
set -eu
dt=out/p12/host.dtb
cp out/p12/board.dtb "$dt"
p=/usb@11201000
x=$p/xhci0@11200000
test "$(fdtget "$dt" "$p" dr_mode)" = otg
fdtput -t i "$dt" "$p" '#address-cells' 2
fdtput -t i "$dt" "$p" '#size-cells' 2
fdtput "$dt" "$p" ranges
fdtput -c "$dt" "$x"
fdtput -t s "$dt" "$x" compatible mediatek,mtk-xhci
fdtput -t x "$dt" "$x" reg 0 11200000 0 1000
fdtput -t s "$dt" "$x" reg-names mac
fdtput -t i "$dt" "$x" interrupts 0 97 4
fdtput -t s "$dt" "$x" interrupt-names host
fdtput -t s "$dt" "$x" clock-names sys_ck
fdtput -t i "$dt" "$x" clocks 3
test "$(fdtget -t x "$dt" "$x" reg)" = "0 11200000 0 1000"
fdtget "$dt" "$x" interrupts
