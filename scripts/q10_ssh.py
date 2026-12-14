"""Operate the pinned, direct-USB Q10 connection; binary transfer without SFTP."""
from pathlib import Path
import argparse,paramiko,sys
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--command');g.add_argument('--run',type=Path);g.add_argument('--put',nargs=2);g.add_argument('--get',nargs=2);p.add_argument('--timeout',type=int,default=45);p.add_argument('--host',choices=['192.168.77.1','192.168.78.1','192.168.79.1'],default='192.168.77.1');a=p.parse_args()
s=paramiko.SSHClient();s.load_host_keys(str(R/('evidence/live-known-hosts' if (R/'evidence/live-known-hosts').exists() else 'evidence/base-v1/live/known_hosts')))
if a.host!='192.168.77.1':
 for kind,key in s.get_host_keys()['192.168.77.1'].items():s.get_host_keys().add(a.host,kind,key)
s.set_missing_host_key_policy(paramiko.RejectPolicy());s.connect(a.host,username='root',password='password',timeout=8,look_for_keys=False,allow_agent=False)
try:
 if a.put:
  local,remote=a.put;assert remote.startswith('/') and "'" not in remote
  i,o,e=s.exec_command("cat > '"+remote+"'",timeout=a.timeout)
  with Path(local).open('rb') as f:
   while b:=f.read(131072):i.write(b)
  i.flush();i.channel.shutdown_write();code=o.channel.recv_exit_status();sys.stdout.buffer.write(e.read())
 elif a.get:
  remote,local=a.get;assert remote.startswith('/') and "'" not in remote
  _,o,e=s.exec_command("cat '"+remote+"'",timeout=a.timeout);target=Path(local);target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('wb') as f:
   while b:=o.read(131072):f.write(b)
  code=o.channel.recv_exit_status();sys.stdout.buffer.write(e.read())
 else:
  command=a.command if a.command else a.run.read_text(encoding='utf-8')
  _,o,e=s.exec_command(command,timeout=a.timeout);sys.stdout.buffer.write(o.read());sys.stdout.buffer.write(e.read());code=o.channel.recv_exit_status()
finally:s.close()
sys.exit(code)
