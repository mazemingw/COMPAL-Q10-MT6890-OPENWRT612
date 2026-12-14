#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
R="$PWD"; O="$R/out/repartition2-bootfix"; K="$R/build/openwrt-store1/linux-6.12.118"; D="$R/build/repartition2/nandx"
mkdir -p "$O"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
python3 scripts/prepare_nand_repartition1.py "$D" "$O/storage"
python3 scripts/test_repartition_pmt.py "$D/q10_pmt_repartition1.c" "$O/pmt-regression.json"
make -C "$K" -j8 M="$D" modules
cp "$D/q10_pmt_repartition1.ko" "$D/q10_nandx_repartition1.ko" "$O/"
cp out/repartition1/busybox out/repartition1/q10-root out/repartition1/rootfs.ubi "$O/"
python3 - "$R" "$O" <<'PY'
from pathlib import Path
import sys
r,o=map(Path,sys.argv[1:]);old=r/'out/repartition1'
s=(r/'port/repartition1/init').read_text().replace('echo Q10_REPART1_EARLY_BOOT','echo Q10_REPART2_PMT_COMPAT_EARLY_BOOT')
(o/'init').write_text(s)
listing=(old/'initramfs.list').read_text().replace(str(old),str(o)).replace(str(r/'port/repartition1/init'),str(o/'init'))
(o/'initramfs.list').write_text(listing)
PY
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "$O/initramfs.list")
make -C "$K" -j8 Image
cp "$K/arch/arm64/boot/Image" "$O/"
cp "$K/.config" "$O/config"
cp out/repartition1/mt6890-q10-openwrt-repart1.dtb "$O/"
echo Q10_REPART2_BOOTFIX_BUILD_COMPLETE
