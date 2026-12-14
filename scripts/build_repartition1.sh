#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
O="$ROOT/out/repartition1"
K="$ROOT/build/openwrt-store1/linux-6.12.118"
B="$ROOT/build/openwrt-store1/busybox-1.37.0"
D="$ROOT/build/repartition1/nandx"
mkdir -p "$O"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
# Preserve the established kernel ABI so the proven USB, Wi-Fi and modem
# modules in the root filesystem can be reused. Only built-in ramfs changes.
(cd "$B" && "$K/scripts/config" --enable SWITCH_ROOT)
python3 -c 'import subprocess,sys; subprocess.run(["make","-C",sys.argv[1],"oldconfig"],input=b"\n"*8192,check=True)' "$B"
make -C "$B" -j8
cp "$B/busybox" "$O/busybox"
aarch64-linux-gnu-gcc -static -Os -Wall -Wextra -Werror port/repartition1/q10-root.c -o "$O/q10-root"
python3 scripts/prepare_nand_repartition1.py "$D" "$O/storage"
make -C "$K" -j8 M="$D" modules
cp "$D/q10_pmt_repartition1.ko" "$D/q10_nandx_repartition1.ko" "$O/"
python3 - "$ROOT" "$O" <<'PY'
from pathlib import Path
import sys,json
r,o=map(Path,sys.argv[1:]);root=r/'out/repartition-root/root'
p=root/'lib/preinit/80_mount_root';s=p.read_text()
old='\tmount_root start "$(compose_rootfs_mount_options)"'
new='\tgrep -q " / ubifs " /proc/mounts || { echo Q10_ROOT_NOT_UBIFS; return 1; }\n\techo Q10_DIRECT_ROOT_PREINIT'
assert old in s or new in s
p.write_text(s.replace(old,new))
p=root/'etc/config/system';p.write_text(p.read_text().replace('Q10-STORE1','Q10-REPART1'))
(root/'etc/q10-build.json').write_text(json.dumps(dict(stage='repartition1',kernel_abi='6.12.118-q10-openwrt-store1',root_storage='direct writable UBIFS on consolidated 478 MiB rootfs_a',contains_private_device_data=True),indent=2)+'\n')
listing=['dir /dev 755 0 0','dir /proc 755 0 0','dir /sys 755 0 0','dir /bin 755 0 0','dir /sbin 755 0 0','dir /lib 755 0 0','dir /lib/q10 755 0 0','dir /new_root 755 0 0','nod /dev/console 600 0 0 c 5 1','nod /dev/null 666 0 0 c 1 3',f'file /init {r}/port/repartition1/init 755 0 0',f'file /bin/busybox {o}/busybox 755 0 0',f'file /bin/q10-root {o}/q10-root 755 0 0']
for app in ['sh','mount','umount','cat','grep','mkdir','setsid','switch_root','insmod','ls','dmesg','reboot','sync','sleep']:
 listing.append(f'slink /bin/{app} busybox 777 0 0')
for name in ['q10_pmt_repartition1.ko','q10_nandx_repartition1.ko']:
 listing.append(f'file /lib/q10/{name} {o}/{name} 644 0 0')
(o/'initramfs.list').write_text('\n'.join(listing)+'\n')
PY
# Root staging belongs to the VM user. Squash ownership and request first-
# mount free-space fixup for DA writers that program all-FF image pages.
mkfs.ubifs -U -F -r out/repartition-root/root -m 4096 -e 253952 -c 1950 -o "$O/rootfs.ubifs"
printf '[rootfs]\nmode=ubi\nimage=%s/rootfs.ubifs\nvol_id=0\nvol_type=dynamic\nvol_name=rootfs\nvol_size=128MiB\nvol_flags=autoresize\n' "$O" > "$O/ubinize.cfg"
ubinize -o "$O/rootfs.ubi" -p 262144 -m 4096 -s 4096 -O 4096 "$O/ubinize.cfg"
cp port/mt6890-q10-openwrt-repart1.dts "$K/arch/arm64/boot/dts/mediatek/"
grep -q mt6890-q10-openwrt-repart1.dtb "$K/arch/arm64/boot/dts/mediatek/Makefile" || printf '\ndtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10-openwrt-repart1.dtb\n' >> "$K/arch/arm64/boot/dts/mediatek/Makefile"
(cd "$K" && scripts/config --set-str INITRAMFS_SOURCE "$O/initramfs.list")
make -C "$K" olddefconfig
make -C "$K" -j8 Image mediatek/mt6890-q10-openwrt-repart1.dtb
cp "$K/arch/arm64/boot/Image" "$O/Image"
cp "$K/arch/arm64/boot/dts/mediatek/mt6890-q10-openwrt-repart1.dtb" "$O/"
cp "$K/.config" "$O/config"
cp "$K/usr/initramfs_data.cpio" "$O/"
(cd "$O" && sha256sum Image rootfs.ubi mt6890-q10-openwrt-repart1.dtb q10*ko > SHA256SUMS)
echo Q10_REPART1_BUILD_COMPLETE
