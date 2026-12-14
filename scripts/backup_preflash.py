"""Read Q10 MTD partitions over SSH into local gzip files. No device writes.

These are ECC-corrected MTD data reads, without OOB. A running system's
writable partitions are not an atomic filesystem snapshot. Reserved PMT/BBT
outside the registered partitions is not captured by this script.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/ssh-compat'))
import paramiko


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true', help='Back up all 46 registered partitions')
    parser.add_argument('--directory', type=Path)
    args = parser.parse_args()
    dest = args.directory or ROOT / 'evidence/preflash' / datetime.now(ZoneInfo('Asia/Shanghai')).strftime('%Y%m%d-%H%M%S')
    dest.mkdir(parents=True, exist_ok=True)
    manifest = {'started': datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(), 'device_written': False,
                'format': 'ECC-corrected MTD data, local gzip; no OOB, no raw reserved tail',
                'atomic_snapshot': False, 'partitions': [], 'complete': False}

    def save():
        (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')

    c = paramiko.SSHClient()
    c.load_host_keys(str(ROOT / 'evidence/live/known_hosts'))
    c.connect('192.168.2.1', username='root', password=os.environ['Q10_SSH_PASSWORD'],
              look_for_keys=False, allow_agent=False, timeout=10)
    c.get_transport().set_keepalive(15)
    try:
        _, stdout, stderr = c.exec_command('cat /proc/mtd', timeout=30)
        mtd = stdout.read(); err = stderr.read()
        assert stdout.channel.recv_exit_status() == 0 and not err
        (dest / 'mtd.txt').write_bytes(mtd)
        assert mtd == (ROOT / 'evidence/live/mtd.txt').read_bytes().split(b'\nSTDERR:')[0], 'MTD layout changed'
        parts = [(int(n), int(size, 16), name.decode()) for n, size, name in re.findall(
            rb'mtd(\d+): ([0-9a-f]+) [0-9a-f]+ "([a-zA-Z0-9_]+)"', mtd)]
        assert len(parts) == 46 and len({n for n, _, _ in parts}) == 46
        critical = {'preloader', 'preloader_backup', 'proinfo', 'misc', 'para', 'protect', 'nvdata',
                    'nvcfg', 'boot_para', 'nvram', 'lk_a', 'lk_b', 'tee_a', 'tee_b', 'boot_a', 'boot_b',
                    'rootfs_sig_a', 'rootfs_sig_b', 'persist_data', 'loader_ext_a', 'loader_ext_b', 'oeminfo'}
        selected = [p for p in parts if args.all or p[2] in critical]
        selected.sort(key=lambda p: (p[2] not in critical, p[0]))
        manifest['selected_count'] = len(selected)
        save()
        for number, size, name in selected:
            filename = f'mtd{number:02d}-{name}.bin.gz'
            temporary = dest / (filename + '.partial')
            digest = hashlib.sha256(); count = 0; started = last = time.monotonic()
            _, stdout, stderr = c.exec_command(f'cat /dev/mtd{number}', timeout=180)
            with temporary.open('wb') as target, gzip.GzipFile(filename='', mode='wb', compresslevel=1, fileobj=target, mtime=0) as compressed:
                while True:
                    data = stdout.read(1024 * 1024)
                    if not data:
                        break
                    digest.update(data); count += len(data); compressed.write(data)
                    assert count <= size, 'Oversized MTD read'
                    if time.monotonic() - last > 10:
                        print(f'{name}: {count}/{size}', flush=True); last = time.monotonic()
            err = stderr.read(); code = stdout.channel.recv_exit_status()
            assert code == 0 and not err and count == size, (name, count, size, code, err)
            temporary.replace(dest / filename)
            # Independently decompress and hash what was saved locally.
            with gzip.open(dest / filename, 'rb') as stream:
                saved_digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            assert saved_digest == digest.hexdigest()
            record = {'mtd': number, 'name': name, 'bytes': count, 'sha256': saved_digest,
                      'file': filename, 'compressed_bytes': (dest / filename).stat().st_size,
                      'local_gzip_roundtrip_verified': True, 'seconds': round(time.monotonic() - started, 2)}
            manifest['partitions'].append(record); save()
            print(f'Backed up {name}: {count} bytes, {saved_digest[:16]}', flush=True)
        manifest['complete'] = True
        manifest['finished'] = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
        save()
        print('Q10_PREFLASH_BACKUP_COMPLETE ' + str(dest), flush=True)
    finally:
        save(); c.close()


if __name__ == '__main__':
    main()
