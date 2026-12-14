#!/usr/bin/env bash
# Build NXP 9098 against 6.12 APIs; no modules are installed or loaded.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
mkdir -p build/wifi-api out/wifi-api
O="$ROOT/out/wifi-api"
printf 'running\n' > "$O/build-exit-code"
trap 'code=$?; printf "%s\n" "$code" > "$O/build-exit-code"' EXIT
printf '%s  %s\n' 08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5 downloads/linux-6.12.118.tar.xz | sha256sum -c -
K="$ROOT/build/wifi-api/linux-6.12.118"
D="$ROOT/build/wifi-api/nxp-mwifiex"
if [ ! -f "$K/Makefile" ]; then tar -xJf downloads/linux-6.12.118.tar.xz -C build/wifi-api; fi
if [ ! -f "$D/Makefile" ]; then cp -a reference/nxp-mwifiex "$D"; fi
python3 scripts/prepare_stage1.py "$K"
python3 - "$D/Kconfig" "$K/drivers/net/wireless/Kconfig.q10-nxp" <<'PY'
from pathlib import Path
import sys
# A Windows checkout may use CRLF; Kconfig requires native text line endings.
Path(sys.argv[2]).write_text(Path(sys.argv[1]).read_text())
PY
grep -q 'Kconfig.q10-nxp' "$K/drivers/net/wireless/Kconfig" || \
  printf '\nsource "drivers/net/wireless/Kconfig.q10-nxp"\n' >> "$K/drivers/net/wireless/Kconfig"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make -C "$K" allnoconfig
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-compile.config" "$ROOT/port/q10-wifi-api.config")
make -C "$K" olddefconfig
python3 scripts/check_config.py "$K/.config" port/q10-compile.config port/q10-wifi-api.config
python3 scripts/prepare_nxp_compat.py "$D" "$K" "$O"
make -C "$K" -j"${JOBS:-8}" vmlinux modules
python3 - "$D/Makefile" "$O/driver-make.args" <<'PY'
from pathlib import Path
import re,sys
s=Path(sys.argv[1]).read_text().partition('# Debug Option')[0]
names=re.findall(r'^(CONFIG_(?:SD|USB|PCIE)[A-Z0-9]+)=[yn]',s,re.M)
args=[name+'='+('y' if name=='CONFIG_PCIE9098' else 'n') for name in names]
args += ['CONFIG_IMX_SUPPORT=n','CONFIG_WIFI_DIRECT_SUPPORT=n','CONFIG_MFG_CMD_SUPPORT=n']
Path(sys.argv[2]).write_text('\n'.join(args)+'\n')
PY
mapfile -t args < "$O/driver-make.args"
extra=$(cat "$O/cfg80211-extra.arg")
make -C "$K" -j"${JOBS:-8}" M="$D" PWD="$D" KERNELDIR="$K" "$extra" "${args[@]}" modules
cp "$D/mlan.ko" "$D/moal.ko" "$O/"
cp "$K/.config" "$O/config"
cp "$D/Module.symvers" "$O/Module.symvers"
make -s -C "$K" kernelrelease > "$O/kernelrelease"
modinfo "$O/mlan.ko" > "$O/mlan.modinfo"
modinfo "$O/moal.ko" > "$O/moal.modinfo"
(cd "$O" && sha256sum mlan.ko moal.ko config > SHA256SUMS)
echo 'Q10_WIFI_API_BUILD_COMPLETE: modules compiled only, never loaded'
