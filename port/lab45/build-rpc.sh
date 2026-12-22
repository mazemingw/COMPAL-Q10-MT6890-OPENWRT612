#!/bin/bash
set -euo pipefail
o=$PWD/out/lab45
src=$PWD/port/lab45
r=$(cat out/lab44/last)/root
cd "$o/src"
mkdir -p include
ln -sfn ../libubox-ff13b89e include/libubox
ln -sfn ../json-c-json-c-0.18-20240915 include/json-c
echo '#define JSON_C_HAVE_INTTYPES_H 1' >include/json-c/json_config.h
sed '/^@JSON_H/d' include/json-c/json.h.cmakein >include/json-c/json.h
: >uci-66127cd7/uci_config.h
tar xf rpcd.tar.gz
cd rpcd-d99f703e4035d03fbcfbada3cb697db346c2b984
python3 "$src/rpc-reply.py" . >"$o/rpcd.patch"
cc=("$o/musl/bin/musl-gcc" -Os -Wall -Werror=implicit-function-declaration -fno-strict-aliasing -g -fPIC -pie -Wl,-z,relro,-z,now -Wl,-E -std=gnu99 -DHAVE_SHADOW '-DINSTALL_PREFIX="/usr"' -Iinclude -I../include -I../ubus-24864e78 -I../uci-66127cd7 -idirafter /usr/aarch64-linux-gnu/include)
libs=("$r"/lib/libubox.so.* "$r"/lib/libubus.so.* "$r"/lib/libuci.so.* "$r"/lib/libblobmsg_json.so.* "$r"/usr/lib/libjson-c.so.5 "$r/lib/libgcc_s.so.1" "$r/lib/libc.so")
python3 "$src/link-headers.py" "$o/linkonly" "${libs[@]}"
for i in "${!libs[@]}";do libs[$i]="$o/linkonly/${libs[$i]##*/}";done
libs[6]=-l:libc.so
"${cc[@]}" -L"$o/linkonly" -Wl,-pie main.c exec.c session.c uci.c rc.c plugin.c "${libs[@]}" -o "$o/rpcd.debug"
aarch64-linux-gnu-strip -o "$o/rpcd" "$o/rpcd.debug"
if aarch64-linux-gnu-readelf -d "$o/rpcd"|grep 'NEEDED'|grep -q '/'; then exit 1; fi
qemu-aarch64 -L "$r" "$r/lib/libc.so" --list "$o/rpcd"
