"""Replay Lab91's ARM BusyBox shell on isolated files. No hardware/uci writes."""
from pathlib import Path
import sys
import re
import subprocess
import tempfile

base = Path(__file__).resolve().parents[2]
root = Path(sys.argv[1]) if len(sys.argv)>1 else Path((base / 'out/lab91/last').read_text().strip()) / 'root'
shell = ['qemu-aarch64', '-L', root, root/'bin/busybox', 'sh', '-s']


def run(name, before, *args):
    s = (root / name).read_text()
    s = re.sub(r'/(sys|tmp|var|etc)/', lambda m: str(d) + m[0], s)
    s = s.replace('. /usr/share/libubox/jshn.sh', ':')
    result = subprocess.run(shell + list(args), input=before + '\n' + s, text=True,
                            cwd=d, capture_output=True, timeout=5)
    assert result.returncode == 0, (name, result.stderr, result.stdout)
    return result.stdout


with tempfile.TemporaryDirectory() as temp:
    d = Path(temp)
    p = d / 'sys/bus/i2c/devices/4-005b/q10_power'
    for sub in [p, d/'sys/class/udc/mtu3', d/'etc/config', d/'sys/class/net/br-lan/bridge']:
        sub.mkdir(parents=True)
    (d/'etc/config/q10usb').touch()
    mock = '''
uname(){ echo 6.12.118-q10-openwrt-nvmex-P20-Lab91; }
uci(){
 case "$1" in
 -q) echo "$test_mode";;
 set) echo "$2" > saved;;
 commit) true;;
 *) exit 90;;
 esac
}
json_load(){ true; }
json_get_var(){ mode=$test_mode; }
test_mode=host
'''
    fake = d / 'q10-usb-config'
    fake.write_text('#!/bin/sh\necho "gadget $1"\n')
    fake.chmod(0o755)
    mock = 'PATH="$PWD:$PATH"\n' + mock
    assert 'q10-charge-p16' not in (root/'etc/init.d/q10-services').read_text()
    assert not (root/'etc/rc.d/S16q10-p16-sink').is_symlink()
    assert 'negotiate' not in (root/'usr/sbin/q10-charge-p16').read_text()
    (d/'tmp/q10').mkdir(parents=True, exist_ok=True)
    print('PASS exclusive direct kernel control')
    for profile in ['lab73', 'lab37']:
        (p/'port').write_text(f'profile=p16\ncompat={profile}\ndata_host=1\nsink_host=1\nready=0\n')
        (p/'data_mode').touch()
        for mode, expected in [('auto',0), ('rndis',1), ('ecm',1), ('ncm',1), ('host',2), ('dock',3)]:
            (d/'tmp/q10/usb-boot').unlink(missing_ok=True)
            (p/'negotiate').write_text('untouched')
            got = run('usr/sbin/q10-usb-up', mock + 'test_mode=' + mode)
            assert (p/'data_mode').read_text().strip() == str(expected)
            assert (got.strip() == 'gadget mtu3') == (mode not in ('host','dock'))
            assert (p/'negotiate').read_text() == 'untouched'
            if profile == 'lab37' or mode in ('host','dock'):
                run('usr/sbin/q10-charge-p16', mock + 'test_mode=' + mode)
                assert (p/'negotiate').read_text() == 'untouched'
        for target in ('host','dock'):
            assert '"ok":true' in run('usr/libexec/rpcd/q10', mock+'test_mode='+target,'call','usb_mode')
            assert (d/'saved').read_text().strip() == 'q10usb.main.mode='+target
            (d/'saved').unlink()
    for sample in ['profile=p16\ndata_host=1\n', 'presence=1\n', 'phase=busy\n', '']:
        (p/'port').write_text(sample)
        assert '"error"' in run('usr/libexec/rpcd/q10', mock+'test_mode=dock','call','usb_mode')
        assert not (d/'saved').exists()
    (p/'port').write_text('profile=p16\ndata_host=1\n')
    (d/'tmp/q10/usb-boot').write_text('dock\n')
    assert 'gadget mtu3' in run('usr/sbin/q10-usb-up', mock+'test_mode=dock')
    assert (d/'tmp/q10/usb-boot').read_text().strip() == 'rndis'
    assert (p/'data_mode').read_text().strip() == '1'
    (p/'data_mode').unlink()
    for sample in ['profile=p16\nphase=p16\n','phase=busy\n','']:
        (p/'port').write_text(sample)
        assert '"error"' in run('usr/libexec/rpcd/q10', mock, 'call', 'usb_mode')
        assert not (d/'saved').exists()
    (p/'port').write_text('profile=p16\nready=1\n')
    (d/'tmp/q10/usb-boot').write_text('host\n')
    assert 'gadget mtu3' in run('usr/sbin/q10-usb-up', mock)
    assert (d/'tmp/q10/usb-boot').read_text().strip() == 'rndis'
    for compat,base,supply,mv,presence,expected in [
        ('lab73',1,0,5000,0,'base-5v'),('lab37',1,0,5000,0,'base-5v'),
        ('lab37',1,1,9000,0,'verified-9v'),('lab37',0,0,5000,-1,'direct-unconfirmed'),
        ('lab73',0,0,5000,1,'direct-unconfirmed'),('lab37',1,0,9000,0,'direct-unconfirmed')]:
        (p/'port').write_text(f'profile=p16\ncompat={compat}\npresence={presence}\nsupply_ok={supply}\nsink_mv={mv}\nbase_ok={base}\n')
        assert run('usr/sbin/q10-wait-power','sleep(){ :; }').strip()==expected
    (p/'port').write_text('presence=1\n')
    assert run('usr/sbin/q10-wait-power','sleep(){ :; }').strip()=='battery'
    print('PASS direct 5V base, 9V verification, unknown and ordinary RF handoff')
    # The real bridge script must require a host marker, USB path, allowed
    # driver and an interface without an existing master.
    for name, driver in [('eth0','r8152'), ('eth1','ax88179_178a'), ('eth2','unknown')]:
        port = d/'sys/class/net'/name
        real = d/'sys/devices/11201000.usb/usb3'/name
        port.mkdir()
        real.mkdir(parents=True)
        (port/'device').symlink_to(real)
        (real/'driver').symlink_to(d/'drivers'/driver)
    (d/'sys/class/net/eth1/master').symlink_to(d/'other')
    net = '''
ip(){ echo "$@"; }
ubus(){ :; }
logger(){ :; }
'''
    assert not run('usr/sbin/q10-host-lan', net)
    (d/'tmp/q10/host-boot').touch()
    assert run('usr/sbin/q10-host-lan', net).splitlines() == [
        'link set dev eth0 up', 'link set dev eth0 master br-lan']
print('PASS ARM BusyBox modes, RPC, P16 negotiation exclusion, old kernel fallback and USB LAN selection')
