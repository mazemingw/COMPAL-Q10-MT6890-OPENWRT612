#!/usr/bin/env bash
# Compile-only NANDX: never install or load on the running CPE.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
mkdir -p build/nand-readonly out/nand-readonly
O="$ROOT/out/nand-readonly"
printf 'running\n' > "$O/build-exit-code"
trap 'code=$?; printf "%s\n" "$code" > "$O/build-exit-code"' EXIT
printf '%s  %s\n' 08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5 downloads/linux-6.12.118.tar.xz | sha256sum -c -
K="$ROOT/build/nand-readonly/linux-6.12.118"
D="$ROOT/build/nand-readonly/nandx"
if [ ! -f "$K/Makefile" ]; then tar -xJf downloads/linux-6.12.118.tar.xz -C build/nand-readonly; fi
python3 scripts/prepare_stage1.py "$K"
python3 scripts/prepare_nand_readonly.py "$D" "$O"
python3 scripts/test_nand_readonly.py
python3 scripts/test_q10_pmt.py
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make -C "$K" allnoconfig
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-compile.config" "$ROOT/port/q10-nand-readonly.config")
make -C "$K" olddefconfig
python3 scripts/check_config.py "$K/.config" port/q10-compile.config port/q10-nand-readonly.config
make -C "$K" -j"${JOBS:-8}" vmlinux modules
make -C "$K" -j"${JOBS:-8}" M="$D" modules
cp "$D/q10_nandx_ro.ko" "$D/q10_pmt_ro.ko" "$O/"
cp "$K/.config" "$O/config"
cp "$D/Module.symvers" "$O/Module.symvers"
make -s -C "$K" kernelrelease > "$O/kernelrelease"
modinfo "$O/q10_nandx_ro.ko" > "$O/q10_nandx_ro.modinfo"
modinfo "$O/q10_pmt_ro.ko" > "$O/q10_pmt_ro.modinfo"
: > "$O/mutator-disassembly.txt"
for symbol in nandx_write nandx_write_raw_pages nandx_erase; do
    aarch64-linux-gnu-objdump -d --disassemble="$symbol" "$O/q10_nandx_ro.ko" >> "$O/mutator-disassembly.txt"
done
(cd "$O" && sha256sum q10_nandx_ro.ko q10_pmt_ro.ko config > SHA256SUMS)
echo 'Q10_NAND_READONLY_BUILD_COMPLETE: compile only, never loaded'
