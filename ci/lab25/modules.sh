#!/usr/bin/env bash
# Called after the kernel and Module.symvers have been built.
set -euo pipefail
k=$1
work=$2
out=$3
mkdir -p "$work/drivers" "$out/external"
cp -R ci/nandx "$work/nandx"
cp port/lab18/{q10_rate.c,q10_dvfs.c,hw.h,opp.h,steps.h,sim.h,measure.h} \
   port/product1/q10_cpu_clock.c port/product2/{m2_lvts_v5.c,m2_soc_temp_lvts.c,soc_temp_lvts.h} \
   port/rf-pmic/{q10_rf_pmic.c,q10-rf-lp-apply.h,q10-rf-lp-table.h} "$work/drivers/"
cat >"$work/drivers/Makefile" <<'EOF'
obj-m := q10_rate.o q10_dvfs.o q10_cpu_clock.o q10_lvts.o q10_rf_pmic.o
q10_lvts-y := m2_soc_temp_lvts.o m2_lvts_v5.o
EOF
for mod in nandx drivers; do
    make -s -C "$k" -j"$JOBS" M="$work/$mod" modules
    cp "$work/$mod"/*.ko "$out/external/"
done
for name in pmt_repartition1 nandx_repartition1 dvfs rate cpu_clock lvts rf_pmic; do
    test -s "$out/external/q10_$name.ko"
done
aarch64-linux-gnu-gcc -static -Os -Wall -Wextra -Werror port/repartition1/q10-root.c -o "$out/q10-root"

wifi="$work/nxp"
cp -R ci/nxp-mwifiex "$wifi"
python3 ci/lab25/wifi.py "$wifi" "$k" >"$work/flags"
mapfile -t flags <"$work/flags"
make -s -C "$k" -j"$JOBS" M="$wifi" PWD="$wifi" KERNELDIR="$k" "${flags[@]}" \
    CONFIG_IMX_SUPPORT=n CONFIG_WIFI_DIRECT_SUPPORT=n CONFIG_MFG_CMD_SUPPORT=n modules
cp "$wifi"/{mlan,moal}.ko "$out/external/"
