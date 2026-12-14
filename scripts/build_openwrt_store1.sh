#!/usr/bin/env bash
# Build only. Never contacts, reboots or flashes Q10.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
V=6.12.118
mkdir -p build/openwrt-store1 out/openwrt-store1
O="$ROOT/out/openwrt-store1"
printf 'running\n' > "$O/build-exit-code"
trap 'code=$?; printf "%s\n" "$code" > "$O/build-exit-code"' EXIT
printf '%s  %s\n' 08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5 downloads/linux-6.12.118.tar.xz \
  3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4 downloads/busybox-1.37.0.tar.bz2 | sha256sum -c -
K="$ROOT/build/openwrt-store1/linux-$V"
B="$ROOT/build/openwrt-store1/busybox-1.37.0"
D="$ROOT/build/openwrt-store1/nandx"
if [ ! -f "$K/Makefile" ]; then cp -a --reflink=auto build/openwrt-modem3/linux-6.12.118 "$K"; fi
if [ ! -f "$B/Makefile" ]; then cp -a --reflink=auto build/openwrt-radio1/busybox-1.37.0 "$B"; fi
python3 scripts/prepare_stage1.py "$K"
python3 scripts/prepare_radio1.py "$K" "$O"
python3 scripts/prepare_modem_api.py "$K" "$O"
python3 scripts/prepare_modem1.py "$K" "$O"
python3 scripts/prepare_modem3.py "$K" "$O"
python3 scripts/prepare_nand_readonly_v7.py "$D" "$O"
python3 scripts/test_nand_readonly.py --output "$O/host-tests.json"
python3 scripts/test_q10_pmt.py --prepared "$D/q10_pmt_ro.c" --output "$O/pmt-host-tests.json"
cp port/mt6890-q10*.dts "$K/arch/arm64/boot/dts/mediatek/"
grep -q 'mt6890-q10-openwrt-store1.dtb' "$K/arch/arm64/boot/dts/mediatek/Makefile" || \
  printf '\ndtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10-openwrt-store1.dtb\n' >> "$K/arch/arm64/boot/dts/mediatek/Makefile"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make -C "$B" allnoconfig
(cd "$B" && bash "$K/scripts/kconfig/merge_config.sh" -m .config "$ROOT/ramdiag/busybox.config" "$ROOT/ramdiag-nand/busybox.config")
python3 - "$B" <<'PY'
import subprocess,sys
subprocess.run(['make','-C',sys.argv[1],'oldconfig'],input=b'\n'*8192,check=True)
PY
python3 scripts/check_config.py "$B/.config" ramdiag/busybox.config ramdiag-nand/busybox.config
make -C "$B" -j"${JOBS:-8}"
cp "$B/busybox" "$O/busybox"
cp "$B/.config" "$O/busybox.config"
aarch64-linux-gnu-readelf -h -l "$O/busybox" > "$O/busybox.elf.txt"
if grep -q INTERP "$O/busybox.elf.txt"; then echo 'BusyBox must be static'; exit 1; fi
qemu-aarch64 "$O/busybox" sh -c 'echo ARM64_BUSYBOX_RUN_OK' > "$O/busybox-user-test.txt"
make -C "$K" allnoconfig
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-compile.config" "$ROOT/port/q10-ramdiag.config" "$ROOT/port/q10-nand-ramdiag.config" "$ROOT/port/q10-console-v7.config" "$ROOT/port/q10-openwrt-ram1.config" "$ROOT/port/q10-openwrt-usb1.config" "$ROOT/port/q10-openwrt-radio1.config" "$ROOT/port/q10-modem-api.config" "$ROOT/port/q10-openwrt-store1.config")
# First pass establishes the exact kernel module ABI, without an initramfs cycle.
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "")
make -C "$K" olddefconfig
python3 scripts/check_config.py "$K/.config" port/q10-compile.config port/q10-ramdiag.config port/q10-nand-ramdiag.config port/q10-console-v7.config port/q10-openwrt-ram1.config port/q10-openwrt-usb1.config port/q10-openwrt-radio1.config port/q10-modem-api.config port/q10-openwrt-store1.config
make -C "$K" -j"${JOBS:-8}" vmlinux modules
make -C "$K" -j"${JOBS:-8}" M="$D" modules
cp "$D/q10_nandx_ro.ko" "$D/q10_pmt_ro.ko" "$O/"
make -s -C "$K" kernelrelease > "$O/kernelrelease"
modinfo "$O/q10_nandx_ro.ko" > "$O/q10_nandx_ro.modinfo"
modinfo "$O/q10_pmt_ro.ko" > "$O/q10_pmt_ro.modinfo"
make -C "$K" -j"${JOBS:-8}" M="$ROOT/port/usb-guard" modules
cp "$ROOT/port/usb-guard/q10_usb_guard.ko" "$K/drivers/usb/mtu3/mtu3.ko" "$K/drivers/usb/gadget/udc/dummy_hcd.ko" "$O/"
(cd "$O" && sha256sum q10_pmt_ro.ko q10_nandx_ro.ko mtu3.ko dummy_hcd.ko q10_usb_guard.ko > modules.SHA256SUMS)
N="$ROOT/build/openwrt-store1/nxp-mwifiex"
if [ ! -f "$N/Makefile" ]; then cp -a reference/nxp-mwifiex "$N"; fi
python3 scripts/prepare_nxp_compat.py "$N" "$K" "$O"
python3 - "$N/Makefile" "$O/driver-make.args" <<'PY'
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
make -C "$K" -j"${JOBS:-8}" M="$N" PWD="$N" KERNELDIR="$K" "$extra" "${args[@]}" modules
cp "$N/mlan.ko" "$N/moal.ko" "$O/"

