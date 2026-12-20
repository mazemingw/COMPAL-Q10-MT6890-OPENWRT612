#!/usr/bin/env bash
# An offline, unsigned UBI for a matching, already provisioned Lab25 build root.
set -euo pipefail
cd "$(dirname "$0")/../.."
base=$(realpath -e "${1:?Pass an offline P20 Lab25 root directory}")
release=$(realpath -e "${2:-$(cat out/source-lab25.last)}")
test "$base" != /
(cd "$release" && sha256sum -c SHA256SUMS)
for f in sbin/init usr/bin/coremark usr/libexec/q10-image usr/libexec/q10-pty \
    usr/sbin/q10-voice lib/firmware/nxp/pcieuart9098_combo_v1.bin lib/q10/SHA256SUMS; do
    test -e "$base/$f" || test -L "$base/$f" || { echo "Missing $f" >&2; exit 1; }
done
mkdir -p out
w=$(mktemp -d "$PWD/out/unsigned-lab25.XXXXXXXX")
echo "Private build: $w"
python3 - "$base" "$release" "$w" <<'PY'
from pathlib import Path
import hashlib, shutil, sys, tarfile

base, release, work = map(Path, sys.argv[1:])
if work.is_relative_to(base):
    raise SystemExit("The input tree would include the output")
root = work/'root'
shutil.copytree(base, root, symlinks=True)
abi = (release/'kernel.release').read_text().strip()
if abi != '6.12.118-q10-openwrt-nvmex-P20':
    raise SystemExit('Wrong ABI')
def replace(rel, data, mode=0o644):
    target = root/rel
    if target.parent.resolve() != target.parent or not target.parent.is_dir():
        raise SystemExit(f'Unexpected parent of {rel}')
    target.unlink(missing_ok=True)
    if isinstance(data, str):
        target.symlink_to(data)
    else:
        target.write_bytes(data)
        target.chmod(mode)

with tarfile.open(release/'openwrt-overlay.tar.gz') as tar:
    for entry in tar:
        rel = Path(entry.name)
        if rel.is_absolute() or '..' in rel.parts:
            raise SystemExit('Bad overlay path')
        if entry.isfile():
            replace(rel, tar.extractfile(entry).read(), entry.mode & 0o755)
        elif entry.issym() and entry.linkname.startswith('../init.d/q10-'):
            replace(rel, entry.linkname)

mods = {p.name:p.read_bytes() for p in (release/'external').glob('*.ko')}
with tarfile.open(release/'modules.tar.gz') as tar:
    for entry in tar:
        name = Path(entry.name).name
        if name in ('pcie-mediatek-gen3.ko','phy-mtk-pcie.ko','dummy_hcd.ko'):
            mods[name] = tar.extractfile(entry).read()
names = {p.name for p in (root/'lib/q10').glob('*.ko')}
if names != set(mods) or len(mods) != 12:
    raise SystemExit(f'Not a Lab25 module set: {names ^ set(mods)}')
sums = ''
for name, data in sorted(mods.items()):
    replace(Path('lib/q10')/name, data)
    replace(Path('lib/modules')/abi/name, '../../q10/'+name)
    sums += hashlib.sha256(data).hexdigest()+'  '+name+'\n'
replace('lib/q10/SHA256SUMS', sums.encode())
PY
(cd "$w/root/lib/q10" && sha256sum -c SHA256SUMS)
mkfs.ubifs -U -F -r "$w/root" -m 4096 -e 253952 -c 1950 -o "$w/root.ubifs"
cat >"$w/volume.cfg" <<EOF
[rootfs]
mode=ubi
image=$w/root.ubifs
vol_id=0
vol_type=dynamic
vol_name=rootfs
vol_size=300MiB
vol_flags=autoresize
EOF
ubinize -p 262144 -m 4096 -s 4096 -O 4096 -o "$w/rootfs.ubi" "$w/volume.cfg"
test "$(stat -c %s "$w/rootfs.ubi")" -le 501219328
sha256sum "$w/rootfs.ubi"
