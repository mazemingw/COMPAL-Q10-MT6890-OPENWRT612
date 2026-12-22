"""Read-only Q10 sampler and bounded Windows HTTPS traffic. Supply a verified
Paramiko client to run(). It does not switch forwarding mode or save keys."""
import concurrent.futures,hashlib,http.client,json,re,socket,ssl,struct,threading,time
from pathlib import Path
from statistics import median

SNAP=r"""
head -1 /proc/stat
cut -d' ' -f1 /proc/uptime
cat /tmp/q10-ppe-mode
cut -c5 /sys/kernel/ccci/boot
cat /sys/class/thermal/thermal_zone0/temp
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq
cat /sys/class/net/ccmni2/statistics/rx_bytes
cat /sys/class/net/ccmni2/statistics/tx_bytes
cat /sys/class/net/uap0/statistics/tx_dropped
cat /sys/class/net/usb0/statistics/tx_dropped
pidof coremark >/dev/null && echo 1 || echo 0
awk '/dst=172\.66\.0\.218 .*dport=443 / && /\[OFFLOAD\]/{n++}END{print n+0}' /proc/net/nf_conntrack
head -28 /proc/q10_ppe_status
"""
def sample(client):
    t=time.monotonic()
    _,o,e=client.exec_command(SNAP,timeout=6)
    lines=o.read().decode().splitlines()
    if e.read(): raise RuntimeError('sampler unavailable')
    now=time.monotonic()
    cpu=list(map(int,lines[0].split()[1:9]))
    fields=dict(re.findall(r'([a-z0-9_]+)=(-?\d+)', ' '.join(lines[12:])))
    d={k:int(v) for k,v in fields.items()}
    d.update(t=float(lines[1]),mode=lines[2],md=int(lines[3]),temp=int(lines[4]),khz=int(lines[5]),
             rx=int(lines[6]),tx=int(lines[7]),wifi_drop=int(lines[8]),usb_drop=int(lines[9]),
             bench=int(lines[10]),sw=int(lines[11]),cpu=cpu,clock=(t+now)/2,rtt=round(now-t,3))
    return d

def stats(a,b):
    cpu=[y-x for x,y in zip(a['cpu'],b['cpu'])]
    v={k:b[k]-a[k] for k in a if type(a[k])==int and k in b}
    v.update(sec=round(b['t']-a['t'],2),busy=round(100*(1-(cpu[3]+cpu[4])/sum(cpu)),2),
             softirq=round(cpu[6]*100/sum(cpu),2))
    return v

def luci():
    start=time.monotonic()
    c=http.client.HTTPConnection('192.168.77.1',timeout=2)
    try:
        c.request('GET','/cgi-bin/luci/')
        r=c.getresponse()
        if r.status not in (403,200) or b'LuCI' not in r.read():return -1
        return round(time.monotonic()-start,3)
    except (OSError,http.client.HTTPException):
        return -1
    finally:
        c.close()

def worker(src,idx,dst,ctx,deadline,block,close,stop):
    n=0
    chunks=[]
    good=[]
    errors=[]
    ports=[]
    while time.monotonic()<deadline and not stop.is_set():
        try:
            with socket.socket() as s:
                s.setsockopt(socket.IPPROTO_IP,31,struct.pack('!I',idx))
                s.bind((src,0))
                s.settimeout(5)
                s.connect((dst,443))
                ports.append(s.getsockname()[1])
                with ctx.wrap_socket(s,server_hostname='speed.cloudflare.com') as c:
                    while time.monotonic()<deadline and not stop.is_set():
                        flag='close' if close is True else 'keep-alive'
                        c.sendall((f'GET /__down?bytes={block} HTTP/1.1\r\nHost: speed.cloudflare.com\r\n'
                            f'User-Agent: Q10-Lab43/1.0\r\nAccept-Encoding: identity\r\nConnection: {flag}\r\n\r\n').encode())
                        r=http.client.HTTPResponse(c)
                        r.begin()
                        if r.status!=200 or r.length!=block:
                            errors.append('http-'+str(r.status))
                            if r.status==429:stop.set()
                            return dict(chunks=chunks,good=good,errors=errors,ports=ports)
                        h=hashlib.sha256()
                        pos=0
                        while pos<block and not stop.is_set() and time.monotonic()<deadline+8:
                            data=r.read(min(65536,block-pos))
                            if not data: raise EOFError
                            h.update(data)
                            pos+=len(data)
                            n+=len(data)
                            chunks.append((time.monotonic(),len(data)))
                        if pos==block:
                            good.append(h.hexdigest())
                            if close=='fin':
                                time.sleep(0.25)
                                c.shutdown(socket.SHUT_WR)
                                c.settimeout(1.5)
                                while c.recv(4096):pass
                        else:errors.append('incomplete')
                        if close or r.will_close or pos<block:break
        except (OSError,EOFError,http.client.HTTPException) as exc:
            if not stop.is_set():
                errors.append(type(exc).__name__)
                if len(errors)>=3:break
    return dict(chunks=chunks,good=good,errors=errors,ports=ports)

