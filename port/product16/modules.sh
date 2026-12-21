#!/bin/bash
set -eu
cd /home/ma/q10-kernel612
s=$PWD/port/product16
d=$PWD/out/p16
t=$(mktemp -d "$d/drivers.XXXXXX")
cp "$s"/{q10_power.c,charge.c} "$t/"
echo "obj-m := q10_power.o" > "$t/Makefile"
make -s -C build/p16-linux-6.12.118 M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp "$t/q10_power.ko" "$d/modules/"
aarch64-linux-gnu-gcc -O2 -Wall -static -s "$s/voice.c" -o "$d/q10-voice"
qemu-aarch64 "$d/q10-voice" --selftest
