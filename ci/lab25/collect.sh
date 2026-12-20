#!/usr/bin/env bash
set -euo pipefail
k=$1
out=$2
cp "$k"/arch/arm64/boot/Image "$out/"
cp "$k"/{Module.symvers,modules.builtin,include/config/kernel.release} "$out/"
cp "$k/.config" "$out/config"
grep -Fxq '6.12.118-q10-openwrt-nvmex-P20' "$out/kernel.release"
for driver in mtu3 phy-mtk-tphy spmi-mtk-pmif xhci-mtk-hcd q10_power q10_sgm7220 q10_usb_guard; do
    grep -Fq "/$driver.ko" "$out/modules.builtin"
done
for marker in 'Lab25 built-in RT9467' 'Lab25 xHCI boot bound' 'Lab25 built-in MTU3 ready' '#Lab25 SMP' 'lab=25 '; do
    grep -aFq "$marker" "$out/Image"
done
dtc -q -I dts -O dtb -o "$out/mt6890-q10-lab25.dtb" ci/q10.dts
fdtget "$out/mt6890-q10-lab25.dtb" / model | grep -Fx 'COMPAL CAT Q10'
fdtget "$out/mt6890-q10-lab25.dtb" /usb@11201000 usb-role-switch
fdtget "$out/mt6890-q10-lab25.dtb" /ppe@15100000 compatible | grep -F 'compal,mt6890-ppe-lab'
python3 ci/lab25/overlay.py "$out/overlay"
tar czf "$out/openwrt-overlay.tar.gz" -C "$out/overlay" .
(cd "$k" && find . -type f -name '*.ko' | LC_ALL=C sort >"$out/modules.list" &&
    test -s "$out/modules.list" && tar czf "$out/modules.tar.gz" -T "$out/modules.list")
(cd "$out" && sha256sum Image *.dtb config kernel.release Module.symvers modules.builtin \
    modules.list *.tar.gz external/*.ko q10-root >SHA256SUMS && sha256sum -c SHA256SUMS)
