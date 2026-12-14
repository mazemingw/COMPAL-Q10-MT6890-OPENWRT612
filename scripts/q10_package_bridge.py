"""Temporary loopback-only package cache, tunneled over pinned USB SSH."""
from pathlib import Path
import http.server,threading,paramiko,socket,select,urllib.request,hashlib,time
R=Path(__file__).resolve().parents[1];P=R/'downloads/product1';CACHE=P/'cache';CACHE.mkdir(exist_ok=True)
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  try:
   if self.path.startswith('/files/'):
    path=(P/self.path[7:]).resolve();assert path.is_relative_to(P.resolve());data=path.read_bytes()
   elif self.path.startswith('/openwrt/'):
    url='https://downloads.openwrt.org/'+self.path[9:];file=CACHE/hashlib.sha256(url.encode()).hexdigest()
    if file.exists():data=file.read_bytes()
    else:
     data=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Q10-development'}),timeout=40).read();file.write_bytes(data)
   else:self.send_error(404);return
   self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
  except Exception as e:self.send_error(502,str(e))
server=http.server.ThreadingHTTPServer(('127.0.0.1',18888),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
s=paramiko.SSHClient();s.load_host_keys(str(R/'evidence/base-v1/live/known_hosts'));s.set_missing_host_key_policy(paramiko.RejectPolicy());s.connect('192.168.77.1',username='root',password='password',timeout=8,look_for_keys=False,allow_agent=False)
t=s.get_transport();t.set_keepalive(20);t.request_port_forward('127.0.0.1',18080)
print('Q10 package bridge ready: device 127.0.0.1:18080',flush=True)
def forward(ch):
 sock=socket.create_connection(('127.0.0.1',18888))
 try:
  while True:
   ready,_,_=select.select([ch,sock],[],[],30)
   if ch in ready:
    data=ch.recv(131072)
    if not data:break
    sock.sendall(data)
   if sock in ready:
    data=sock.recv(131072)
    if not data:break
    ch.sendall(data)
 finally:ch.close();sock.close()
while t.is_active():
 ch=t.accept(1)
 if ch is not None:threading.Thread(target=forward,args=(ch,),daemon=True).start()
