#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
d=$PWD/out/p16
t=$(mktemp -d "$d/smoke.XXXXXX")
echo "$t" > "$d/smokepath"
cp port/product15/mock.c "$t"
echo 'obj-m := mock.o' >"$t/Makefile"
make -s -C build/p16-linux-6.12.118 M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
i=$t/i
mkdir -p "$i"/{bin,dev,sys,proc,tmp,owrt,lib,new,old}
w=$(cat "$d/last")
cp "$t/mock.ko" "$d/footer" "out/p15/wscheck" "$i"
cp "$d/rootfs-p16.ubi" "$i/raw"
cp out/openwrt-modem1/busybox "$i/bin/busybox"
ln -s busybox "$i/bin/sh"
cp "$w/root/bin/busybox" "$i/owrt/busybox"
cp -a "$w/root/lib"/{ld-musl-aarch64.so.1,libc.so,libgcc_s.so.1} "$i/lib/"
aarch64-linux-gnu-gcc -static -s port/repartition1/q10-root.c -o "$i/bin/q10-root"
cat >"$i/init" <<'END'
#!/bin/sh
export PATH=/bin:/usr/bin:/usr/sbin:/sbin
/bin/busybox --install -s /bin
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs dev /dev
(
set -ex
insmod /mock.ko
q10-root attach
mount -t ubifs ubi0:rootfs /old
insmod /old/lib/q10/q10_power.ko
insmod /old/lib/q10/q10_pmt_repartition1.ko
echo Q10_MODULES_OK
mount -t tmpfs -o size=790m tmpfs /new
/owrt/busybox cp -a /old/. /new/
umount /old
for s in dev proc sys;do mkdir -p /new/$s;mount --bind /$s /new/$s;done
mkdir -p /new/tmp/q10-update
cat /raw /footer >/new/tmp/q10-update/image.ubi
cp /check /wscheck /new/
/owrt/busybox chroot /new /bin/sh /check
echo PASS_Q10_P16
)
poweroff -f
END
cat >"$i/check" <<'END'
set -ex
cd /
d=/tmp/q10-update
stamp=$(/usr/libexec/q10-update verify)
echo "${stamp#* }" >"$d/approved"
tar czf "$d/config.tgz" etc/config/network
/sbin/sysupgrade -T -n "$d/image.ubi"
. /lib/upgrade/platform.sh
platform_do_upgrade "$d/image.ubi"
echo TEST_UPGRADED
/usr/sbin/q10-voice --selftest
uci get network.lan.ipaddr
uci get network.@device[0].ports
uci get wireless.radio0.htmode
/usr/libexec/rpcd/q10 call traffic
mkdir -p /tmp /var/run /var/lock
cd /tmp
END
sed -n '/^mkdir -p \/dev\/pts$/,/^\/wscheck http$/p' port/product15/ws.sh >>"$i/check"
chmod +x "$i/init"
(cd "$i";find .|cpio -o -H newc --quiet >"$t/image.cpio")
timeout 115 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 2200 -smp 2 -kernel "$d/Image" -append "console=ttyAMA0 rdinit=/init panic=-1" -initrd "$t/image.cpio" -nographic -nic none -no-reboot >"$t/log" 2>&1 || true
tail -20 "$t/log"
grep -E 'PASS_Q10|TEST_UPGRADED|Q10_VOLUME_READBACK_OK|LOGIN_PROMPT_OK' "$t/log"
