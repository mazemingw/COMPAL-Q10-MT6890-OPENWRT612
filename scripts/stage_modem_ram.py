"""Stage verified Q10 private data into RAM over a pinned SSH connection.

No flash, reboot or real storage device is opened. Optional --start invokes the
reviewed one-shot modem start script only after staging and verification.
"""
from pathlib import Path
import argparse, hashlib, json, os, shlex
import paramiko

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--host', default='192.168.77.1')
p.add_argument('--known-hosts', type=Path, required=True)
p.add_argument('--evidence-dir', type=Path, required=True)
p.add_argument('--start', action='store_true')
p.add_argument('--kernel', choices=['modem2','modem3'], default='modem3')
a = p.parse_args()
a.evidence_dir.mkdir(parents=True, exist_ok=True)
client = paramiko.SSHClient()
client.load_host_keys(str(a.known_hosts.resolve()))
client.set_missing_host_key_policy(paramiko.RejectPolicy())
client.connect(a.host, username='root', password=os.environ['Q10_SSH_PASSWORD'],
               look_for_keys=False, allow_agent=False, timeout=10)
records = []

def command(text, timeout=30):
    _, stdout, stderr = client.exec_command(text, timeout=timeout)
    out, err = stdout.read().decode(errors='replace'), stderr.read().decode(errors='replace')
    rc = stdout.channel.recv_exit_status()
    records.append(dict(command=text, status=rc, stdout=out, stderr=err))
    (a.evidence_dir/'ram-stage-private.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    if rc:
        raise RuntimeError('Remote step failed; see local evidence, exit '+str(rc))
    return out

def upload(local, remote):
    data = local.read_bytes()
    stdin, stdout, stderr = client.exec_command('umask 077; cat > '+shlex.quote(remote), timeout=120)
    for offset in range(0, len(data), 65536):
        stdin.write(data[offset:offset+65536])
    stdin.flush()
    stdin.channel.shutdown_write()
    err = stderr.read().decode(errors='replace')
    if stdout.channel.recv_exit_status():
        raise RuntimeError('Upload failed: '+err)
    digest = hashlib.sha256(data).hexdigest()
    assert command('sha256sum '+shlex.quote(remote)).split()[0] == digest

try:
    assert command('uname -r').strip() == '6.12.118-q10-openwrt-'+a.kernel
    command("test ! -e /tmp/q10-cell && grep -q ' /tmp tmpfs ' /proc/mounts && test \"$(cat /sys/kernel/ccci/boot | cut -c5)\" = 0")
    # Reject a partial or different private archive before transferring anything.
    payload = ROOT/'out/modem-data/q10-modem-ram-private.tar.gz'
    assert hashlib.sha256(payload.read_bytes()).hexdigest() == 'c67e71fe243b4c83a56be199a971e9b7cc16048361b2fc3b8ac003d84a953f5a'
    upload(payload, '/tmp/q10-modem-ram-private.tar.gz')
    command('tar -xzf /tmp/q10-modem-ram-private.tar.gz -C /tmp && cd /tmp/q10-cell && sha256sum -c SHA256SUMS > /tmp/q10-cell-payload-check.log', 90)
    upload(ROOT/'out/modem-data/q10-vendor-md.tar.gz', '/tmp/q10-vendor-md.tar.gz')
    command('tar -xzf /tmp/q10-vendor-md.tar.gz -C /tmp/q10-cell/root && mkdir -p /tmp/q10-cell/root/vendor/firmware')
    # Original public operator database; keep it inside the isolated RAM root.
    upload(ROOT/'out/modem-data/default_apn.json', '/tmp/q10-cell/root/etc/default_apn.json')
    command("test ! -e /tmp/q10-cell/root/etc/config/network && printf '%s\\n' \"config interface 'wan'\" \" option proto 'mipc'\" \" option apn 'cbnet'\" \" option auto_conf '0'\" > /tmp/q10-cell/root/etc/config/network")
    extra=ROOT/'out/modem-data/q10-modem-extra-new-only.tar.gz'
    extra_manifest=json.loads((ROOT/'out/modem-data/modem-extra-new-only-manifest.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(extra.read_bytes()).hexdigest()==extra_manifest['archive_sha256']
    for name in extra_manifest['files']:
        command('test ! -e '+shlex.quote('/tmp/q10-cell/root'+name))
    upload(extra, '/tmp/q10-modem-extra.tar.gz')
    command('tar -xzf /tmp/q10-modem-extra.tar.gz -C /tmp/q10-cell/root')
    for name in ['q10-modem-ram-setup', 'q10-modem-devices-bind', 'q10-modem-ram-start']:
        upload(ROOT/'port/modem1'/name, '/tmp/'+name)
        command('sh -n /tmp/'+name)
    command('sh /tmp/q10-modem-ram-setup && sh /tmp/q10-modem-devices-bind', 60)
    print('Q10_MODEM_RAM_STAGED_AND_VERIFIED')
    if a.start:
        if a.kernel == 'modem3':
            command('q10-modem-pmic-probe', 30)
            command('set -- /sys/bus/spmi/devices/*/q10_rf/status; test "$#" = 1 && grep -q "chip=3030" "$1" && echo 1 > "${1%status}apply" && cat "$1"', 30)
        try:
            print(command('sh /tmp/q10-modem-ram-start', 115).strip())
        finally:
            # Preserve the final state and calibration checks even on a timeout.
            command('cat /sys/kernel/ccci/boot; cd /tmp/q10-cell && sha256sum -c PROTECTED.SHA256SUMS > /tmp/q10-cell-protected-final.log')
finally:
    client.close()
