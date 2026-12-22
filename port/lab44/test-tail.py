"""Run the driver's admission, cooldown and fail-closed logic outside the kernel."""
from pathlib import Path
import subprocess,tempfile
s=Path('port/lab44/ppe')
src=(s/'q10-edma.inc').read_text()
assert src.index('path = qpeer(out, skb)') < src.index('qflow(skb, f, rx, NULL, &held)') < src.index('sent = q10_xmit_once(skb)')
for part in ['new_sip','new_dip','new_sport','new_dport','nf_ct_get_id(ct)','nf_ct_is_confirmed(ct)','!nf_ct_is_dying(ct)']:
 assert part in src
tests=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef long atomic64_t;
static unsigned long jiffies;
#define atomic64_inc(p) (++*(p))
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,v) ((x)=(v))
#define DEFINE_SPINLOCK(lock) int lock
#define spin_lock_bh(p) assert(++*(p)==1)
#define spin_unlock_bh(p) assert(--*(p)==0)
#define time_before(a,b) ((long)((a)-(b))<0)
#define msecs_to_jiffies(x) (x)
#define HZ 1000
#define FOE_4TB_SIZ 32768
enum { INVALID, UNBIND, BIND, FIN };
enum { TCP_CONNTRACK_ESTABLISHED=3, TCP_CONNTRACK_FIN_WAIT, TCP_CONNTRACK_CLOSE_WAIT,
       TCP_CONNTRACK_LAST_ACK, TCP_CONNTRACK_TIME_WAIT, TCP_CONNTRACK_CLOSE };
