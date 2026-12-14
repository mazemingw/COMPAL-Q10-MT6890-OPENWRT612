#!/usr/bin/env bash
# Compile only: never packs or writes a boot image.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
V=6.12.118
PIN=08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5
cd "$ROOT"
mkdir -p build out
printf '%s  %s\n' "$PIN" "downloads/linux-$V.tar.xz" | sha256sum -c -
if [ ! -f "build/linux-$V/Makefile" ]; then tar -xJf "downloads/linux-$V.tar.xz" -C build; fi
K="$ROOT/build/linux-$V"
python3 scripts/prepare_stage1.py "$K"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make -C "$K" allnoconfig
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-compile.config")
make -C "$K" olddefconfig
python3 - "$K/.config" "$ROOT/port/q10-compile.config" <<'PY'
from pathlib import Path
import sys
actual = set(Path(sys.argv[1]).read_text().splitlines())
for line in Path(sys.argv[2]).read_text().splitlines():
    if line.startswith('CONFIG_') or line.startswith('# CONFIG_'):
        if line not in actual:
            raise SystemExit('Requested config did not survive olddefconfig: ' + line)
print('Every requested config line verified')
PY
make -C "$K" -j"${JOBS:-8}" Image mediatek/mt6890-q10.dtb
cp "$K/arch/arm64/boot/Image" out/Image
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10.dtb" out/mt6890-q10.dtb
cp "$K/.config" out/config
make -s -C "$K" kernelrelease > out/kernelrelease
aarch64-linux-gnu-gcc --version > out/toolchain.txt
dtc --version > out/dtc-version.txt
(cd out && sha256sum Image mt6890-q10.dtb config > SHA256SUMS)
printf '\nCompile baseline completed. No boot image was packed or flashed.\n'
