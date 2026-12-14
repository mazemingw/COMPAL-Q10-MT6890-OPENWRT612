"""Build a gen_init_cpio list from a verified official OpenWrt archive.

No host symlinks or device nodes are created. OpenWrt runs in RAM only.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import sys
import tarfile
import urllib.request

root, out, manifest = map(Path, sys.argv[1:])
archive = root / 'downloads/openwrt-25.12.6-armsr-armv8-rootfs.tar.gz'
url = 'https://downloads.openwrt.org/releases/25.12.6/targets/armsr/armv8/openwrt-25.12.6-armsr-armv8-rootfs.tar.gz'
expected = '8fcb00eb886d9add37e111a4ec43d47d57aa74742281c6a8f348a7a7ec37edb7'
if not archive.exists():
    with urllib.request.urlopen(url, timeout=90) as response:
        archive.write_bytes(response.read())
assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected
data_dir = manifest.parent / 'rootfs-data'
data_dir.mkdir(parents=True, exist_ok=True)
entries = {}
excluded = []
with tarfile.open(archive) as tar:
    for member in tar:
        name = member.name.removeprefix('./').rstrip('/')
        if name in ['', '.']:
            continue
        assert not name.startswith('/') and '..' not in PurePosixPath(name).parts
        if name.startswith(('lib/modules/', 'etc/modules.d/', 'etc/modules-boot.d/')):
            excluded.append(name)
            continue
        if name.startswith('lib/apk/packages/') and PurePosixPath(name).name.startswith(('kernel.', 'kmod-')):
            excluded.append(name)
            continue
        if member.isdir():
            entries[name] = ('dir', member.mode, None)
        elif member.issym():
            assert '\n' not in member.linkname and ' ' not in member.linkname
            entries[name] = ('slink', member.mode, member.linkname)
        elif member.isfile() or member.islnk():
            entries[name] = ('file', member.mode, tar.extractfile(member).read())
        else:
            raise ValueError('Unexpected archive entry: ' + name)

# Remove the foreign kernel and kmod package records rather than inventing a
# matching kernel dependency. Kernel package integration remains future work.
db = entries['lib/apk/db/installed'][2].decode()
records = db.strip().split('\n\n')
removed_packages = []
kept = []
for record in records:
    package = next(line[2:] for line in record.splitlines() if line.startswith('P:'))
    if package == 'kernel' or package.startswith('kmod-'):
        removed_packages.append(package)
    else:
        kept.append(record)
entries['lib/apk/db/installed'] = ('file', 0o644, ('\n\n'.join(kept) + '\n\n').encode())

def put(name, text, mode=0o644):
    entries[name] = ('file', mode, text.encode())

put('etc/board.json', json.dumps({'model': {'id': 'compal,q10', 'name': 'CAT Q10 (MT6890) OpenWrt RAM trial'}}) + '\n')
put('etc/config/network', "config interface 'loopback'\n option device 'lo'\n option proto 'static'\n option ipaddr '127.0.0.1'\n option netmask '255.0.0.0'\n\nconfig globals 'globals'\n option ula_prefix 'fd3a:6890:10::/48'\n")
system = entries.get('etc/config/system', ('file', 0o644, b"config system\n option hostname 'OpenWrt'\n option timezone 'UTC'\n"))[2].decode().replace("option hostname 'OpenWrt'", "option hostname 'Q10-RAM1'")
put('etc/config/system', system)
# Explicit serial ports for both Q10 and the QEMU validation machine.
put('etc/inittab', '::sysinit:/etc/init.d/rcS S boot\n::shutdown:/etc/init.d/rcS K shutdown\nttyS0::askfirst:/usr/libexec/login.sh\nttyAMA0::askfirst:/usr/libexec/login.sh\n')
put('etc/rc.local', '#!/bin/sh\necho Q10_OPENWRT_BOOT_READY >/dev/console\nexit 0\n', 0o755)
put('etc/q10-build.json', json.dumps({'stage': 'openwrt-ram1', 'userspace': 'OpenWrt 25.12.6 armsr/armv8 aarch64_generic',
    'root_storage': 'RAM', 'nand_modules': 'manual load only, permanently read-only',
    'hardware_network_wifi_modem': 'not yet enabled', 'foreign_kernel_packages_removed': removed_packages}, indent=2) + '\n')
put('usr/sbin/q10-openwrt-selftest', '''#!/bin/sh
set -eu
[ "$(cat /proc/1/comm)" = procd ]
grep -q "DISTRIB_RELEASE='25.12.6'" /etc/openwrt_release
ubus call system board
[ "$(ubus call network.interface.loopback status | jsonfilter -e '@.up')" = true ]
uci show system >/tmp/q10-uci-check.txt
[ -f /lib/q10/q10_nandx_ro.ko ]
(cd /lib/q10 && sha256sum -c SHA256SUMS)
echo Q10_OPENWRT_SELFTEST_PASS
''', 0o755)
for name in ['q10_pmt_ro.ko', 'q10_nandx_ro.ko']:
    entries['lib/q10/' + name] = ('file', 0o644, (out / name).read_bytes())
entries['lib/q10/SHA256SUMS'] = ('file', 0o644, (out / 'modules.SHA256SUMS').read_bytes())
entries['lib/q10/kernelrelease'] = ('file', 0o644, (out / 'kernelrelease').read_bytes())
entries['lib/modules/' + (out / 'kernelrelease').read_text().strip()] = ('dir', 0o755, None)
from openwrt_usb1_overlay import apply_usb1
apply_usb1(entries, put, out, root)
from openwrt_radio1_overlay import apply_radio1
apply_radio1(entries, put, out, root)
from openwrt_modem3_overlay import apply_modem3
apply_modem3(entries, put, out, root)
from openwrt_store1_overlay import apply_store1
apply_store1(entries, put, out, root)

# Supply only RAM-backed special files. OpenWrt init mounts devtmpfs itself.
special = ['nod /dev/console 600 0 0 c 5 1', 'nod /dev/null 666 0 0 c 1 3']
for name in list(entries):
    for parent in PurePosixPath(name).parents:
        if str(parent) != '.':
            key = str(parent)
            if key not in entries:
                entries[key] = ('dir', 0o755, None)
lines = []
for name, (kind, mode, value) in sorted(entries.items(), key=lambda item: (item[0].count('/'), item[0])):
    assert ' ' not in name and '\n' not in name
    if kind == 'file':
        path = data_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)
        lines.append(f'file /{name} {path} {mode:o} 0 0')
    elif kind == 'slink':
        lines.append(f'slink /{name} {value} {mode:o} 0 0')
    else:
        lines.append(f'dir /{name} {mode:o} 0 0')
lines += special
manifest.write_text('\n'.join(lines) + '\n')
assert not any(line.startswith('file /lib/modules/') for line in lines)
assert '/sbin/init' in '\n'.join(lines) and '/sbin/procd' in '\n'.join(lines)
(out / 'openwrt-rootfs-provenance.json').write_text(json.dumps({'url': url, 'sha256': expected,
    'published_sha256_matches': True, 'detached_signature_verified': False,
    'official_archive_preserved': True, 'excluded_foreign_modules': excluded,
    'removed_foreign_kernel_packages': removed_packages,
    'entries': len(entries), 'flash_rootfs_used': False}, indent=2) + '\n')
print('Prepared OpenWrt RAM filesystem:', len(entries), 'entries; foreign kernel packages removed:', len(removed_packages))
