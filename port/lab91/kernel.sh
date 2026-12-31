#!/usr/bin/env bash
# Always start with verified upstream sources, never reuse a previous Lab build.
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $# == 0 ]] || { echo "Use Q10_INIT_FILES to supply the local early userspace" >&2; exit 2; }

export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
export KBUILD_BUILD_USER=q10-lab91 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab91
export JOBS=${JOBS:-$(nproc)}
version=6.12.118
variant=lab91
release=Lab91
sha=08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5
archive=${LINUX_TARBALL:-"$PWD/downloads/linux-$version.tar.xz"}
[[ $PWD != *[[:space:]]* ]] || { echo "Use a checkout path without whitespace" >&2; exit 1; }
mkdir -p build out downloads
if [[ ! -f "$archive" ]]; then
    curl -fL --retry 3 -o "$archive.part" "https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-$version.tar.xz"
    echo "$sha  $archive.part" | sha256sum -c -
    mv "$archive.part" "$archive"
fi
echo "$sha  $archive" | sha256sum -c -
work=$(mktemp -d "${Q10_WORKDIR:-$PWD/build}/lab91.XXXXXXXX")
out=$(mktemp -d "$PWD/out/source-$variant.XXXXXXXX")
echo "Working tree: $work"
k="$work/linux-$version"
tar -xJf "$archive" -C "$work"
patch -s -d "$k" --fuzz=0 --batch --forward -p1 <ci/linux.patch
cp -R ci/linux/. "$k/"
mkdir -p "$k/drivers/q10"
cp ci/lab86/Makefile.q10 "$k/drivers/q10/Makefile"
cp port/lab25/{charge,q10_impe_clock,q10_sgm7220,q10_usb_guard,q10_usb_switch,q10_vusb}.c \
   port/lab25/batadc.h port/lab56/{adc,fast,limits,otg,p16-charge,p16-power,policy,q10_led,q10_power,reference}.c \
   port/lab56/{cell50e,eta,led-pattern,soc50e,usb-board}.h "$k/drivers/q10/"
cp port/lab56/ppe/*.inc port/lab71/grace.inc port/lab73/orphan.inc "$k/drivers/net/q10ppe/"
cp port/lab77/retrieve.inc "$k/drivers/misc/mediatek/ccci_util/q77-retrieve.inc"
cp port/lab77/rx.inc "$k/drivers/misc/mediatek/eccci/hif/q77-rx.inc"
patch -s -d "$k" --fuzz=0 --batch --forward -p1 <ci/lab86/linux.patch
python3 port/lab86/kernel.py "$k"
cp ci/config "$k/.config"
patch -s -d "$k" --fuzz=0 --batch --forward -p1 <ci/lab86/config.patch
patch -s -d "$k" --fuzz=0 --batch --forward -p1 <port/lab87/isolation.patch
patch -s -d "$k" --fuzz=0 --batch --forward -p1 <port/lab88/med.patch
python3 port/lab89/kernel.py "$k"
if [[ $release == Lab91 ]]; then
    cmp port/lab56/p16-power.c "$k/drivers/q10/p16-power.c"
    cmp port/lab37/p16-charge.c "$k/drivers/q10/p16-charge.c"
    grep -q 'if (!vbus || otg_sx->role_sw_used)' "$k/drivers/usb/mtu3/mtu3_dr.c"
    cp port/lab73-compat/{p16-power.c,direct-role.h} "$k/drivers/q10/"
    sed -i 's/Lab73 P16 external USB host/Lab91 P16 external USB host/' "$k/drivers/q10/p16-power.c"
    python3 port/lab73-compat/test-role.py
    python3 port/lab91/power.py "$k"
    python3 port/lab91/input.py "$k"
    python3 port/lab91/no-gauge.py "$k"
    python3 port/lab91/direct.py "$k"
fi
"$k/scripts/config" --file "$k/.config" --set-str LOCALVERSION "-q10-openwrt-nvmex-P20-$release" -e JUMP_LABEL
make -s -C "$k" olddefconfig
grep -Fxq 'CONFIG_JUMP_LABEL=y' "$k/.config"
python3 port/lab88/test_handoff.py "$k"
python3 port/lab89/test_isolation.py "$k"
make -s -C "$k" -j"$JOBS" Image modules
sed '/^python3 port\/lab86\/pmic.py/a python3 port/lab91/cap.py "$work/drivers"' port/lab89/modules.sh >"$work/modules91.sh"
grep -q 'lab91/cap.py' "$work/modules91.sh"
bash "$work/modules91.sh" "$k" "$work" "$out"
if [[ -n ${Q10_INIT_FILES:-} ]]; then
    if [[ $release == Lab91 ]]; then
        sed -e '/^# The kernel owns/r port/lab91/early.sh' -e '/^# The kernel owns/,/^fi$/d' port/lab56/init >"$work/init"
        grep -q 'echo early-auto' "$work/init"
        sed 's|cp port/lab56/init |cp "$work/init" |' ci/lab86/initramfs.sh >"$work/initramfs.sh"
        bash "$work/initramfs.sh" "$k" "$work" "$out" "$Q10_INIT_FILES"
    else
        bash ci/lab86/initramfs.sh "$k" "$work" "$out" "$Q10_INIT_FILES"
    fi
fi
# Both DTBs retain the verified Lab86 layout and properties.
sed -e 's/Lab86/Lab89/g;s/lab=86/lab=89/g;s/86\.0/89.0/g' \
    -e "s/'q10_rx_mem'/'base_ready=%d residual=%u' 'q10_forward' 'q10_rx_mem'/" ci/lab86/collect.sh >"$work/collect.sh"
sed -i "s/nvmex-P20-Lab89$/nvmex-P20-$release/;s/#Lab89 SMP/#Lab91 SMP/" "$work/collect.sh"
bash "$work/collect.sh" "$k" "$out"
echo "$k" >"out/source-$variant.tree"
echo "$out" >"out/source-$variant.last"
echo "Lab91 artifacts: $out"
