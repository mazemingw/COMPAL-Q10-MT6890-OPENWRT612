#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
w=$(cat out/p13fix/last)
t=$(mktemp -d "$w/test.XXXXXX")
umask 077
echo "$t" >out/p13fix/testpath
cp port/product13/test/mock.c "$t/"
echo 'obj-m := mock.o' >"$t/Makefile"
make -s -C build/p12-linux-6.12.118 M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
i=$t/i
mkdir -p "$i"/{bin,lib,dev,sys,proc,tmp,fixture,usr/bin,usr/sbin}
cp "$t/mock.ko" "$i"
cp -a "$w/Q10-fix/files/." "$i/"
cp -a "$w/Q10-fix" "$i/"
ln -s /owrt/busybox "$i/bin/cp"
cp out/openwrt-modem1/busybox "$i/bin/busybox"
ln -s busybox "$i/bin/sh"
mkdir -p "$i/owrt"
cp "$w/root/bin/busybox" "$i/owrt/busybox"
for a in sh tar sha256sum grep uname mkdir rm cat cp find chmod; do ln -s busybox "$i/owrt/$a"; done
cp -a "$w/root/lib"/{ld-musl-aarch64.so.1,libc.so,libgcc_s.so.1} "$i/lib/"
aarch64-linux-gnu-gcc -static -s port/repartition1/q10-root.c -o "$i/bin/q10-root"
cp out/modem-data/protect.ubi "$i/fixture/protect"
cp out/modem-data/nvdata.ubi "$i/fixture/nvdata"
for n in nvram proinfo para;do gzip -dc out/modem-data/backups/mtd*-$n.bin.gz >"$i/fixture/$n"; done
cp out/p13fix/rootfs-p13.ubi "$i/fixture/rootfs_a"
cat >"$i/init" <<'END'
#!/bin/sh
export PATH=/bin:/usr/sbin:/usr/bin:/sbin
/bin/busybox --install -s /bin
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs dev /dev
mount -t tmpfs tmpfs /tmp
cd /
insmod /mock.ko && q10-root attach && export PATH=/owrt:$PATH && mkdir /tmp/probe && cd /Q10-fix && sha256sum -c CHECKSUMS && /owrt/sh files/usr/sbin/q10-provision --preflight /tmp/probe && cd / && /owrt/sh /usr/sbin/q10-provision
echo "PROBE_RC=$?"
ls /sys/class/ubi
poweroff -f
END
chmod +x "$i/init"
(cd "$i";find .|cpio -o -H newc --quiet >"$t/test.cpio")
timeout 70 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 1200 -smp 2 -kernel out/p12/Image -append "console=ttyAMA0 rdinit=/init panic=-1" -initrd "$t/test.cpio" -nographic -nic none -no-reboot >"$t/log" 2>&1 || true
tail -25 "$t/log"
grep -q 'PROBE_RC=0' "$t/log"
grep -c Q10_LOCAL_FACTORY_READY "$t/log"
