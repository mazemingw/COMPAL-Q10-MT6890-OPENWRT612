"""Resume the public SDK download using checked HTTP byte ranges, then inspect it."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import html
import json
import re
import time
import requests
import fetch_nand_sources as source

TOTAL = 4390438251
CHUNK = 32 * 2**20
PARTIAL = source.CACHE / 'fg360-sdk-decrypted.tar.gz.partial'
FINAL = source.CACHE / 'fg360-sdk-decrypted.tar.gz'
STATE = source.EVIDENCE / 'sdk-download-ranges.json'


def main():
    if FINAL.exists() and FINAL.stat().st_size == TOTAL:
        source.main()
        return
    initial = requests.get('https://drive.usercontent.google.com/uc', params={'id': source.FILE_ID, 'export': 'download'}, timeout=30)
    initial.raise_for_status()
    params = {k: html.unescape(v) for k, v in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]+)"', initial.text)}
    assert params.get('id') == source.FILE_ID
    action = re.search(r'<form[^>]+action="([^"]+)"', initial.text)[1]
    assert action == 'https://drive.usercontent.google.com/download'
    count = (TOTAL + CHUNK - 1) // CHUNK
    if STATE.exists():
        state = json.loads(STATE.read_text())
        assert state['file_id'] == source.FILE_ID and state['total'] == TOTAL and state['chunk'] == CHUNK
        done = set(state['done'])
    else:
        prefix = PARTIAL.stat().st_size if PARTIAL.exists() else 0
        done = set(range(prefix // CHUNK))
        state = {'file_id': source.FILE_ID, 'total': TOTAL, 'chunk': CHUNK, 'done': sorted(done)}
        STATE.write_text(json.dumps(state, indent=2) + '\n')
    with PARTIAL.open('r+b' if PARTIAL.exists() else 'wb') as f:
        f.truncate(TOTAL)

    def get(index):
        start, end = index * CHUNK, min(TOTAL, (index + 1) * CHUNK) - 1
        last_error = None
        for attempt in range(3):
            try:
                with requests.get(action, params=params, headers={'Range': f'bytes={start}-{end}'},
                                  stream=True, timeout=(15, 60)) as response:
                    response.raise_for_status()
                    assert response.status_code == 206
                    assert response.headers.get('Content-Range') == f'bytes {start}-{end}/{TOTAL}'
                    written = 0
                    with PARTIAL.open('r+b') as f:
                        f.seek(start)
                        for block in response.iter_content(2**20):
                            assert written + len(block) <= end - start + 1
                            f.write(block); written += len(block)
                    assert written == end - start + 1
                return index
            except Exception as error:
                last_error = error
                time.sleep(1 + attempt)
        raise RuntimeError(f'Range {index} failed: {last_error}')

    last = time.monotonic()
    print(f'Resuming SDK: {len(done)}/{count} checked ranges already complete', flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(get, i) for i in range(count) if i not in done]
        for future in as_completed(jobs):
            done.add(future.result())
            state['done'] = sorted(done)
            tmp = STATE.with_suffix('.tmp')
            tmp.write_text(json.dumps(state, indent=2) + '\n')
            tmp.replace(STATE)
            if time.monotonic() - last >= 10:
                print(f'SDK ranges: {len(done)}/{count} ({len(done) * 100 // count}%)', flush=True)
                last = time.monotonic()
    assert len(done) == count
    PARTIAL.replace(FINAL)
    print('All HTTP ranges checked; indexing SDK and extracting kernel MTD source', flush=True)
    source.main()


if __name__ == '__main__':
    main()
