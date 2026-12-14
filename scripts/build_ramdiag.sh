#!/usr/bin/env bash
# Offline build only. No CPE connection, boot packing or flashing.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
V=6.12.118
KP=08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5
BP=3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4
mkdir -p build/ramdiag out/ramdiag
O="$ROOT/out/ramdiag"
printf 'running\n' > "$O/build-exit-code"
trap 'code=$?; printf "%s\n" "$code" > "$O/build-exit-code"' EXIT
printf '%s  %s\n' "$KP" "downloads/linux-$V.tar.xz" "$BP" downloads/busybox-1.37.0.tar.bz2 | sha256sum -c -
K="$ROOT/build/ramdiag/linux-$V"
B="$ROOT/build/ramdiag/busybox-1.37.0"
if [ ! -f "$K/Makefile" ]; then tar -xJf "downloads/linux-$V.tar.xz" -C build/ramdiag; fi
if [ ! -f "$B/Makefile" ]; then tar -xjf downloads/busybox-1.37.0.tar.bz2 -C build/ramdiag; fi
python3 scripts/prepare_stage1.py "$K"
cp port/mt6890-q10-ramdiag.dts "$K/arch/arm64/boot/dts/mediatek/"
grep -q 'mt6890-q10-ramdiag.dtb' "$K/arch/arm64/boot/dts/mediatek/Makefile" || \
  printf '\ndtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10-ramdiag.dtb\n' >> "$K/arch/arm64/boot/dts/mediatek/Makefile"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make -C "$B" allnoconfig
(cd "$B" && bash "$K/scripts/kconfig/merge_config.sh" -m .config "$ROOT/ramdiag/busybox.config")
python3 - "$B" <<'PY'
import subprocess,sys
subprocess.run(['make','-C',sys.argv[1],'oldconfig'],input=b'\n'*8192,check=True)
PY
python3 scripts/check_config.py "$B/.config" ramdiag/busybox.config
make -C "$B" -j"${JOBS:-8}"
cp "$B/busybox" "$O/busybox"
cp "$B/.config" "$O/busybox.config"
aarch64-linux-gnu-readelf -h -l "$O/busybox" > "$O/busybox.elf.txt"
if grep -q INTERP "$O/busybox.elf.txt"; then echo 'BusyBox must be static'; exit 1; fi
qemu-aarch64 "$O/busybox" sh -c 'echo ARM64_BUSYBOX_RUN_OK; printf diagnostic | sha256sum' > "$O/busybox-user-test.txt"
LIST="$ROOT/build/ramdiag/initramfs.list"
python3 - "$ROOT" "$LIST" <<'PY'
from pathlib import Path
import sys
r=Path(sys.argv[1]);p=Path(sys.argv[2])
lines=['dir /dev 755 0 0','nod /dev/console 600 0 0 c 5 1','nod /dev/null 666 0 0 c 1 3']
for d in ['/bin','/sbin','/proc','/sys','/tmp','/run','/root','/etc']:
    lines.append(f'dir {d} 755 0 0')
lines += [f'file /bin/busybox {r}/out/ramdiag/busybox 755 0 0','slink /bin/sh busybox 777 0 0',
          f'file /init {r}/ramdiag/init 755 0 0',f'file /bin/q10-report {r}/ramdiag/q10-report 755 0 0',
          f'file /bin/q10-selftest {r}/ramdiag/q10-selftest 755 0 0']
p.write_text('\n'.join(lines)+'\n')
PY
make -C "$K" allnoconfig
(cd "$K" && bash scripts/kconfig/merge_config.sh -m .config "$ROOT/port/q10-compile.config" "$ROOT/port/q10-ramdiag.config")
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "$LIST" --enable INITRAMFS_COMPRESSION_GZIP)
make -C "$K" olddefconfig
python3 scripts/check_config.py "$K/.config" port/q10-compile.config port/q10-ramdiag.config
make -C "$K" -j"${JOBS:-8}" Image mediatek/mt6890-q10-ramdiag.dtb
cp "$K/arch/arm64/boot/Image" "$O/Image"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-ramdiag.dtb" "$O/mt6890-q10-ramdiag.dtb"
cp "$K/.config" "$O/config"
cp "$K/usr/initramfs_data.cpio" "$O/initramfs.cpio"
gzip -n -c "$O/initramfs.cpio" > "$O/initramfs.cpio.gz"
cp "$LIST" "$O/initramfs.list"
make -s -C "$K" kernelrelease > "$O/kernelrelease"
(cd "$O" && sha256sum Image mt6890-q10-ramdiag.dtb config busybox busybox.config initramfs.cpio initramfs.cpio.gz > SHA256SUMS)
echo 'Q10_RAMDIAG_BUILD_COMPLETE'
