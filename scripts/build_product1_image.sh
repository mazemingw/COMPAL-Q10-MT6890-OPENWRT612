#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
R=$PWD;K=$R/build/product1/linux-6.12.118;O=$R/out/product1-kernel
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
# Rebuild every out-of-tree module against the final networking configuration.
for D in build/product1/nandx port/usb-guard port/rf-pmic port/product1;do make -C "$K" -j8 M="$R/$D" modules;done
cp build/product1/nandx/q10*p*.ko build/product1/nandx/q10_nandx_repartition1.ko "$O/"
cp port/usb-guard/q10_usb_guard.ko port/rf-pmic/q10_rf_pmic.ko port/product1/q10_cpu_clock.ko "$O/"
N=$R/build/openwrt-store1/nxp-mwifiex
python3 scripts/prepare_nxp_compat.py "$N" "$K" "$O"
mapfile -t args <out/openwrt-store1/driver-make.args
extra=$(cat "$O/cfg80211-extra.arg")
make -C "$K" -j8 M="$N" PWD="$N" KERNELDIR="$K" "$extra" "${args[@]}" modules
cp "$N/mlan.ko" "$N/moal.ko" "$O/"
cp "$K/drivers/usb/mtu3/mtu3.ko" "$K/drivers/usb/gadget/udc/dummy_hcd.ko" "$K/drivers/spmi/spmi-mtk-pmif.ko" "$K/drivers/pci/controller/pcie-mediatek-gen3.ko" "$K/drivers/phy/mediatek/phy-mtk-pcie.ko" "$O/"
(cd "$O" && sha256sum *.ko > modules.SHA256SUMS)
python3 scripts/prepare_product1_root.py
python3 - "$R" "$O" <<'PY'
from pathlib import Path
import sys
r,o=map(Path,sys.argv[1:]);old=r/'out/repartition1';root=r/'out/product1-root/root'
for name in ['busybox','q10-root']:(o/name).write_bytes((old/name).read_bytes())
init=(r/'port/repartition1/init').read_text().replace('Q10_REPART1_EARLY_BOOT','Q10_PRODUCT1_EARLY_BOOT')
(o/'init').write_text(init)
listing=(old/'initramfs.list').read_text().replace(str(old),str(o)).replace(str(r/'port/repartition1/init'),str(o/'init'))
listing+='dir /lib/firmware 755 0 0\n'
for name in ['regulatory.db','regulatory.db.p7s']:
 p=root/'lib/firmware'/name
 assert p.is_file(),p
 listing+=f'file /lib/firmware/{name} {p} 644 0 0\n'
(o/'initramfs.list').write_text(listing)
PY
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "$O/initramfs.list")
make -C "$K" olddefconfig
make -C "$K" -j8 Image mediatek/mt6890-q10-product1.dtb
cp "$K/arch/arm64/boot/Image" "$O/"
cp "$K/.config" "$O/config"
cp "$K/usr/initramfs_data.cpio" "$O/"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-product1.dtb" "$O/"
# Squash builder ownership; retain DA first-mount free-space fixup.
mkfs.ubifs -U -F -r out/product1-root/root -m 4096 -e 253952 -c 1950 -o "$O/rootfs.ubifs"
printf '[rootfs]\nmode=ubi\nimage=%s/rootfs.ubifs\nvol_id=0\nvol_type=dynamic\nvol_name=rootfs\nvol_size=300MiB\nvol_flags=autoresize\n' "$O" >"$O/ubinize.cfg"
ubinize -o "$O/rootfs.ubi" -p 262144 -m 4096 -s 4096 -O 4096 "$O/ubinize.cfg"
python3 scripts/verify_product1.py >"$O/userspace-check.json"
python3 scripts/probe_product1_boot.py
echo Q10_PRODUCT1_IMAGE_READY
