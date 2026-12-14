#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p out/ui1
python3 scripts/prepare_product1_root.py
python3 scripts/verify_ui1.py >out/ui1/userspace-check.json
mkfs.ubifs -U -F -r out/product1-root/root -m 4096 -e 253952 -c 1950 -o out/ui1/rootfs.ubifs
printf '[rootfs]\nmode=ubi\nimage=%s/out/ui1/rootfs.ubifs\nvol_id=0\nvol_type=dynamic\nvol_name=rootfs\nvol_size=300MiB\nvol_flags=autoresize\n' "$PWD" >out/ui1/ubinize.cfg
ubinize -o out/ui1/rootfs.ubi -p 262144 -m 4096 -s 4096 -O 4096 out/ui1/ubinize.cfg
sha256sum out/ui1/rootfs.ubi >out/ui1/SHA256SUMS
echo Q10_UI1_ROOT_READY
