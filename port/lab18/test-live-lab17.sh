#!/bin/sh
cd /tmp/lab18-check || exit 1
D=/sys/devices/system/cpu/cpufreq/policy0
M=/sys/module/lab18_walk/parameters
sample(){
 t=$(cat /sys/class/thermal/thermal_zone0/temp)
 cpu=$(cat /sys/class/thermal/thermal_zone1/temp)
 e=$(cat "$M/error")
 printf '%s max=%s cpu=%s measured=%s index=%s target=%s verified=%s error=%s\n' "$(cut -d' ' -f1 /proc/uptime)" "$t" "$cpu" "$(cat /sys/module/q10_rate/parameters/active_khz)" "$(cat "$M/last_index")" "$(cat "$D/scaling_cur_freq")" "$(cat "$M/confirmed")" "$e"
 [ "$t" -lt 55000 ] && [ "$cpu" -lt 55000 ] && [ "$e" = 0 ] && [ "$(cat "$M/ready")" = Y ] && ! dmesg |grep -q 'Thermal IRQ'
}
finish(){
 dmesg |grep -E 'Thermal IRQ|q10-dvfs:|Failed to change cpu frequency'|tail -10
 echo END
 : >finished
}
trap finish EXIT
insmod /tmp/lab18_walk.ko ceiling=15 || exit 1
dmesg|grep 'q10-dvfs:'|tail -20
cat "$D/scaling_governor" "$D/scaling_available_frequencies"
[ "$(cat "$D/scaling_governor")" = schedutil ] || exit 1
for a in 1 2 3;do sample || exit 1;sleep 1;done
for seed in 0 0x3415;do
 /usr/bin/coremark "$seed" "$seed" 0x66 120000 7 1 2000 >"$seed.log" 2>&1 &
 pid=$!;n=0
 while kill -0 "$pid" 2>/dev/null;do
  if ! sample || [ "$n" -ge 37 ];then kill "$pid" 2>/dev/null;wait "$pid";exit 1;fi
  n=$((n+1));sleep 1
 done
 wait "$pid" || exit 1
 grep -E 'Iterations/Sec|Total time|Parallel PThreads|validated|ERROR' "$seed.log"
 grep -q '^Correct operation validated' "$seed.log" || exit 1
done
for a in 1 2 3 4 5; do sample || exit 1; sleep 1;done
echo PASS
