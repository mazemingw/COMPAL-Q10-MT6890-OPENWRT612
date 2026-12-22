"""Exercise the packaged ARM64 shell, jshn and jsonfilter with fake devices."""
import json, os, subprocess, tempfile, time
from pathlib import Path
root=Path(Path("out/lab38/last").read_text().strip())/"root"
ash=["qemu-aarch64","-L",str(root),str(root/"bin/busybox"),"ash"]
acl=json.loads((root/"usr/share/rpcd/acl.d/luci-app-q10.json").read_bytes())["luci-app-q10"]
for method in ("sms_page","port_summary","battery_summary","usb_status","ports"):
 assert method in acl["read"]["ubus"]["q10"]
assert "net.core.rmem_max=2097152" in (root/"etc/sysctl.d/92-q10-traffic.conf").read_text()
assert "netlink_buffer_size 2097152" in (root/"etc/config/nlbwmon").read_text()
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 env=dict(os.environ,PATH=tmp+":"+os.environ["PATH"])
 def mock(name,script):
  p=d/name
  p.write_text("#!/bin/sh\n"+script+"\n")
  p.chmod(0o755)
 for name in ("jsonfilter","jshn"):
  mock(name,f'exec qemu-aarch64 -L {root} {root}/usr/bin/{name} "$@"')
 mock("uci","echo auto")
 mock("dmesg",f"echo read >> {d}/log; echo 'Lab38 OTG event'")
 mock("q10-txpower",f'echo "$1" >> {d}/iw; echo "power $1"')
 mock("lua",f'''echo "power" >> {d}/adc
sleep 0.5
echo '{{"vbus_uv":0}}' ''')
 sys=d/"sys/bus/i2c/devices/4-005b/q10_power"
 sys.mkdir(parents=True)
 (sys/"port").write_text("role=device\nphase=data\n")
 (sys/"telemetry").write_text("vbus_uv=4900000\n")
 (d/"nf_conntrack").write_text("a [HW_OFFLOAD]\nb [OFFLOAD]\nc [OFFLOAD]\n")
 (d/"uptime").write_text("100.00 0.00\n")
 def script(path):
  return (root/path).read_text().replace('/usr/share/libubox',str(root)+'/usr/share/libubox').replace('/tmp/q10',tmp+'/q10').replace('/sys/',tmp+'/sys/').replace('/proc/net/nf_conntrack',tmp+'/nf_conntrack').replace('/proc/uptime',tmp+'/uptime')
 ports=d/"ports"
 ports.write_text(script("usr/sbin/q10-ports"))
 mock("collect",f'echo "$1" >> {d}/count; exec {" ".join(ash)} {ports} "$1"')
 summary=d/"summary"
 summary.write_text(script("usr/libexec/q10-summary").replace('/usr/sbin/q10-ports','collect'))
 def call(method,cmd=summary):
  return json.loads(subprocess.check_output(ash+[cmd,method],env=env,timeout=6))
 def wait(path,stamp):
  for _ in range(100):
   if path.exists() and path.read_text().splitlines()[0]==str(stamp):return
   time.sleep(.04)
  raise AssertionError(path)
 cache=d/"q10/summary"
 for n in range(3):
  assert call("battery_summary")=={"busy":True}
 assert call("port_summary")=={"busy":True}
 wait(cache/"ports",100); wait(cache/"battery",100)
 assert call("battery_summary")["sample"]["vbus_uv"]==0
 assert (d/"adc").read_text().splitlines()==["power"]
 p=call("port_summary")["sample"]
 assert p["sw"]==2 and p["hw"]==1 and p["mode"]=="offline",p
 assert "power_telemetry" not in p and not (d/"log").exists()
 (d/"uptime").write_text("105.00 0.00\n")
 assert call("port_summary")["age"]==5
 wait(cache/"ports",105)
 assert call("port_summary")["sample"]["stats_age"]==5
 assert (d/"count").read_text().splitlines()==["brief","brief"]
 assert (d/"iw").read_text().splitlines()==["uap0","muap0"]
 (d/"uptime").write_text("120.00 0.00\n")
 assert call("port_summary")=={"busy":True}
 wait(cache/"ports",120)
 assert len((d/"iw").read_text().splitlines())==4
 status=call("status",ports)
 assert status["vbus"]=="4900000" and "sw" not in status and not (d/"log").exists()
 assert "OTG event" in call("detail",ports)["usb_events"]
 print("PASS ARM64 brief/status/detail, cache expiry, concurrent readers, zero VBUS, ACL and accounting config")
