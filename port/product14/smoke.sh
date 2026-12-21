#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
w=$(mktemp -d "$PWD/out/p14/test.XXXXXX")
echo "$w" >out/p14/testpath
i=$w/i
mkdir -p "$i"/{dev,sys,proc,tmp,new,bin}
cp out/openwrt-modem1/busybox "$i/bin/busybox"; ln -s busybox "$i/bin/sh"
tar cf "$i/base.tar" -C "$(cat out/p13fix/last)/root" .
cp out/p14/Q10-features.tar.gz out/p14/all.ipk "$i/"
# Boot without network or a flash device. Simulate just the expected PMT attributes.
cat >"$i/init" <<'END'
#!/bin/sh
export PATH=/bin:/usr/bin:/usr/sbin:/sbin
/bin/busybox --install -s /bin
mount -t proc proc /proc
mount -t devtmpfs dev /dev
mount -t tmpfs -o size=550m tmpfs /new
/bin/busybox tar xf /base.tar -C /new || exit 1
mkdir -p /new/dev /new/proc
mount --bind /dev /new/dev
mount --bind /proc /new/proc
cp /Q10-features.tar.gz /all.ipk /run-test /new/
/owrt/busybox chroot /new /bin/sh /run-test
echo "SMOKE_RC=$?"
poweroff -f
END
# Include an independent static tar applet if the diagnostic busybox lacks tar.
mkdir -p "$i/owrt" "$i/lib"
cp "$(cat out/p13fix/last)/root/bin/busybox" "$i/owrt/busybox"
cp -a "$(cat out/p13fix/last)/root/lib"/{ld-musl-aarch64.so.1,libc.so,libgcc_s.so.1} "$i/lib/"
sed -i 's@/bin/busybox tar@/owrt/busybox tar@' "$i/init"
cat >"$i/run-test" <<'END'
set -ex
mkdir -p /sys/class/mtd/mtd43 /tmp /var/run /var/lock
echo rootfs_a >/sys/class/mtd/mtd43/name
echo 501219328 >/sys/class/mtd/mtd43/size
cd /tmp
tar xzf /Q10-features.tar.gz
sh Q10-features/install.sh
/usr/libexec/q10-flow
q=/usr/libexec/q10-transfer
$q list
cp /all.ipk /tmp/q10-transfer/all.ipk
$q list
mkdir -p /etc/apk/cache
nft add table inet fw4
nft 'add flowtable inet fw4 ft { hook ingress priority 0; devices = { lo }; }' || true
/usr/libexec/q10-flow
digest=$($q digest all.ipk)
$q local all.ipk "$digest"
cat /usr/share/q10-fixture
apk info -e q10-sample
$q remove all.ipk
ttyd --version
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -outform der -keyout /etc/uhttpd.key -out /etc/uhttpd.crt -subj /CN=localhost
openssl x509 -in /etc/uhttpd.crt -out /tmp/cert.pem
openssl pkey -in /etc/uhttpd.key -out /tmp/key.pem
ip link set lo up
timeout -k 2 8 /usr/bin/ttyd -i 127.0.0.1 -p 7681 -W -O -m 1 -S -C /tmp/cert.pem -K /tmp/key.pem /bin/login &
sleep 2
curl -kfSs --max-time 4 https://127.0.0.1:7681/ -o /tmp/terminal.html
test -s /tmp/terminal.html
echo Q10_HTTPS_OK
END
chmod +x "$i/init"
(cd "$i";find .|cpio -o -H newc --quiet >"$w/test.cpio")
timeout 65 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 1450 -smp 2 -kernel out/p12/Image -append "console=ttyAMA0 rdinit=/init panic=-1" -initrd "$w/test.cpio" -nographic -nic none -no-reboot >"$w/log" 2>&1 || true
tail -22 "$w/log"
