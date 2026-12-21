#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab9
k=$(cat "$out/tree")
t=$(mktemp -d "$out/mtu3.XXXXXX")
cp out/q10-vbus-compare/{mtu3_*.c,*.h,Makefile} "$t/"
grep -F 'Q10-SS VBUS misc' "$t/mtu3_core.c"
compile() { make -s -C "$k" M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j6 modules; }
compile
base=$(cat out/p20r5/last)/root/lib/q10/mtu3.ko
for file in "$base" "$t/mtu3.ko";do
 aarch64-linux-gnu-objcopy -O binary --only-section=.text "$file" "$t/code"
 sha256sum "$t/code"
done
python3 - "$t/mtu3_gadget.c" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
a='static int mtu3_gadget_stop(struct usb_gadget *g)'
b='stop_activity(mtu);\n\tmtu->gadget_driver = NULL;'
assert s.count(a)==s.count(b)==1
s=s.replace(a,'static void mtu3_state_reset(struct mtu3 *mtu);\n\n'+a)
p.write_text(s.replace(b,b+'''
	/* A software stop can complete without a disconnect IRQ. Do not
	 * carry the former USB configuration across a subsequent bind. */
	mtu3_state_reset(mtu);
	usb_gadget_set_state(g, USB_STATE_NOTATTACHED);'''))
PY
diff -u out/q10-vbus-compare/mtu3_gadget.c "$t/mtu3_gadget.c" >"$out/mtu3.patch" || test $? = 1
compile
aarch64-linux-gnu-strip --strip-debug -o "$out/mtu3.ko" "$t/mtu3.ko"
test "$(modinfo -F vermagic "$out/mtu3.ko")" = "$(modinfo -F vermagic "$base")"
test "$(modinfo -F name "$out/mtu3.ko")" = mtu3
test -z "$(modinfo -F depends "$out/mtu3.ko")"
strings "$out/mtu3.ko" | grep 'Q10-SS VBUS misc'
sha256sum "$out/mtu3.ko"
