"""Windows HTTP/3 probe on one Q10 adapter. Requires aioquic with default TLS checks."""
import argparse
import asyncio
import hashlib
import json
import socket
import struct
import sys
import time
from aioquic.asyncio import QuicConnectionProtocol
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import HeadersReceived, DataReceived
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.connection import QuicConnection
from aioquic.quic.events import ConnectionTerminated

HOST = "speed.cloudflare.com"


class Client(QuicConnectionProtocol):
    def __init__(self, conn):
        super().__init__(conn)
        self.h3 = H3Connection(conn)
        self.future = None

    def quic_event_received(self, e):
        pending = self.future and not self.future.done()
        if isinstance(e, ConnectionTerminated) and e.error_code:
            print(e.error_code, repr(e.reason_phrase)[:130], file=sys.stderr)
        if pending and isinstance(e, ConnectionTerminated):
            self.future.set_exception(ConnectionError(e.error_code))
            return
        for event in self.h3.handle_event(e):
            if not pending or not isinstance(event, (HeadersReceived,DataReceived)) or event.stream_id != self.sid:
                continue
            if isinstance(event, HeadersReceived):
                status = dict(event.headers).get(b':status')
                if status is not None and status != b'200':
                    self.future.set_exception(ValueError(status))
                    return
            else:
                self.digest.update(event.data)
                self.total += len(event.data)
            if event.stream_ended:
                self.future.set_result(self.total)
                return

    async def get(self, n, host):
        self.sid = self._quic.get_next_available_stream_id()
        self.future = asyncio.get_running_loop().create_future()
        self.digest, self.total = hashlib.sha256(), 0
        start = time.monotonic()
        self.h3.send_headers(self.sid, [(b':method',b'GET'),(b':scheme',b'https'),
            (b':authority',host.encode()),(b':path',f'/__down?bytes={n}'.encode() if n else b'/'),
            (b'user-agent',b'Q10-Lab42P/1.0'),(b'accept-encoding',b'identity')],end_stream=True)
        self.transmit()
        received = await asyncio.wait_for(self.future,20)
        if (n and received != n) or not received:
            raise ValueError(f'Short read: {self.total}/{n}')
        return dict(size=received, ms=round((time.monotonic()-start)*1000),sha256=self.digest.hexdigest())


async def run(args):
    host = 'www.cloudflare.com' if args.web else HOST
    conf = QuicConfiguration(is_client=True, alpn_protocols=H3_ALPN,server_name=host)
    conn = QuicConnection(configuration=conf)
    v6 = ':' in args.destination
    s = socket.socket(socket.AF_INET6 if v6 else socket.AF_INET, socket.SOCK_DGRAM)
    if v6:
        s.setsockopt(socket.IPPROTO_IPV6,31,args.index)
    else:
        s.setsockopt(socket.IPPROTO_IP,31,struct.pack('!I',args.index))
    s.bind((args.source,0))
    s.setblocking(False)
    transport,p = await asyncio.get_running_loop().create_datagram_endpoint(lambda:Client(conn),sock=s)
    try:
        p.connect((args.destination,443,0,0) if v6 else (args.destination,443))
        await asyncio.wait_for(p.wait_connected(),7)
        if not args.web:
            await p.get(32768,host)
        await asyncio.sleep(args.delay)
        result = await p.get(0 if args.web else args.mib*1024**2,host)
        print(json.dumps(dict(iface=args.index,protocol='h3',ip=6 if v6 else 4,delay=args.delay,**result)))
    finally:
        p.close()
        transport.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('index',type=int)
    parser.add_argument('destination',help='Address for the selected host')
    parser.add_argument('--delay',type=float,choices=(0,2.5),default=2.5)
    parser.add_argument('--web',action='store_true',help='Download www.cloudflare.com landing page instead')
    parser.add_argument('--mib',type=int,choices=[1,2,4,8],default=2)
    asyncio.run(run(parser.parse_args()))
