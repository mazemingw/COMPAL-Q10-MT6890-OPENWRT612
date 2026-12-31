# Start BC1.2 at probe. Authorize early requests only for the exact factory
# config. Leave every custom configuration to the normal UCI reader.
p=/sys/bus/i2c/devices/4-005b/q10_power
if [ -w "$p/negotiate" ] && ! grep -qsx profile=p16 "$p/port";then
 if [ ! -e /new_root/etc/q10/usb2-recovery ] &&
    [ "$(cat /new_root/etc/config/q10usb 2>/dev/null)" = "config usb 'main'
 option mode 'auto'" ];then
  echo early-auto >"$p/negotiate" || echo Q10_EARLY_AUTO_UNAVAILABLE
 else
  echo defer >"$p/negotiate" || echo Q10_LAB56_CONFIG_DEFER_FAILED
 fi
fi
