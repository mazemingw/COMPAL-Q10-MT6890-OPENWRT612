"""Authenticated VMware Tools fallback for the existing Ubuntu build VM."""
from pathlib import Path
import argparse,os,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
g.add_argument('--command');g.add_argument('--put',nargs=2);g.add_argument('--get',nargs=2)
a=p.parse_args()
vm='D:/Users/Administrator/Documents/Virtual Machines/Ubuntu 64 位/Ubuntu 64 位.vmx'
base=['C:/Program Files (x86)/VMware/VMware Workstation/vmrun.exe','-gu','ma','-gp',os.environ['Q10_BUILD_PASSWORD']]
def run(args):
    x=subprocess.run(base+args,capture_output=True)
    if x.returncode:raise RuntimeError(x.stdout.decode(errors='replace')+x.stderr.decode(errors='replace'))
    return x
if a.put:
    run(['copyFileFromHostToGuest',vm,str(Path(a.put[0]).resolve()),a.put[1]])
    print('VMware Tools upload complete')
elif a.get:
    target=Path(a.get[1]).resolve();target.parent.mkdir(parents=True,exist_ok=True)
    run(['copyFileFromGuestToHost',vm,a.get[0],str(target)])
    print('VMware Tools download complete')
else:
    token='vix-command-'+uuid.uuid4().hex[:10]
    guest='/home/ma/q10-kernel612/out/'+token
    script='('+a.command+') > '+guest+'.log 2>&1\nr=$?\nprintf "%s\\n" "$r" > '+guest+'.exit\n'
    run(['runScriptInGuest',vm,'/bin/sh',script])
    target=ROOT/('out/'+token+'.log');status=ROOT/('out/'+token+'.exit')
    run(['copyFileFromGuestToHost',vm,guest+'.log',str(target)])
    run(['copyFileFromGuestToHost',vm,guest+'.exit',str(status)])
    sys.stdout.buffer.write(target.read_bytes());sys.stdout.buffer.flush()
    sys.exit(int(status.read_text().strip()))
