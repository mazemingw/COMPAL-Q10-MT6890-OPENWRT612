"""Run the shipped early init snippet with the actual static ARM BusyBox."""
import subprocess, sys, tempfile, os
from pathlib import Path
k=Path(sys.argv[1])
shell=k.parent/'early/busybox'
script=Path(__file__).with_name('early.sh').read_text()
assert script.strip() in (shell.parent/'init').read_text()
assert script.strip().encode() in (k/'usr/initramfs_data.cpio').read_bytes()
factory=(Path(sys.argv[2])/'etc/config/q10usb').read_text()
with tempfile.TemporaryDirectory() as t:
    d=Path(t)
    p=d/'sys/bus/i2c/devices/4-005b/q10_power'
    p.mkdir(parents=True)
    cfg=d/'new_root/etc/config/q10usb'
    recovery=d/'new_root/etc/q10/usb2-recovery'
    cfg.parent.mkdir(parents=True)
    recovery.parent.mkdir()
    for ctrl in ('profile=p16\ncompat=lab37\n','profile=p16\ncompat=lab73\n','ready=0\n'):
        (p/'port').write_text(ctrl)
        for original,custom in enumerate((factory,'',factory+" option fastcharge '0'\n",factory.replace('auto','host'),factory.replace('auto','dock'),None)):
            if custom is None:cfg.unlink(missing_ok=True)
            else:cfg.write_text(custom)
            for recover in (0,1):
                if recover:recovery.touch()
                else:recovery.unlink(missing_ok=True)
                (p/'negotiate').write_text('none')
                cmd=script.replace('/sys/',t+'/sys/').replace('/new_root/',t+'/new_root/')
                subprocess.run(['qemu-aarch64',shell,'sh','-s'],input=cmd,text=True,check=True)
                val=(p/'negotiate').read_text().strip()
                assert val==('none' if ctrl.startswith('profile') else 'defer' if original or recover else 'early-auto'),(ctrl,custom,recover,val)
print('PASS 36 initramfs cases: default, overrides, missing config, recovery, P16, Lab37')
