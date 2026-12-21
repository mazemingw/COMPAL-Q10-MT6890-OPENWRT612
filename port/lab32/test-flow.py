"""Compile the actual reservation/expiry code. Exercise flow counts and handoff."""
import subprocess,tempfile
from pathlib import Path
src=Path('port/lab32/ppe')
code=(src/'arbitrate.inc').read_text().split('bool q10_ppe_defer(')[0]
ed=(src/'q10-edma.inc').read_text()
assert 'q19_window' not in ed and 'qdeadline' not in ed
pause=ed[ed.index('static bool qpaused('):ed.index('#include "arbitrate.inc"')]
tests=r'''
#include <stdbool.h>
#include <stddef.h>
#include <assert.h>
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef long atomic64_t;
#define IPPROTO_TCP 6
#define IPPROTO_UDP 17
#define HZ 1000
#define FOE_4TB_SIZ 32768
#define time_before(a,b) ((long)((a)-(b))<0)
#define time_after_eq(a,b) (!time_before(a,b))
#define READ_ONCE(x) (x)
#define atomic64_inc(p) (++*(p))
#define atomic64_read(p) (*(p))
static unsigned long jiffies, q29_heartbeat;
static bool qactive=true, qpause=false;
static int q28_hard,qbad,qbid,qnonhost;
#define q28_pending(t) (false)
''' + pause+code + r'''
int main(void){
 struct q29_slot upload={.cookie=5,.stage=Q29_WAIT};
 assert(!q32_upload(&upload,6,1500) && !q32_upload(&upload,5,60));
 for(int i=0;i<3;i++)assert(!q32_upload(&upload,5,1300));
 assert(q32_upload(&upload,5,1400));
 upload.stage=Q29_BOUND;assert(!q32_upload(&upload,5,1400));
 assert(!q32_live_return && !q32_non443_bind && !q32_non443_queue && !q32_tcp_checks);
 for(unsigned p=0;p<65536;p++){
  assert(q32_tcp_ports(6,p,1024)==(p!=0));
  assert(!q32_tcp_ports(6,p,1023));
  assert(!q32_tcp_ports(17,p,65535));
  assert(q32_udp_ports(17,p,65535)==(p && p!=53 && p!=500 && p!=4500 && p!=51820));
  assert(!q32_udp_ports(6,p,1200) && !q32_udp_ports(17,p,1023));
  assert(!q32_tcp_ports(1,p,65535));
 }
 struct q31_watch w={0};
 q31_observe(&w,1,10,q31_rx[9],0,true);
 q31_observe(&w,1,10,0,60000,true); /* idle, not stalled */
 assert(!q31_stalls);
 q31_observe(&w,1,10,9,61000,true);
 for(int i=1;i<=6;i++)q31_observe(&w,1,10,9,61000+i*4000,true);
 assert(q31_stalls==1);
 q31_observe(&w,1,11,9,90000,false);
 for(int i=1;i<8;i++)q31_observe(&w,1,11,9+i,90000+i*5000,true);
 assert(q31_stalls==1);
 for (u32 id=1;id<=130;id++){
  jiffies=id*HZ;
  if(id%3==0) q29_heartbeat=jiffies;
  assert(!qpaused());
  struct q29_slot *s=&q29_slots[id];
  assert(q29_reserve(s,id,jiffies,true,false));
  assert(q29_pending(id)==s);
  s->stage=Q29_BOUND;
  assert(q29_reserve(s,id,jiffies+1000,false,true));
  assert(!q29_reserve(s,id+FOE_4TB_SIZ,jiffies,true,true));
 }
 assert(q29_wait==130);
 jiffies+=21000;assert(qpaused());
 q29_heartbeat=jiffies;assert(!qpaused());
 qpause=true;assert(qpaused());qpause=false;
 q28_hard=1;assert(qpaused());
 struct q29_slot *s=&q29_slots[222];
 assert(!q29_reserve(s,222,jiffies,false,false));
 assert(q29_reserve(s,222,jiffies,true,false));
 assert(q29_reserve(s,222,jiffies+2999,true,false));
 jiffies+=3000;
 assert(!q29_pending(222));
 assert(!q29_reserve(s,222,jiffies,true,false));
 assert(q29_return==1);
 assert(!q29_reserve(&q29_slots[2],2,jiffies,false,false));
 assert(q29_return==2);
 assert(q32_wait_timeout==1 && !q32_wait_cancel && q32_lost==1);
 assert(q29_reserve(s,222,jiffies+HZ,true,false));
 assert(!q29_reserve(s,222,jiffies+HZ+1,false,false));
 assert(q32_wait_timeout==1 && q32_wait_cancel==1 && q32_lost==1);
 assert(q29_return==q32_wait_timeout+q32_wait_cancel+q32_lost);
 assert(!q29_keys[0] && !q29_conflict);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=str(Path(d)/'test-flow')
 subprocess.run(['gcc','-O2','-Wall','-Werror','-x','c','-','-o',exe],input=tests,text=True,check=True)
 subprocess.run([exe],check=True)
print('PPE continuous operation over 130s, 130 flows, drain, timeout and watchdog OK')
