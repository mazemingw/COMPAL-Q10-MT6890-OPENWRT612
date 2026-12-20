#!/usr/bin/env bash
# Always start with verified upstream sources, never reuse a previous Lab build.
set -euo pipefail
cd "$(dirname "$0")/../.."
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
export KBUILD_BUILD_USER=q10-lab25 KBUILD_BUILD_HOST=mt6890 KBUILD_BUILD_VERSION=Lab25
export JOBS=${JOBS:-$(nproc)}
version=6.12.118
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
work=$(mktemp -d "$PWD/build/lab25.XXXXXXXX")
out=$(mktemp -d "$PWD/out/source-lab25.XXXXXXXX")
echo "Working tree: $work"
k="$work/linux-$version"
tar -xJf "$archive" -C "$work"
patch -s -d "$k" --fuzz=0 --batch --forward -p1 <ci/linux.patch
cp -R ci/linux/. "$k/"
mkdir -p "$k/drivers/q10"
cp ci/lab25/Makefile.q10 "$k/drivers/q10/Makefile"
cp port/lab25/{adc,charge,fast,limits,otg,policy,reference,q10_impe_clock,q10_power,q10_sgm7220,q10_usb_guard,q10_usb_switch,q10_vusb}.c \
   port/lab25/{batadc,usb-board}.h "$k/drivers/q10/"
cp ci/config "$k/.config"
make -s -C "$k" olddefconfig
make -s -C "$k" -j"$JOBS" Image modules
bash ci/lab25/modules.sh "$k" "$work" "$out"
if [[ -n ${Q10_INIT_FILES:-} ]]; then
    bash ci/lab25/initramfs.sh "$k" "$work" "$out" "$Q10_INIT_FILES"
fi
bash ci/lab25/collect.sh "$k" "$out"
echo "$out" >out/source-lab25.last
echo "Lab25 artifacts: $out"
