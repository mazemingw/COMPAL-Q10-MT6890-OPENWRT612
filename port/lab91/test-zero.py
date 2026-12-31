"""Run the ARM64 logger and its LuCI reader in a disposable fake filesystem."""
import csv, json, subprocess as sp, tempfile, time, signal, sys, os
from pathlib import Path
src=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    def path(s):
        f=d/s
        f.parent.mkdir(parents=True,exist_ok=True)
        return f
    dt=path('proc/device-tree/i2c@11c44000/charger@5b/compatible')
    tele=path('sys/bus/i2c/devices/4-005b/q10_power/telemetry')
    boot=path('proc/sys/kernel/random/boot_id')
    boot.write_text('11111111-1111-1111-1111-111111111111\n')
    log=path('etc/q10/zero-voltage.csv')
    mark=path('tmp/q10-zero-started')
    def write(s='',v=3250000,err=0):
        tele.write_text(f"vbat_uv={v}\ncell_50e=1\nboard_mode=0\nadc_error={err}\nstatus=2\nestimated_uv=3300000\n{s}\n")
    def rows():
        return list(csv.DictReader(log.read_text().splitlines())) if log.exists() else []
    def wait(cond):
        for _ in range(120):
            if cond():return
            time.sleep(.05)
        raise AssertionError(rows()[-2:])
    # Change paths and the sampling interval only.
    c=(src/'zero.c').read_text().replace('sleep(5)','usleep(120000)')
    sp.run(['aarch64-linux-gnu-gcc','-O2','-static','-Wall','-Werror',f'-DPREFIX="{d}"','-x','c','-','-o',d/'test'],input=c,text=True,check=True)
    def launch():
        return sp.Popen(['qemu-aarch64',d/'test'])
    write('soc_50e=0')
    for name in ('p16legacy','p16-lab37','unknown'):
        dt.write_bytes(('compal,q10-rt9467-'+name+'\0').encode())
        assert launch().wait(3)==0 and not log.exists()
    dt.write_bytes(b'compal,q10-rt9467-telemetry\0')
    write('gauge_soc=0')
    p=launch()
    try:
        for state in ['gauge_soc=0','soc_50e=1','soc_50e=x','soc_50e=0\nadc=0']:
            write(state,err=int('adc=' in state))
            time.sleep(.22)
            assert not log.exists() and not mark.exists()
        write('soc_50e=0')
        wait(lambda:len(rows())>=2)
        assert rows()[0]['event']=='zero' and rows()[0]['vbat_uv']=='3250000'
        write('soc_50e=1',3400000)
        wait(lambda:rows()[-1]['soc_50e']=='1')
        p.kill()
        p.wait(3)
        with log.open('a') as f:f.write('partial')
        p=launch()
        wait(lambda:'partial' not in log.read_text())
        p.terminate()
        assert p.wait(3)==0 and rows()[-1]['event']=='stop'
        assert all(len(v)==14 and None not in v and v['boot_id'].startswith('1111') for v in rows())
        mark.unlink()
        before=log.read_bytes()
        boot.write_text('22222222-2222-2222-2222-222222222222\n')
        p=launch()
        time.sleep(.4)
        assert log.read_bytes()==before
        with log.open('ab') as f:f.write(b'\n'*(524288-len(before)))
        write('soc_50e=0',3200000)
        old=Path(str(log)+'.1')
        wait(lambda:old.exists() and rows() and rows()[0]['boot_id'].startswith('2222'))
        p.terminate()
        assert p.wait(3)==0 and old.stat().st_size==524288
    finally:
        if p.poll() is None:p.kill();p.wait()
    lua=(root/'usr/lib/q10/zero.lua').read_text().replace("'/proc/",f"'{d}/proc/").replace("'/etc/",f"'{d}/etc/")
    (d/'read.lua').write_text(lua)
    def read(part):
        env=dict(os.environ,LUA_CPATH=str(root)+'/usr/lib/lua/?.so;;')
        out=sp.check_output(['qemu-aarch64','-L',root,root/'usr/bin/lua5.1',d/'read.lua'],env=env,input=json.dumps(dict(part=part)),text=True)
        return json.loads(out)
    assert read(-1)['error'] and read(32)['error']
    assert read(16)['data']==log.read_text() and read(0)['data']==old.read_text()[:32768]
    dt.write_bytes(b'compal,q10-rt9467-p16legacy\0')
    assert read(16)['error']
    assert (root/'etc/rc.d/S16q10-zero').is_file() and (root/'etc/rc.d/K85q10-zero').is_file()
    assert 'power_zero' in json.loads((root/'usr/share/rpcd/acl.d/luci-app-q10.json').read_text())['luci-app-q10']['read']['ubus']['q10']
print('PASS zero log ARM64 50E only, no direct, bad ADC, rebound, SIGKILL, restart, stop, reboot, rotation and Lua export')
