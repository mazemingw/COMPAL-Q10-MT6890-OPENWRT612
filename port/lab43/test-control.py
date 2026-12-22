import tempfile,subprocess
from pathlib import Path
s=Path('port/lab43/ppe-control').read_text().split('\ncase "\x24{1:-}"')[0]
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 for k,v in [('/sys/kernel/ccci/boot','boot'),('/tmp/q10/md-exception','exception'),('/etc/q10/md-reboot.used','guard'),('/proc/q10_ppe_status','status'),('/proc/q10_ppe_enable','control'),('/tmp/q10-ppe-mode','mode'),('/sys/class/net/ccmni2','cell'),('/sys/class/net/br-lan/carrier','lan')]:
  s=s.replace(k,str(d/v))
 test=r'''
enabled=0; sw=1; hw=0; mode=sw; ver=43; link=1; count=1001; phase=4; err=0; hard=0; cool=0; stall=0; ret=0; bind=0; rx=0
proxy=0
uci(){ case "$3" in openclash.config.enable) echo "$proxy";; firewall.q10ppe.enabled) echo "$enabled";; *flow_offloading_hw) echo "$hw";; *flow_offloading) echo "$sw";; esac; }
nft(){
 case "$mode" in
  none) return 1;;
  hw) echo 'flags offload';;
  sw) if [ "$2" = chain ];then echo 'flow add @ft';else echo 'devices = { "br-lan", "ccmni2" }';fi;;
 esac
}
touch cell control
pidof(){ [ "$services" = 1 ]; }
services=1
echo "md1:4 | md2:n/a" >boot
expect(){
 echo "$link" >lan
 echo "flow_stalls=$stall sw_return=900 wait_timeout=$ret stage=$phase errno=$err med_ready=1 bridge_ifindex=32 binding_enabled=1 lab=$ver paused=0 hard_drop=$hard med_consumed=$count nonhost=0 bid_mismatch=0 med_rejected=0 cooldown=$cool edma_rx=$rx bind_transitions=$bind" >status
 tick
 [ "$(cat mode)" = "$1" ] && [ "$(cat control)" = "$2" ] || { echo "wanted $1 $2 got $(cat mode) $(cat control)";exit 1; }
}
expect disabled 0
enabled=1;ver=28;expect missing 0
ver=43;count=40;expect warmup 0
count=1100;phase=2;expect starting 1
phase=4;expect active 1
cool=2;expect cooldown 0
cool=0;expect active 1
link=0;expect link 0
link=1;mode=none;expect firewall 0
mode=hw;expect firewall 0
mode=sw;expect active 1
proxy=1;expect proxy 0
proxy=0;expect active 1
bind=12;rx=555;expect active 1
bind=13;for i in 1 2 3 4;do expect active 1;done;expect no_rx 0
rx=800;for i in 1 2 3 4 5 6 7 8 9;do expect no_rx 0;done;expect active 1
for id in 14 15;do
 bind=$id;for i in 1 2 3 4;do expect active 1;done
 n=10; if [ "$id" = 15 ];then n=20;fi
 while [ "$n" -gt 0 ];do expect no_rx 0;n=$((n-1));done
 expect active 1
done
bind=16;for i in 1 2 3 4;do expect active 1;done
n=40;while [ "$n" -gt 0 ];do expect stalled 0;n=$((n-1));done
expect active 1
rx=900;expect active 1;[ "$strikes" = 0 ] || exit 1
enabled=0;expect disabled 0
enabled=1;expect active 1
stall=1;rx=950
for _ in 1 2 3 4 5 6 7 8 9 10;do expect flow_stall 0;done
expect active 1
ret=12;for _ in 1 2 3 4;do expect active 1;done
for _ in 1 2 3 4 5 6 7 8 9 10;do expect wait_stall 0;done
expect active 1
ret=18;expect active 1
rx=1100;for _ in 1 2 3 4 5 6;do expect active 1;done
hard=1;expect driver 0
hard=0;expect driver 0
hw=1;expect disabled 0
hw=0;sw=0;expect disabled 0
sw=1;expect active 1
services=0;expect link 0
services=1;expect active 1
echo "md1:5 | md2:n/a" >boot;expect link 0
echo "md1:4 | md2:n/a" >boot;expect active 1
touch exception;expect modem 0
rm exception;expect modem 0
enabled=0;expect disabled 0
touch guard;enabled=1;expect modem 0
rm guard;enabled=0;expect disabled 0
enabled=1;expect active 1
err=-5;expect driver 0
echo 'Controller mode, startup, link loss, cooldown, hard fault and stale RX OK'
'''
 subprocess.run(['sh','-s'],input=s+'\n'+test,cwd=d,text=True,check=True)
