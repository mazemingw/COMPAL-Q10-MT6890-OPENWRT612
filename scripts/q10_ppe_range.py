"""Compare a bounded HTTPS range on the two Windows Q10 adapters, without a proxy."""
import argparse, hashlib, http.client, json, socket, ssl, struct, time

def fetch(src, idx, address, size, host, path, idle=0):
    ctx = ssl.create_default_context()
    family = socket.AF_INET6 if ':' in address else socket.AF_INET
    with socket.socket(family) as raw:
        raw.settimeout(6)
        if family == socket.AF_INET6:
            raw.setsockopt(socket.IPPROTO_IPV6, 31, idx)  # IPV6_UNICAST_IF
        else:
            raw.setsockopt(socket.IPPROTO_IP, 31, struct.pack('!I', idx))  # IP_UNICAST_IF
        raw.bind((src, 0))
        t0 = time.monotonic()
        raw.connect((address, 443))
        conn = time.monotonic()
        with ctx.wrap_socket(raw, server_hostname=host) as s:
            if idle:
                s.sendall((f'GET {path} HTTP/1.1\r\nHost: {host}\r\nRange: bytes=0-{size-1}\r\n'
                           'User-Agent: Q10-Lab42P/1.0\r\nAccept-Encoding: identity\r\nConnection: keep-alive\r\n\r\n').encode())
                first = http.client.HTTPResponse(s)
                first.begin()
                if first.status != 206 or first.will_close or first.length != size:
                    raise RuntimeError(f'No reusable range: {first.status}, close={first.will_close}')
                digest = hashlib.sha256(first.read()).digest()
                time.sleep(idle)
            requested = time.monotonic()
            s.sendall((f'GET {path} HTTP/1.1\r\nHost: {host}\r\nRange: bytes=0-{size-1}\r\n'
                        'User-Agent: Q10-Lab42P/1.0\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n').encode())
            r = http.client.HTTPResponse(s)
            r.begin()
            start = time.monotonic()
            if r.status != 206 or not r.getheader('Content-Range','').startswith(f'bytes 0-{size-1}/'):
                raise RuntimeError(f'Unexpected reply: {r.status} {r.getheader("Content-Range")}')
            gaps = []
            progress = start
            data = bytearray()
            while len(data) < size:
                chunk = r.read(min(65536, size-len(data)))
                if not chunk:
                    break
                data.extend(chunk)
                tick = time.monotonic()
                gaps.append(tick-progress)
                progress = tick
            end = time.monotonic()
            if len(data) != size:
                raise RuntimeError(f'Short read: {len(data)}')
            if idle and digest != hashlib.sha256(data).digest():
                raise RuntimeError('Content changed on reused connection')
            return dict(iface=idx, port=s.getsockname()[1], tcp_ms=round(1000*(conn-t0)),
                        idle_s=idle, request_ms=round(1000*(start-requested)),
                        headers_ms=round(1000*(start-t0)), total_ms=round(1000*(end-t0)),
                        size=size, max_64k_ms=round(max(gaps)*1000),
                        body_mbps=round(size*8/1e6/(end-start),2),
                        sha256=hashlib.sha256(data).hexdigest())

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('index', type=int)
    parser.add_argument('address',help='IPv4 or IPv6 returned by Q10 DNS for mirrors.ustc.edu.cn')
    parser.add_argument('--kib', type=int, choices=(256,512,1024,2048,4096,8192,12288), default=1024)
    parser.add_argument('--idle', type=int, choices=range(0,61), default=0)
    args=parser.parse_args()
    print(json.dumps(fetch(args.source, args.index, args.address, args.kib*1024,
                     'mirrors.ustc.edu.cn','/ubuntu/dists/noble/universe/binary-amd64/Packages.xz',args.idle)))
