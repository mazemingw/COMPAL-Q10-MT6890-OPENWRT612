"""Run commands or transfer files on the Ubuntu build host. No saved password."""
from pathlib import Path
import argparse
import getpass
import os
import sys
import paramiko

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host', default='192.168.66.158')
    p.add_argument('--user', default='ma')
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--command')
    g.add_argument('--put', nargs=2, metavar=('LOCAL', 'REMOTE'))
    g.add_argument('--get', nargs=2, metavar=('REMOTE', 'LOCAL'))
    args = p.parse_args()
    client = paramiko.SSHClient()
    known = ROOT / 'evidence/build-host/known_hosts'
    known.parent.mkdir(parents=True, exist_ok=True)
    if known.exists():
        client.load_host_keys(str(known))
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(args.host, username=args.user,
                   password=os.environ.get('Q10_BUILD_PASSWORD') or getpass.getpass(),
                   timeout=10, look_for_keys=False, allow_agent=False)
    client.save_host_keys(str(known))
    try:
        if args.put or args.get:
            with client.open_sftp() as s:
                if args.put:
                    s.put(*args.put)
                else:
                    Path(args.get[1]).parent.mkdir(parents=True, exist_ok=True)
                    s.get(*args.get)
            print('Transfer complete')
        else:
            _, stdout, stderr = client.exec_command(args.command, timeout=1200)
            # Poll both streams to avoid channel-window deadlocks on long output.
            channel = stdout.channel
            import time
            while True:
                if channel.recv_ready():
                    sys.stdout.buffer.write(channel.recv(65536)); sys.stdout.buffer.flush()
                if channel.recv_stderr_ready():
                    sys.stderr.buffer.write(channel.recv_stderr(65536)); sys.stderr.buffer.flush()
                if channel.exit_status_ready() and not channel.recv_ready() and not channel.recv_stderr_ready():
                    break
                time.sleep(0.05)
            return channel.recv_exit_status()
    finally:
        client.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
