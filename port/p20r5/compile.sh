#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/p20r5
out=$PWD/out/p20r5
k=$(cat out/p20/tree)
t=$(mktemp -d "$out/compile.XXXXXX")
echo "$t"
test "$(cat "$k/include/config/kernel.release")" = 6.12.118-q10-openwrt-nvmex-P20
mkdir "$t/mtu3"
cp "$k"/drivers/usb/mtu3/{*.c,*.h,Makefile} "$t/mtu3/"
# Only the host variant takes this path. Keep the shipped OTG + gadget module intact.
python3 - "$t/mtu3/mtu3_plat.c" <<'PY'
import sys,pathlib
p=pathlib.Path(sys.argv[1])
s=p.read_text()
a='ssusb->dr_mode = usb_get_dr_mode(dev);'
assert s.count(a)==1
p.write_text(s.replace(a,'''if (!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))
		return -ENODEV;
	ssusb->dr_mode = USB_DR_MODE_HOST;
	dev_info(dev, "Q10 R5: USB host data role, external VBUS required\\n");'''))
PY
make -s -C "$k" M="$t/mtu3" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j6 modules
aarch64-linux-gnu-strip --strip-debug -o "$t/mtu3-host.ko" "$t/mtu3/mtu3.ko"
test "$(modinfo -F vermagic "$t/mtu3-host.ko")" = "6.12.118-q10-openwrt-nvmex-P20 SMP mod_unload aarch64"
test "$(modinfo -F name "$t/mtu3-host.ko")" = mtu3
test -z "$(modinfo -F depends "$t/mtu3-host.ko")"
cd "$src"
echo '5a2e986847815a1cce658edbc59d44635a25c739e4c39bfc42f5d31313fa507d  coremark.tar.gz' |sha256sum -c -
tar xzf coremark.tar.gz -C "$t"
cd "$t/coremark-main"
md5sum -c coremark.md5
aarch64-linux-gnu-gcc -O2 -static -s -I. -Iposix -DITERATIONS=0 '-DFLAGS_STR="-O2 -static"' core_main.c core_list_join.c core_matrix.c core_state.c core_util.c posix/core_portme.c -o "$t/coremark"
echo "$t" > "$out/compiled"
ls -lh "$t"/{coremark,mtu3-host.ko}
