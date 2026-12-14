#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
R=$PWD;K=$R/build/product2/linux-6.12.118;O=$R/out/product2-kernel
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
mkdir -p out/product2-root
if [ ! -d out/product2-root/root ];then cp -a --reflink=auto out/product1-root/root out/product2-root/root;fi
export Q10_ROOT_TREE=out/product2-root/root Q10_KERNEL_OUTPUT=out/product2-kernel Q10_STAGE=product2
python3 scripts/prepare_product1_root.py
python3 - <<'PY'
from pathlib import Path
r=Path.cwd();o=r/'out/product2-kernel';old=r/'out/repartition1';root=r/'out/product2-root/root'
for name in ['busybox','q10-root']:(o/name).write_bytes((old/name).read_bytes())
(o/'init').write_text((r/'port/repartition1/init').read_text().replace('Q10_REPART1_EARLY_BOOT','Q10_PRODUCT1_EARLY_BOOT'))
listing=(old/'initramfs.list').read_text().replace(str(old),str(o)).replace(str(r/'port/repartition1/init'),str(o/'init'))
listing+='dir /lib/firmware 755 0 0\n'
for n in ['regulatory.db','regulatory.db.p7s']:listing+=f'file /lib/firmware/{n} {root}/lib/firmware/{n} 644 0 0\n'
(o/'initramfs.list').write_text(listing)
PY
"$K/scripts/config" --file "$K/.config" --set-str INITRAMFS_SOURCE "$O/initramfs.list"
make -C "$K" olddefconfig
make -C "$K" -j8 Image mediatek/mt6890-q10-product2.dtb
cp "$K/arch/arm64/boot/Image" "$K/.config" "$K/usr/initramfs_data.cpio" "$O/"
mv "$O/.config" "$O/config"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-product2.dtb" "$O/"
mkfs.ubifs -U -F -r out/product2-root/root -m 4096 -e 253952 -c 1950 -o "$O/rootfs.ubifs"
printf '[rootfs]\nmode=ubi\nimage=%s/rootfs.ubifs\nvol_id=0\nvol_type=dynamic\nvol_name=rootfs\nvol_size=300MiB\nvol_flags=autoresize\n' "$O" >"$O/ubinize.cfg"
ubinize -o "$O/rootfs.ubi" -p 262144 -m 4096 -s 4096 -O 4096 "$O/ubinize.cfg"
python3 scripts/verify_product2.py >"$O/userspace-check.json"
python3 scripts/probe_product1_boot.py
(cd "$O" && sha256sum Image rootfs.ubi *.ko >SHA256SUMS)
echo Q10_PRODUCT2_IMAGE_READY
