#!/usr/bin/env bash
# Build only. Never contacts, reboots or flashes Q10.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
V=6.12.118
mkdir -p build/nand-ramdiag-v7 out/nand-ramdiag-v7
O="$ROOT/out/nand-ramdiag-v7"
printf 'running\n' > "$O/build-exit-code"
trap 'code=$?; printf "%s\n" "$code" > "$O/build-exit-code"' EXIT
printf '%s  %s\n' 08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5 downloads/linux-6.12.118.tar.xz \
  3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4 downloads/busybox-1.37.0.tar.bz2 | sha256sum -c -
K="$ROOT/build/nand-ramdiag-v7/linux-$V"
B="$ROOT/build/nand-ramdiag-v7/busybox-1.37.0"
D="$ROOT/build/nand-ramdiag-v7/nandx"
if [ ! -f "$K/Makefile" ]; then tar -xJf downloads/linux-6.12.118.tar.xz -C build/nand-ramdiag-v7; fi
if [ ! -f "$B/Makefile" ]; then tar -xjf downloads/busybox-1.37.0.tar.bz2 -C build/nand-ramdiag-v7; fi
python3 scripts/prepare_stage1.py "$K"
python3 scripts/prepare_nand_readonly_v7.py "$D" "$O"
python3 scripts/test_nand_readonly.py --output "$O/host-tests.json"
python3 scripts/test_q10_pmt.py --prepared "$D/q10_pmt_ro.c" --output "$O/pmt-host-tests.json"
cp port/mt6890-q10-ramdiag.dts port/mt6890-q10-nand-ramdiag.dts "$K/arch/arm64/boot/dts/mediatek/"
grep -q 'mt6890-q10-nand-ramdiag.dtb' "$K/arch/arm64/boot/dts/mediatek/Makefile" || \
  printf '\ndtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10-nand-ramdiag.dtb\n' >> "$K/arch/arm64/boot/dts/mediatek/Makefile"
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
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-compile.config" "$ROOT/port/q10-ramdiag.config" "$ROOT/port/q10-nand-ramdiag.config" "$ROOT/port/q10-console-v7.config")
# First pass establishes the exact kernel module ABI, without an initramfs cycle.
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "")
make -C "$K" olddefconfig
python3 scripts/check_config.py "$K/.config" port/q10-compile.config port/q10-ramdiag.config port/q10-nand-ramdiag.config port/q10-console-v7.config
make -C "$K" -j"${JOBS:-8}" vmlinux modules
make -C "$K" -j"${JOBS:-8}" M="$D" modules
cp "$D/q10_nandx_ro.ko" "$D/q10_pmt_ro.ko" "$O/"
make -s -C "$K" kernelrelease > "$O/kernelrelease"
modinfo "$O/q10_nandx_ro.ko" > "$O/q10_nandx_ro.modinfo"
modinfo "$O/q10_pmt_ro.ko" > "$O/q10_pmt_ro.modinfo"
(cd "$O" && sha256sum q10_pmt_ro.ko q10_nandx_ro.ko > modules.SHA256SUMS)
LIST="$ROOT/build/nand-ramdiag-v7/initramfs.list"
python3 - "$ROOT" "$LIST" <<'PY'
from pathlib import Path
import sys
r=Path(sys.argv[1]); o=r/'out/nand-ramdiag-v7'
lines=['dir /dev 755 0 0','nod /dev/console 600 0 0 c 5 1','nod /dev/null 666 0 0 c 1 3']
for d in ['/bin','/sbin','/proc','/sys','/tmp','/run','/root','/etc','/lib','/lib/q10']:
    lines.append(f'dir {d} 755 0 0')
lines += [f'file /bin/busybox {o}/busybox 755 0 0','slink /bin/sh busybox 777 0 0',
          f'file /init {r}/ramdiag-nand/init 755 0 0',
          f'file /bin/q10-selftest {r}/ramdiag-nand/q10-selftest 755 0 0',
          f'file /bin/q10-report {r}/ramdiag/q10-report 755 0 0',
          f'file /etc/q10-kernelrelease {o}/kernelrelease 644 0 0',
          f'file /lib/q10/SHA256SUMS {o}/modules.SHA256SUMS 644 0 0']
for name in ['q10_pmt_ro.ko','q10_nandx_ro.ko']:
    lines.append(f'file /lib/q10/{name} {o}/{name} 644 0 0')
Path(sys.argv[2]).write_text('\n'.join(lines)+'\n')
PY
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "$LIST" --enable INITRAMFS_COMPRESSION_GZIP)
make -C "$K" olddefconfig
make -C "$K" -j"${JOBS:-8}" Image mediatek/mt6890-q10-nand-ramdiag.dtb
cp "$K/arch/arm64/boot/Image" "$O/Image"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-nand-ramdiag.dtb" "$O/mt6890-q10-nand-ramdiag.dtb"
cp "$K/.config" "$O/config"
cp "$K/usr/initramfs_data.cpio" "$O/initramfs.cpio"
gzip -n -c "$O/initramfs.cpio" > "$O/initramfs.cpio.gz"
cp "$LIST" "$O/initramfs.list"
(cd "$O" && sha256sum Image mt6890-q10-nand-ramdiag.dtb config busybox busybox.config initramfs.cpio initramfs.cpio.gz q10_pmt_ro.ko q10_nandx_ro.ko > SHA256SUMS)
echo 'Q10_NAND_RAMDIAG_BUILD_COMPLETE'