def run(client,label,ip,idx,seconds=15,workers=4,block=8*1024**2,close=False,dst='172.66.0.218'):
    assert 4<=seconds<=40 and 1<=workers<=6 and 65536<=block<=64*1024**2
    ctx=ssl.create_default_context()
    stop=threading.Event()
    mode='active' if label.startswith('ppe') else 'disabled'
    def check(d):
        return d['lab']==43 and d['md']==4 and d['mode']==mode and not d['bench'] and not d['hard_drop'] and d['temp']<70000 and (mode=='active')==(d['paused']==0)
    snaps=[sample(client)]
    web=[luci()]
    if web[0]<0:raise RuntimeError('LuCI unavailable')
    if not check(snaps[0]):raise RuntimeError('Check before test: '+str({k:snaps[0][k] for k in ('mode','paused','md','bench','hard_drop','temp')}))
    start=time.monotonic()
    end=start+seconds
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        tasks=[pool.submit(worker,ip,idx,dst,ctx,end,block,close,stop) for _ in range(workers)]
        try:
            for j in range(2,seconds+1,2):
                time.sleep(max(0,start+j-time.monotonic()))
                snaps.append(sample(client))
                if j%6==0:web.append(luci())
                if stop.is_set() or web[-1]<0 or not check(snaps[-1]) or all(x.done() for x in tasks):
                    stop.set()
                    break
        except BaseException:
            stop.set()
            raise
        results=[task.result() for task in tasks]
    time.sleep(1.0)
    last=sample(client)
    web.append(luci())
    body=sum(n for r in results for t,n in r['chunks'] if t<snaps[-1]['clock'])
    drained=sum(n for r in results for t,n in r['chunks'])
    elapsed=snaps[-1]['clock']-start
    delta=stats(snaps[0],last)
    # Exclude startup AND the last interval from the sustained sample.
    a,b=snaps[1],snaps[-2]
    if b['t']<=a['t']:a,b=snaps[0],snaps[-1]
    steady=stats(a,b)
    bs=sum(n for r in results for t,n in r.pop('chunks') if a['clock']<=t<b['clock'])
    m=round(bs*8e-6/(b['clock']-a['clock']),2)
    summary=dict(label=label,idx=idx,body=body,drained=drained,web=web,full_mbps=round(body*8e-6/elapsed,2),mbps=m,
       busy=steady['busy'],softirq=steady['softirq'],steady_sec=steady['sec'],sec=round(elapsed,2),
       blocks=sum(len(r['good']) for r in results),ports=sum(len(r['ports']) for r in results),
       errors=sum((r['errors'] for r in results),[]),valid=all(map(check,snaps+[last])) and min(web)>=0 and len(snaps)==seconds//2+1 and not any('http-429' in r['errors'] for r in results),
       max_sw=max(s['sw'] for s in snaps),max_temp=max(s['temp'] for s in snaps),freq=median(s['khz'] for s in snaps),
       **{k:delta[k] for k in ['rx','ppe_ip_bytes','ct_ip_bytes','usb_ip_bytes','wifi_ip_bytes','bind_transitions','edma_rx','edma_drops','tail_queued','tail_ack_ok','tail_data_ok','tail_extended','tail_control','tail_expired','flow_stalls','wifi_drop','usb_drop','hard_drop']})
    out=Path('out/lab43/live')
    out.mkdir(exist_ok=True)
    (out/(label+'.json')).write_text(json.dumps(dict(summary=summary,snapshots=snaps,final=last,
        steady=steady,delta=delta,block=block,results=results),indent=1))
    print(json.dumps(summary),flush=True)
    return summary