#define HIT_BIND_FORCE_TO_CPU 0x16
''' + (s/'tail.inc').read_text() + r'''
int main(void){
 struct q28_event e={.key=0x2c60,.reason=22,.sp=10,.path=2,.state=BIND,.tcp=TCP_CONNTRACK_ESTABLISHED};
 struct q28_recent *s=&q28_slots[e.key];
 q30_bind(e.key,99,2);
 q32_track(e.key,99,12345,8080,false,false);
 struct q28_event u={.key=77,.reason=22,.sp=10,.path=3,.state=BIND,.udp=true,.v6=true};
 q30_bind(77,11,3);
 assert(q28_admit(&q28_slots[77],&u,11,902,false,false));
 assert(!q28_slots[77].valid && !q28_slots[77].budget);
 u.state=FIN;assert(!q28_admit(&q28_slots[77],&u,11,902,true,true));
 u.state=BIND;assert(!q28_admit(&q28_slots[77],&u,10,902,true,true));
 assert(q32_serial==1 && q32_log[1].dport==8080);
 assert(q28_admit(s,&e,99,950,true,true));
 e.len=1434; q32_sent(&e); q32_sent(&e);
 assert(q32_log[1].frames==2 && q32_log[1].bytes==2868);
 q32_returned(e.key,100,true); assert(!q32_log[1].returned);
 q32_returned(e.key,99,true); assert(q32_log[1].established);
 struct q28_event old=e;
 assert(q28_admit(s,&e,99,1000,true,true));
 e.state=FIN;
 assert(!q28_admit(s,&e,98,1010,true,true));
 assert(!q28_admit(s,&e,99,1010,true,false));
 assert(!q28_admit(s,&e,99,2000,true,true));
 {
  struct q28_event x=e;
  struct q28_recent test=*s;
  x.tcp=TCP_CONNTRACK_FIN_WAIT;x.flags=16;x.pure_ack=true;x.len=66;
  assert(!q28_admit(&test,&x,88,1150,false,true));
  assert(!q28_admit(&test,&x,99,1150,false,false));
  assert(q28_admit(&test,&x,99,1150,false,true) && x.extended);
  q32_sent(&x);
  x.pure_ack=false;x.flags=24;x.len=90;x.data_bytes=24;x.seq=555;
  assert(q28_admit(&test,&x,99,1500,true,true) && x.extended);
  q32_sent(&x);q32_sent(&x);
  assert(q43_seq_repeat==1 && q43_ack==1 && q43_late_data==2 && q43_extended==3);
  assert(!q28_admit(&test,&x,99,2000,true,true) && x.drop_code==Q30_EXPIRED);
  x.pure_ack=true;
  assert(!q28_admit(&test,&x,99,2001,false,true) && x.drop_code==Q30_EXPIRED);
  assert(test.budget==510);
  x.pure_ack=false;
  assert(!q28_admit(&test,&x,99,1500,false,true) && x.drop_code==Q30_CONTROL);
 }
 e.path=1;assert(!q28_admit(s,&e,99,1010,true,true));e.path=2;
 e.key+=256;assert(!q28_admit(s,&e,99,1010,true,true));e.key-=256;
 e.reason=16;assert(!q28_admit(s,&e,99,1010,true,true));e.reason=22;
 e.tcp=99;assert(!q28_admit(s,&e,99,1010,true,true));
 e.tcp=TCP_CONNTRACK_CLOSE_WAIT;
 assert(!q28_admit(s,&e,99,1010,false,true) && e.soft);e.soft=false;
 jiffies=1020;
 e.tcp=TCP_CONNTRACK_ESTABLISHED;e.flags=16;e.len=1434;
 for(int i=0;i<512;i++){
  e.late=false;e.drop_code=0;
  assert(q28_admit(s,&e,99,jiffies,true,true) && e.late);
  q28_record(&e,true);
  if(i==43)assert(q28_tail==44 && !q28_hard && !q28_soft);
 }
 assert(!s->budget && q28_tail==512);
 for(int i=0;i<48;i++){
  e.late=false;e.soft=false;
  assert(!q28_admit(s,&e,99,jiffies,true,true) && e.soft);
  q28_record(&e,false);
 }
 assert(q30_first.drop_code==Q30_BUDGET && q30_limit==48 && !q28_hard);
 assert(q28_pending(6019) && !q28_pending(6020) && q30_cooldowns==1);
 jiffies=6100;
 assert(!q28_admit(s,&e,99,jiffies,true,true) && e.drop_code==Q30_EXPIRED);
 q28_record(&e,false);
 assert(q30_expired==1 && !q28_pending(jiffies));
 q30_bind(e.key,88,1); e.path=1;e.len=54;
 for(int i=0;i<100;i++){
  e.soft=false;
  assert(!q28_admit(s,&e,88,jiffies,false,false) && e.soft);
  q28_record(&e,false);
 }
 assert(q30_control==100 && !q28_hard && !q28_pending(jiffies));
 assert(!q28_admit(s,&e,88,jiffies,true,false) && e.soft);
 q28_record(&e,false);assert(q30_unsynced==1);
 e.state=BIND;e.soft=false;e.drop_code=0;
 assert(q28_admit(s,&e,88,jiffies,true,true));
 e.state=FIN;assert(q28_admit(s,&e,88,jiffies,true,true));q28_record(&e,true);
 assert(q30_drop.drop_code==Q30_UNSYNCED && q30_first.drop_code==Q30_BUDGET);
 e.late=false;e.state=INVALID;e.drop_code=0;q28_record(&e,false);
 assert(q28_stale==1 && !q28_hard);
 e.state=BIND;e.soft=true;e.drop_code=Q30_TX;q28_record(&e,false);
 assert(q30_transient==1 && q28_pending(11099) && !q28_pending(11100));
 e.state=FIN;e.soft=false;
 assert(!q28_admit(s,&e,99,jiffies,true,true) && !e.soft);
 q28_record(&e,false);
 assert(q28_hard==1 && !q28_lock && !q28_fin && q30_drop.drop_code==Q30_IDENTITY);
 e.state=INVALID;e.key++;e.soft=false;e.drop_code=0;q28_record(&e,false);
 assert(q28_hard==2 && q30_drop.drop_code==Q30_OTHER);
 for(int n=0;n<Q32_LOG_SIZE;n++){
  q30_bind(old.key,101+n,1);q32_track(old.key,101+n,3000+n,80,true,true);
 }
 assert(q32_log[1].serial==257);
 q32_sent(&old);q32_returned(old.key,99,true);
 assert(!q32_log[1].frames && !q32_log[1].returned && !q28_lock);
 // Lab44: datagrams are always rejected; only verified IPv4 ownership
 // qualifies for isolated treatment. A burst must enter cooldown.
 jiffies+=10000;
 q28_cooling=false;q28_burst=0;
 long hard=q28_hard;
 struct q28_event z={.key=464,.reason=22,.sp=10,.path=1,.state=BIND,.udp=true,.len=74,.serial=255};
 for(int i=0;i<16;i++){
  struct q28_event *rx=&z;
  int reject=i?Q34_UDP_LENGTH:Q34_UDP_ZERO;
  bool v6=false,ok=true;
''' + src[src.index('if (reject) {'):src.index('if (!ok && !(rx && rx->soft))')] + r'''
  assert(!ok && z.soft && z.drop_code==reject);
  q28_record(&z,false);
  assert(q28_hard==hard && q28_pending(jiffies)==(i==15));
 }
 assert(q34_zero==1 && q34_length==15);
 assert(!q28_pending(jiffies+5*HZ));
 for(int i=0;i<3;i++){
  struct q28_event *rx=&z;
  int reject=Q34_UDP_ZERO;
  bool v6=i==1,ok=i!=0;
  z.serial=i==2?0:255;z.soft=false;z.drop_code=0;
''' + src[src.index('if (reject) {'):src.index('if (!ok && !(rx && rx->soft))')] + r'''
  assert(!ok && !z.soft);
 }
 // Model the observed Lab34 burst. Never send from a closing mapping.
 jiffies+=10000;q28_cooling=false;q28_burst=0;
 struct q28_event pkt={.key=5420,.state=BIND,.path=2,.reason=22,.sp=10,.flags=16,.len=1414,.tcp=3};
 s=&q28_slots[pkt.key];q30_bind(pkt.key,91,2);q32_track(pkt.key,91,58902,65499,false,false);
 assert(q28_admit(s,&pkt,91,jiffies,true,true));
 pkt.tcp=8;pkt.serial=0;
 long before=q30_cooldowns;
 assert(q44_tx_cooldowns==1 && q44_burst_cooldowns==before-1);
 for(int i=0;i<4345;i++){
  struct q28_event x=pkt;
  if(i<4342)assert(!q28_admit(s,&x,91,jiffies,true,true));
  q35_retire(s,&x,jiffies,1,2,3,4,5,i>=4342);
  assert(x.soft && x.drop_code==(i<4342?Q35_CLOSED:Q35_DRAIN));
  q28_record(&x,false);
  if(i==173)assert(q35_closed==174 && !q28_pending(jiffies) && !q28_burst);
 }
 assert(q35_closed==4342 && q35_drain==3 && q28_hard==hard && !q28_pending(jiffies));
 assert(!q28_burst && q30_cooldowns==before);
 for(int i=0;i<16;i++){
  struct q28_event fault={.soft=true,.drop_code=Q30_BUDGET,.state=BIND};
  q28_record(&fault,false);
  assert(q28_pending(jiffies)==(i==15));
 }
 assert(q30_cooldowns==before+1 && q44_burst_cooldowns==before);
 assert(!q28_pending(jiffies+5*HZ));
 for(int i=0;i<9;i++){
  struct q28_event x=pkt;
  if(i==0)x.path=1;
  if(i==1)x.udp=true;
  if(i==2)x.v6=true;
  if(i==3)x.sp=8;
  q35_retire(s,&x,jiffies+(i==4?20*HZ:0),1+(i==5),2+(i==6),3+(i==7),4,5+(i==8),true);
  assert(!x.soft);
 }
 pkt.tcp=3;assert(!q28_admit(s,&pkt,91,jiffies,true,true));
 q30_bind(pkt.key,92,2);q32_track(pkt.key,92,58902,65499,false,false);
 q35_retire(s,&pkt,jiffies,1,2,3,4,5,true);assert(!pkt.soft);
 assert(q28_admit(s,&pkt,92,jiffies,true,true));
 pkt.tcp=8;assert(!q28_admit(s,&pkt,91,jiffies,true,true));
 assert(pkt.drop_code==Q30_IDENTITY && !pkt.soft);
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=str(Path(d)/'test-tail')
 subprocess.run(['gcc','-O2','-Wall','-Werror','-x','c','-','-o',exe],text=True,input=tests,check=True)
 subprocess.run([exe],check=True)
print('EDMA tail gate OK: 174 and 4345 isolated drops, budget burst, TX pressure, expiry, identity')