cp "$K/drivers/pci/controller/pcie-mediatek-gen3.ko" "$K/drivers/phy/mediatek/phy-mtk-pcie.ko" "$O/"
(cd "$O" && sha256sum q10_pmt_ro.ko q10_nandx_ro.ko mtu3.ko dummy_hcd.ko q10_usb_guard.ko phy-mtk-pcie.ko pcie-mediatek-gen3.ko mlan.ko moal.ko > modules.SHA256SUMS)

make -C "$K" -j"${JOBS:-8}" M="$ROOT/port/rf-pmic" modules
cp "$K/drivers/spmi/spmi-mtk-pmif.ko" "$ROOT/port/rf-pmic/q10_rf_pmic.ko" "$O/"
(cd "$O" && sha256sum spmi-mtk-pmif.ko q10_rf_pmic.ko >> modules.SHA256SUMS)
python3 scripts/test_modem_dump_copy.py "$K" "$O"
python3 scripts/test_q10_rf_pmic.py "$O/rf-pmic-host-tests.json"

S="$ROOT/build/openwrt-store1/nand-store"
python3 scripts/prepare_nand_store1.py "$S" "$O/storage"
python3 scripts/test_nand_store_policy.py --output "$O/store-policy-tests.json"
python3 scripts/test_nand_store_pmt.py "$S/q10_pmt_store.c" "$O/store-pmt-tests.json"
make -C "$K" -j"${JOBS:-8}" M="$S" modules
cp "$S/q10_nandx_store.ko" "$S/q10_pmt_store.ko" "$O/"
(cd "$O" && sha256sum q10_nandx_store.ko q10_pmt_store.ko >> modules.SHA256SUMS)
aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Werror -static port/store1/q10-ubi.c -o "$O/q10-ubi"
printf '%s\n' 'password' | openssl passwd -6 -stdin > "$O/root-password.hash"

LIST="$ROOT/build/openwrt-store1/initramfs.list"
python3 scripts/prepare_openwrt_store1_ramfs.py "$ROOT" "$O" "$LIST"
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "$LIST" --enable INITRAMFS_COMPRESSION_GZIP)
make -C "$K" olddefconfig
make -C "$K" -j"${JOBS:-8}" Image mediatek/mt6890-q10-openwrt-store1.dtb
cp "$K/arch/arm64/boot/Image" "$O/Image"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-openwrt-store1.dtb" "$O/mt6890-q10-openwrt-store1.dtb"
cp "$K/.config" "$O/config"
cp "$K/usr/initramfs_data.cpio" "$O/initramfs.cpio"
gzip -n -c "$O/initramfs.cpio" > "$O/initramfs.cpio.gz"
cp "$LIST" "$O/initramfs.list"
(cd "$O" && sha256sum Image mt6890-q10-openwrt-store1.dtb config busybox busybox.config initramfs.cpio initramfs.cpio.gz q10_pmt_ro.ko q10_nandx_ro.ko > SHA256SUMS)
echo 'Q10_OPENWRT_STORE1_BUILD_COMPLETE'
