"""Download the publicly linked SDK archive and inspect only kernel MTD sources.

No SDK program/build script is executed. Non-kernel files, binary tools,
private keys and modem blobs are not extracted. The archive remains local.
"""
from pathlib import Path, PurePosixPath
import hashlib
import html
import json
import re
import tarfile
import time
import requests

ROOT = Path(__file__).resolve().parents[1]
FILE_ID = '1WDaQ2WBBdXkKtGuPg7y7dOeRZW4NpbfD'
DEST = ROOT / 'reference/fg360-sdk-nand'
CACHE = ROOT / 'downloads'
EVIDENCE = ROOT / 'evidence/nand-research'
for folder in [DEST, CACHE, EVIDENCE]:
    folder.mkdir(parents=True, exist_ok=True)


class DownloadReader:
    def __init__(self, response, file):
        self.raw = response.raw
        self.file = file
        self.hash = hashlib.sha256()
        self.total = 0
        self.last = time.monotonic()

    def read(self, size=-1):
        data = self.raw.read(size)
        self.file.write(data)
        self.hash.update(data)
        self.total += len(data)
        if time.monotonic() - self.last > 10:
            print(f'Downloaded {self.total / 2**20:.1f} MiB', flush=True)
            self.last = time.monotonic()
        return data


def inspect(reader):
    selected = []
    count = 0
    with (EVIDENCE / 'sdk-archive-index.jsonl').open('w', encoding='utf-8') as index:
        with tarfile.open(fileobj=reader, mode='r|gz') as archive:
            for member in archive:
                count += 1
                index.write(json.dumps({'path': member.name, 'size': member.size, 'type': member.type.decode(errors='replace')}) + '\n')
                if not member.isfile():
                    continue
                path = PurePosixPath(member.name)
                assert not path.is_absolute() and '..' not in path.parts
                marker = 'ext_kernel-4.19/'
                if marker not in member.name:
                    continue
                relative = member.name.partition(marker)[2]
                name = PurePosixPath(relative)
                mtd = relative.startswith('drivers/mtd/')
                vendor_nand = relative.startswith('drivers/misc/mediatek/') and any(k in relative.lower() for k in ['nand', 'pmt'])
                bindings = relative.startswith('include/') and any(k in relative.lower() for k in ['nand', 'pmt', 'mt6880', 'mt6890'])
                dts = relative.startswith('arch/arm64/boot/dts/') and any(k in relative.lower() for k in ['mt6880', 'mt6890'])
                source = name.suffix in ['.c', '.h', '.dts', '.dtsi', '.mk'] or name.name in ['Makefile', 'Kconfig', 'Nandx.config', 'NOTICE']
                if not source or not (mtd or vendor_nand or bindings or dts):
                    continue
                assert 0 <= member.size <= 32 * 2**20
                target = DEST / relative
                assert target.resolve().is_relative_to(DEST.resolve())
                data = archive.extractfile(member).read()
                assert len(data) == member.size
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                selected.append({'archive_path': member.name, 'local_path': relative, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
                if 'nandx' in relative.lower() and len(selected) % 15 == 0:
                    print('Extracted', relative, flush=True)
    return count, selected


def main():
    path = CACHE / 'fg360-sdk-decrypted.tar.gz'
    cached = path.exists() and path.stat().st_size == 4390438251
    if cached:
        with path.open('rb') as file:
            count, selected = inspect(file)
        with path.open('rb') as file:
            digest = hashlib.file_digest(file, 'sha256').hexdigest()
        size = path.stat().st_size
    else:
        session = requests.Session()
        first = session.get('https://drive.usercontent.google.com/uc',
                            params={'id': FILE_ID, 'export': 'download'}, timeout=30)
        first.raise_for_status()
        assert 'text/html' in first.headers.get('Content-Type', '')
        params = {key: html.unescape(value) for key, value in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]+)"', first.text)}
        assert params['id'] == FILE_ID
        action = re.search(r'<form[^>]+action="([^"]+)"', first.text)[1]
        assert action == 'https://drive.usercontent.google.com/download'
        response = session.get(action, params=params, stream=True, timeout=(15, 60))
        response.raise_for_status()
        assert 'application/octet-stream' in response.headers.get('Content-Type', '')
        expected = int(response.headers.get('Content-Length', '4390438251'))
        assert expected == 4390438251
        partial = CACHE / 'fg360-sdk-decrypted.tar.gz.partial'
        with response, partial.open('wb') as file:
            reader = DownloadReader(response, file)
            count, selected = inspect(reader)
            while reader.read(2**20):
                pass
            size, digest = reader.total, reader.hash.hexdigest()
        assert size == expected, f'Incomplete archive: {size} != {expected}'
        partial.replace(path)
    result = {'source_post': 'https://forums.whirlpool.net.au/archive/3qr16pkj',
              'public_file_url': f'https://drive.google.com/file/d/{FILE_ID}/view',
              'archive_size': size, 'archive_sha256': digest, 'archive_entries': count,
              'independently_published_checksum_available': False, 'selected_files': selected,
              'sdk_programs_executed': False, 'private_keys_extracted': False}
    (EVIDENCE / 'sdk-sources.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Archive completed:', size, digest, flush=True)
    print('Indexed', count, 'entries; extracted', len(selected), 'selected kernel source files', flush=True)


if __name__ == '__main__':
    main()
