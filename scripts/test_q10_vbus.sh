#!/bin/sh
set -eu
cd /tmp/q10-vbus
u=11201000.usb
g=/sys/kernel/config/usb_gadget/q10
d=/sys/class/udc/$u
r=/sys/kernel/debug/usb/$u
snap(){
 echo "$(cut -d' ' -f1 /proc/uptime) $(cat $d/state) $(cat $d/current_speed) $(cat $r/link-state)"
}
restore(){
 trap - EXIT INT TERM
 set +e
 echo RESTORING
 if [ -n "$(cat "$g/UDC")" ]; then echo '' >"$g/UDC"; sleep 1; fi
 if [ -d /sys/module/mtu3 ];then rmmod mtu3; sleep 1;fi
 echo 0x0200 >"$g/bcdUSB"
 echo high-speed >"$g/max_speed"
 if [ ! -d /sys/module/mtu3 ];then insmod /lib/q10/mtu3.ko q10_usb2=1;fi
 sleep 2
 echo "$u" >"$g/UDC"
 sleep 4
 snap
}
[ "$(cat "$g/UDC")" = "$u" ]
[ "$(cat "$d/state")" = configured ]
[ "$(cat "$d/current_speed")" = high-speed ]
[ "$(cat /sys/module/mtu3/parameters/q10_usb2)" = Y ]
grep -qx 'USB=1' /sys/class/extcon/extcon0/state
grep -qx 'USB-HOST=0' /sys/class/extcon/extcon0/state
echo 'c19aa22c1e53e338dc384eb882a75c3c516572a7a56d89e840640ec45c5c8e6e  mtu3.ko' | sha256sum -c -
echo '9e0f46a52c0d4e9e4f5028998f84d98af5408d626823e5adca388e7fa90d636f  /lib/q10/mtu3.ko' | sha256sum -c -
snap
sleep 2
trap restore EXIT INT TERM
echo '' >"$g/UDC"
sleep 1
rmmod mtu3
sleep 1
echo 0x0300 >"$g/bcdUSB"
echo super-speed >"$g/max_speed"
insmod /tmp/q10-vbus/mtu3.ko
sleep 2
grep MISC_CTRL "$r/regs/reg-dev"
echo "$u" >"$g/UDC"
i=0
while [ "$i" -lt 14 ]; do
 snap
 if [ "$(cat "$d/state")" = configured ] && [ "$(cat "$d/current_speed")" = super-speed ];then
  sleep 2
  if [ "$(cat "$d/state")" = configured ] && [ "$(cat "$d/current_speed")" = super-speed ];then
   trap - EXIT INT TERM
   echo SS_CONFIGURED
   break
  fi
 fi
 sleep 1
 i=$((i+1))
done
cat "$r/regs/reg-dev" "$r/regs/reg-csr" "$r/regs/reg-ippc"
dmesg | grep -E 'Q10-SS|mtu3|configfs-gadget' | tail -20
