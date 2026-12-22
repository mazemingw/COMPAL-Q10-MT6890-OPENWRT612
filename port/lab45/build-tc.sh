#!/bin/bash
set -eu
o=$PWD/out/lab45
cd "$o/src/iproute2-6.12.0"
export CC="$o/musl/bin/musl-gcc" HOSTCC=gcc AR=aarch64-linux-gnu-ar PKG_CONFIG=false
export CFLAGS="-idirafter /usr/aarch64-linux-gnu/include" LDFLAGS=-static
./configure >"$o/tc.log" 2>&1
make -j6 CC="$CC" AR="$AR" SHARED_LIBS=n SUBDIRS="lib tc" TCMODULES="q_cake.o q_fq_codel.o q_ingress.o f_matchall.o m_mirred.o q_clsact.o m_gact.o" >>"$o/tc.log" 2>&1
aarch64-linux-gnu-strip -o "$o/q10-tc" tc/tc
qemu-aarch64 "$o/q10-tc" -V
grep -E 'cake_qdisc|matchall_filter|mirred_action' tc/static-syms.h
