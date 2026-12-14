#!/usr/bin/env bash
# Isolated compile only. Does not contact or boot the CPE.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
mkdir -p build/modem-api out/modem-api
O="$ROOT/out/modem-api"
K="$ROOT/build/modem-api/linux-6.12.118"
printf 'running\n' >"$O/build-exit-code"
trap 'code=$?; printf "%s\n" "$code" >"$O/build-exit-code"' EXIT
if [ ! -f "$K/Makefile" ]; then
 cp -a --reflink=auto build/openwrt-radio1/linux-6.12.118 "$K"
fi
python3 scripts/prepare_modem_api.py "$K" "$O"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
cp out/openwrt-radio1/config "$K/.config"
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-modem-api.config")
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "")
make -C "$K" olddefconfig
python3 scripts/check_config.py "$K/.config" port/q10-modem-api.config
make -C "$K" -j"${JOBS:-8}" vmlinux modules
cp "$K/.config" "$O/config"
cp "$K/System.map" "$O/System.map"
make -s -C "$K" kernelrelease >"$O/kernelrelease"
for symbol in ccci_init ccci_util_init ccmni_init md_cd_init dpmaif_dump_reg; do
 grep -q " $symbol$" "$O/System.map" || { echo "Missing linked modem symbol: $symbol"; exit 1; }
done
cp "$K/drivers/misc/mediatek/eccci/hif/ccci_hif_dpmaif.o" "$O/ccci_hif_dpmaif.o"
cp "$K/drivers/misc/mediatek/ccmni/ccmni.o" "$O/ccmni.o"
echo Q10_MODEM_API_BUILD_COMPLETE
