#!/bin/sh
# One bounded trial after confirming the actual Q10 SGM7220 lane direction.
set -eu
g=/sys/kernel/config/usb_gadget/q10
[ -f /sys/bus/i2c/devices/4-0047/status ]
cat /sys/bus/i2c/devices/4-0047/status
echo '' >"$g/UDC"
rmmod mtu3
if [ -n "${Q10_TPHY_TRIAL:-}" ];then
 rmmod q10_tphy_sdk
 if ! insmod "$Q10_TPHY_TRIAL";then
  insmod /lib/q10/q10_tphy_sdk.ko
  insmod /lib/q10/mtu3.ko q10_usb2=1
  echo 11201000.usb >"$g/UDC"
  exit 1
 fi
fi
echo 0x0300 >"$g/bcdUSB"
echo super-speed >"$g/max_speed"
insmod /lib/q10/mtu3.ko
echo 11201000.usb >"$g/UDC"
n=0
while [ "$n" -lt 8 ];do
 sleep 2;n=$((n+1))
 state=$(cat /sys/class/udc/11201000.usb/state)
 speed=$(cat /sys/class/udc/11201000.usb/current_speed)
 echo "USB_TRIAL $n $state $speed"
 if [ "$state" = configured ] && [ "$speed" = super-speed ];then
  echo Q10_SUPERSPEED_ENUMERATED
  exit 0
 fi
done
cat /sys/kernel/debug/usb/11201000.usb/link-state
cat /sys/kernel/debug/usb/11201000.usb/regs/reg-ippc
echo '' >"$g/UDC"
rmmod mtu3
if [ -n "${Q10_TPHY_TRIAL:-}" ];then
 rmmod q10_tphy_sdk
 insmod /lib/q10/q10_tphy_sdk.ko
fi
echo 0x0200 >"$g/bcdUSB"
echo high-speed >"$g/max_speed"
insmod /lib/q10/mtu3.ko q10_usb2=1
echo 11201000.usb >"$g/UDC"
echo Q10_TRIAL_RESTORED_USB2
