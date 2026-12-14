"""Read-only Q10 capture. Password comes from Q10_SSH_PASSWORD or a prompt."""
from pathlib import Path
import argparse
import getpass
import hashlib
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
# This device's Dropbear only offers ssh-rsa; keep compatibility local.
sys.path.insert(0, str(ROOT / 'tools/ssh-compat'))
import paramiko


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='192.168.2.1')
    parser.add_argument('--user', default='root')
    args = parser.parse_args()
    dest = ROOT / 'evidence/live'
    dest.mkdir(parents=True, exist_ok=True)
    client = paramiko.SSHClient()
    known = dest / 'known_hosts'
    if known.exists():
        client.load_host_keys(str(known))
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(args.host, username=args.user,
                   password=os.environ.get('Q10_SSH_PASSWORD') or getpass.getpass(),
                   timeout=10, auth_timeout=10, look_for_keys=False, allow_agent=False)
    client.save_host_keys(str(known))
    records = {}

    def capture(name, command, binary=False, optional=False):
        _, stdout, stderr = client.exec_command(command, timeout=90)
        data, err = stdout.read(), stderr.read()
        code = stdout.channel.recv_exit_status()
        records[name] = {'command': command, 'exit_code': code, 'stderr': err.decode(errors='replace')}
        if code and optional:
            print(name, 'unavailable:', err.decode(errors='replace').strip())
            return b''
        (dest / name).write_bytes(data if binary else data + b'\nSTDERR:\n' + err)
        records[name]['sha256'] = hashlib.sha256((dest / name).read_bytes()).hexdigest()
        print(name, len(data), 'exit', code, flush=True)
        return data

    try:
        capture('system.txt', 'uname -a; cat /etc/openwrt_release; cat /proc/cmdline; cat /proc/mtd; cat /proc/mounts')
        mtd = capture('mtd.txt', 'cat /proc/mtd')
        capture('hardware.txt', 'cat /proc/cpuinfo; cat /proc/iomem; cat /proc/interrupts; lsmod; '
                'for d in /sys/bus/pci/devices/*; do echo "$d"; cat "$d/vendor" "$d/device" "$d/class"; readlink "$d/driver"; done')
        capture('boot-log.txt', 'dmesg')
        capture('dt-tools.txt', 'ls -l /sys/firmware/fdt /proc/config.gz /sys/firmware/devicetree/base; '
                'command -v dtc; command -v tar; command -v sha256sum')
        capture('storage.txt', 'ubinfo -a; cat /sys/class/mtd/mtd0/type; cat /sys/class/mtd/mtd0/writesize; '
                'cat /sys/class/mtd/mtd0/oobsize; cat /sys/class/mtd/mtd0/erasesize; cat /proc/partitions; '
                'ls -l /dev/ccci* /dev/ttyUSB* /dev/mipc* /lib/modules; cat /etc/board.json')
        capture('wifi.txt', 'find /lib/firmware -type f; cat /sys/module/moal/parameters/*; '
                'find /lib/modules -type f; ls -l /etc/init.d/*wifi*; '
                'for d in /sys/class/net/*; do echo "$d"; readlink "$d/device/driver"; done')
        capture('running.dtb', 'cat /sys/firmware/fdt', binary=True, optional=True)
        capture('config.gz', 'cat /proc/config.gz', binary=True, optional=True)
        capture('device-tree.tar', 'tar -C /sys/firmware/devicetree/base -cf - .', binary=True)
        for number, size, label in re.findall(rb'mtd(\d+): ([0-9a-f]+) [0-9a-f]+ "(boot_[ab])"', mtd):
            data = capture(label.decode() + '.img', 'cat /dev/mtd' + number.decode(), binary=True)
            assert len(data) == int(size, 16), 'Short MTD read'
        records['ssh_host_key_sha256'] = hashlib.sha256(client.get_transport().get_remote_server_key().asbytes()).hexdigest()
    finally:
        client.close()
        (dest / 'capture.json').write_text(json.dumps(records, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
