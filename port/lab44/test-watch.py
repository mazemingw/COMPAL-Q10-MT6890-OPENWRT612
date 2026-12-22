"""Test the UBI readback with ARM64 ash and Lua. No running device needed."""
from pathlib import Path
import json, os, subprocess, tempfile
src = Path(__file__).resolve().parent
build = Path(Path('out/lab44/last').read_text().strip())
r = build/'root'
image = next((build/'check').glob('*/rootfs'))
qemu = ['qemu-aarch64','-L',str(r)]
watch = (image/'usr/libexec/q10-ui-watch').read_text()
assert watch == (src/'q10-ui-watch').read_text()
assert '/etc/init.d/rpcd' not in watch
assert (image/'etc/config/luci').read_bytes() == (r/'etc/config/luci').read_bytes()
assert "option sessiontime '3600'" in (image/'etc/config/luci').read_text()
assert 'flow_summary' in json.loads((image/'usr/share/rpcd/acl.d/luci-app-q10.json').read_text())['luci-app-q10']['read']['ubus']['q10']
assert 'rpcd restart' not in (image/'usr/lib/lua/luci/controller/passwall.lua').read_text()
assert 'q10-ui-watch' in (image/'etc/init.d/q10-services').read_text()
assert 'script_timeout=60' in (image/'etc/uci-defaults/luci-openclash').read_text()
assert 'max_requests=12' in (image/'etc/uci-defaults/luci-app-passwall').read_text()
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    script=watch.split('while sleep 5; do')[0]
    script=script.replace('/proc/uptime',str(tmp/'uptime')).replace('/proc/net/tcp',str(tmp/'tcp'))
    script=script.replace('/etc/init.d/uhttpd restart','restarts=$((restarts+1))')
    script+=r'''
set -u
note(){ echo "$*"; }
rpcid=50; httpid=100; success=1; eligible=1; backend=1; restarts=0
pidof(){ case "$1" in rpcd) echo "$rpcid";;uhttpd) echo "$httpid";;esac; }
probe(){ test "$success" = 1; }
stock(){ test "$eligible" = 1; }
ubus(){ test "$backend" = 1; }
awk(){ /usr/bin/awk "$@"; }
# low volume: no probe failures without an actual listener backlog
at(){ echo "$1.0 0.0" >uptime; check; }
assert_eq(){ [ "$1" = "$2" ] || { echo "expected $2, got $1";exit 1; }; }
: >tcp
at 20;assert_eq "$armed" 1
success=0;at 25;at 30;at 35;assert_eq "$bad" 0
echo '1: 00000000:0050 00000000:0000 0A 00000000:0000003B' >tcp
at 40;at 45;assert_eq "$bad" 2
success=1;at 50;assert_eq "$bad" 0
success=0;at 55;at 60;rpcid=51;at 65;assert_eq "$restarts" 0
httpid=101;at 70;assert_eq "$armed" 0
success=1;at 135;assert_eq "$armed" 1
backend=0;success=0;at 140;at 145;at 150;assert_eq "$restarts" 0
backend=1;at 155;at 160;at 165;assert_eq "$restarts" 1
success=1;httpid=102;at 175;success=0;at 180;at 185;at 190
assert_eq "$restarts" 1
success=1;at 770;eligible=0;success=0;at 775;at 780;at 785
assert_eq "$restarts" 1
echo 'PASS static HTTP queue, transient timeout, PID changes, backend, rate limit, non-default listener'
'''
    (tmp/'test.sh').write_text(script)
    subprocess.run(qemu+[str(r/'bin/busybox'),'ash','test.sh'],check=True,cwd=tmp)
    lua=(image/'usr/lib/q10/q10-radio.lua').read_text()
    (tmp/'test.lua').write_text('local radio=(function()\n'+lua+'\nend)()\n'+(src/'test-overview.lua').read_text())
    env=dict(os.environ,LUA_PATH=str(r/'usr/lib/lua/?.lua'),LUA_CPATH=str(r/'usr/lib/lua/?.so'))
    subprocess.run(qemu+[str(r/'usr/bin/lua5.1'),str(tmp/'test.lua')],check=True,env=env)
