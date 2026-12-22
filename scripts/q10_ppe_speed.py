"""Small bounded Windows download test for the Q10. Use DNS from the Q10."""
import argparse
import hashlib
import http.client
import json
import socket
import ssl
import struct
import time


def run(source, index, destination, mib, idle):
    host = "speed.cloudflare.com"
    size = mib * 1024**2
    ctx = ssl.create_default_context()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
        raw.settimeout(8)
        raw.setsockopt(socket.IPPROTO_IP, 31, struct.pack('!I', index))
        raw.bind((source, 0))
        started = time.monotonic()
        raw.connect((destination, 443))
        tcp = time.monotonic() - started
        with ctx.wrap_socket(raw, server_hostname=host) as sock:
            for step in range(2 if idle else 1):
                keep = idle and step == 0
                flag = 'keep-alive' if keep else 'close'
                begin = time.monotonic()
                sock.sendall((f'GET /__down?bytes={size} HTTP/1.1\r\nHost: {host}\r\n'
                              'User-Agent: Q10-Lab42P/1.0\r\nAccept-Encoding: identity\r\n'
                              f'Connection: {flag}\r\n\r\n').encode())
                reply = http.client.HTTPResponse(sock)
                reply.begin()
                if reply.status != 200 or reply.length != size or (keep and reply.will_close):
                    raise ValueError(f'Status {reply.status}, length {reply.length}, close {reply.will_close}')
                digest = hashlib.sha256()
                first = prev = time.monotonic()
                count = 0
                worst = 0
                while count < size:
                    if time.monotonic() - begin > 60:
                        raise TimeoutError('1 minute sample limit')
                    chunk = reply.read(min(65536, size-count))
                    if not chunk:
                        raise ValueError(f'{count} bytes received, wanted {size}')
                    digest.update(chunk)
                    count += len(chunk)
                    now = time.monotonic()
                    worst = max(worst, now-prev)
                    prev = now
                print(json.dumps(dict(iface=index,port=sock.getsockname()[1],step=step,
                      tcp_ms=round(1000*tcp),idle_s=idle if step else 0,size=count,
                      ttfb_ms=round(1000*(first-begin)),total_ms=round(1000*(prev-begin)),
                      max_64k_ms=round(1000*worst),body_mbps=round(count*8e-6/(prev-first),2),
                      sha256=digest.hexdigest())),flush=True)
                if keep:
                    time.sleep(idle)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('index', type=int)
    parser.add_argument('destination', help="IPv4 address for speed.cloudflare.com")
    parser.add_argument('--mib', type=int, choices=[1,2,4,8,16,32,64,100], default=4)
    parser.add_argument('--idle', type=int, choices=range(61), default=0)
    run(**vars(parser.parse_args()))
