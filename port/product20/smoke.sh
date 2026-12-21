#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
d=$PWD/out/p20
t=$(mktemp -d "$d/smoke.XXXXXX")
echo "$t" > "$d/smokepath"
cp port/product15/mock.c "$t"
echo 'obj-m := mock.o' >"$t/Makefile"
make -s -C "$(cat out/p20/tree)" M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
i=$t/i
mkdir -p "$i"/{bin,dev,sys,proc,tmp,owrt,lib,new,old}
w=$(cat "$d/last")
cp "$t/mock.ko" "$d/footer" "out/p15/wscheck" "$i"
cp "$d/rootfs-p20.ubi" "$i/raw"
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
echo PASS_Q10_P20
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
lua -e "assert(loadfile('/usr/lib/q10/q10-control.lua'));assert(loadfile('/usr/lib/q10/q10-radio.lua'))"
/usr/libexec/rpcd/q10 call power_config | grep normal
mkdir -p /tmp/i2c/a/q10_power
sed 's@/sys/bus/i2c/devices@/tmp/i2c@g' /usr/lib/q10/q10-power.lua >/tmp/testpower
touch /tmp/i2c/a/q10_power/window
echo '{"mode":"window","low":50,"high":80}' |lua /tmp/testpower save
grep '3860 4030 0' /tmp/i2c/a/q10_power/window
lua /tmp/testpower get | grep window
echo '{"mode":"direct","low":70,"high":80}' |lua /tmp/testpower save
grep '3960 4030 1' /tmp/i2c/a/q10_power/window
if echo '{"mode":"direct","low":80,"high":70}' |lua /tmp/testpower save|grep -q '"mode"'; then exit 1; fi
uci get q10power.main.low | grep 70
echo '{"mode":"normal","low":0,"high":0}' |lua /tmp/testpower save
grep '^0 0 0' /tmp/i2c/a/q10_power/window
uci get q10power.main.low |grep 70
test "$(uname -r)" = 6.12.118-q10-openwrt-nvmex-P20
test -d /lib/modules/$(uname -r)
/usr/libexec/rpcd/q10 call md_check |grep unknown
echo POWER_POLICY_OK
# Mocked CGSN only in the disposable QEMU test root.
test ! -f /etc/q10/identity.sqlite3
cat >/usr/sbin/q10-cell-cli <<'MOCK'
#!/bin/sh
[ "$1" = --at_cmd ] && [ "$2" = AT+CGSN ] || exit 1
cat /tmp/cgsn
MOCK
chmod 755 /usr/sbin/q10-cell-cli
rpc=/usr/libexec/rpcd/q10
printf 'AT response:111111111111111\r\nOK\r\n\n' >/tmp/cgsn
$rpc call imei_status | grep '"result":"empty"'
echo '{"expected":"222222222222222"}' |$rpc call imei_capture |grep changed
test ! -f /etc/q10/identity.sqlite3
echo '{"expected":"111111111111111"}' |$rpc call imei_capture |grep '"result":"match"'
ls -l /etc/q10/identity.sqlite3 |grep '^-rw-------'
printf 'AT response:222222222222222\r\nOK\r\n' >/tmp/cgsn
$rpc call imei_verify|grep '"result":"different"'
echo '{"expected":"222222222222222"}'|$rpc call imei_capture|grep '"original":"111111111111111"'
for x in 111111111111111K 1111111111111111 11111111111111 000000000000000;do
 printf 'AT response:%s\r\nOK\r\n' "$x" >/tmp/cgsn
 $rpc call imei_verify|grep '"result":"unavailable"'
done
printf 'AT response:111111111111111\r\n222222222222222\r\nOK\r\n' >/tmp/cgsn
$rpc call imei_status |grep unavailable
printf '+CGSN: "111111111111111"\r\nOK\r\n' >/tmp/cgsn
$rpc call imei_verify|grep '"result":"match"'
echo Q20_SQLITE_COMPARE_OK
lua -e 'assert(loadfile("/usr/lib/q10/q10-call.lua"));local m=dofile("/usr/lib/q10/q10-bearer.lua");local x=m.parse("+COPS: 0,2,\"46015\",11\n+C5GREG: 0,1\n+CEREG: 0,0\n+CIREG: 2,1,5");assert(x.act==11 and x.nr==1 and x.eps==0 and x.ims==1);assert(not m.parse("ERROR").act)'
/usr/libexec/q10-update phase | grep IDLE
echo Q10_BEARER_OK
cd /tmp
END
sed -n '/^mkdir -p \/dev\/pts$/,/^\/wscheck http$/p' port/product15/ws.sh >>"$i/check"
chmod +x "$i/init"
(cd "$i";find .|cpio -o -H newc --quiet >"$t/image.cpio")
timeout 115 qemu-system-aarch64 -M virt -cpu cortex-a55 -m 2200 -smp 2 -kernel out/p20/Image -append "console=ttyAMA0 rdinit=/init panic=-1" -initrd "$t/image.cpio" -nographic -nic none -no-reboot >"$t/log" 2>&1 || true
tail -20 "$t/log"
grep -E 'PASS_Q10|TEST_UPGRADED|Q10_VOLUME_READBACK_OK|LOGIN_PROMPT_OK' "$t/log"

grep -q "^PASS_Q10_P20" "$t/log" && grep -q "^Q20_SQLITE_COMPARE_OK" "$t/log"
