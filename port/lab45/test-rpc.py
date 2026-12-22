"""Isolated ARM64 ubus, rpcd, native fixture returning Lab44 summary shapes."""
import json, os, subprocess, tempfile, time, sys, resource
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
o=Path("out/lab45").resolve()
r=Path(Path("out/lab44/last").read_text().strip())/"root"
with tempfile.TemporaryDirectory(dir=o) as d:
    p=Path(d)
    (p/'lib').symlink_to(r/'lib')
    for name in ['usr/lib','usr/libexec/rpcd','var/run/rpcd','var/run/ubus','usr/share/rpcd/acl.d']:
        (p/name).mkdir(parents=True)
    for lib in (r/'usr/lib').glob('*.so*'):
        (p/'usr/lib'/lib.name).symlink_to(lib)
    f=p/'usr/libexec/rpcd/q10'
    f.write_text("""#!/bin/sh
if [ "$1" = list ];then echo '{"port_summary":{},"battery_summary":{},"bad":{},"slow":{}}';exit;fi
case "$2" in
 bad) echo '{';;
 slow) exec sleep 3;;
 port_summary) echo '{"age":1,"sample":{"mode":"rndis","ports":[1,2],"rx":5380000000}}';;
 battery_summary) echo '{"age":2,"sample":{"vbus_uv":4750000,"online":true}}';;
esac
""")
    f.chmod(0o755)
    subprocess.run(['mount','--bind',str(p/'usr/libexec'),'/usr/libexec'],check=True)
    q=['qemu-aarch64','-L',d]
    sock=str(p/'sock')
    def waitfor(fn):
        for _ in range(80):
            if fn():return
            time.sleep(.05)
        raise RuntimeError("service unavailable")
    def call(*args,ok=True):
        v=subprocess.run(q+[str(r/'bin/ubus'),'-s',sock,*args],capture_output=True,timeout=7)
        if ok and v.returncode:raise RuntimeError(str(v.stderr)[:110])
        return v
    procs=[]
    try:
        procs.append(subprocess.Popen(q+[str(r/'sbin/ubusd'),'-s',sock]))
        waitfor(lambda:Path(sock).is_socket())
        procs.append(subprocess.Popen(q+[str(o/'rpcd'),'-s',sock,'-t','2']))
        waitfor(lambda:b'session' in call('list').stdout)
        print(call('list').stdout.decode(),flush=True)
        assert b'q10' in call('list').stdout
        sid=json.loads(call('call','session','create','{"timeout":120}').stdout)['ubus_rpc_session']
        def once(i):
            method='port_summary' if i%2 else 'battery_summary'
            j=json.loads(call('call','q10',method).stdout)
            if i%2:assert j['age']==1 and j['sample']['rx']==5380000000 and j['sample']['ports']==[1,2]
            else:assert j['age']==2 and j['sample']['online']
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(once,range(160)))
        for m in ['bad','slow']:
            assert call('call','q10',m,ok=False).returncode!=0
        once(1)
        assert sid.encode() in call('call','session','list',json.dumps({'ubus_rpc_session':sid})).stdout
        print("PASS ARM64 rpcd: 160 concurrent summary replies, invalid JSON, timeout and unchanged session")
    finally:
        for child in reversed(procs):
            child.terminate()
            try: child.wait(2)
            except subprocess.TimeoutExpired:child.kill();child.wait()
