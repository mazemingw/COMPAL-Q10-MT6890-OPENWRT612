"""Run the driver's admission, cooldown and fail-closed logic outside the kernel."""
from pathlib import Path
import subprocess,tempfile
s=Path('port/lab29/ppe')
src=(s/'q10-edma.inc').read_text()
assert src.index('path = qpeer(out, skb)') < src.index('qflow(skb, f, rx, NULL)') < src.index('sent = q10_xmit_once(skb)')
for part in ['new_sip','new_dip','new_sport','new_dport','nf_ct_get_id(ct)','nf_ct_is_confirmed(ct)','!nf_ct_is_dying(ct)']:
 assert part in src
tests=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;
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
enum { INVALID, UNBIND, BIND, FIN, TCP_CONNTRACK_ESTABLISHED, TCP_CONNTRACK_FIN_WAIT, TCP_CONNTRACK_CLOSE_WAIT };
#define HIT_BIND_FORCE_TO_CPU 0x16
''' + (s/'tail.inc').read_text() + r'''
int main(void){
 struct q28_event e={.key=0x2c60,.reason=22,.sp=10,.path=2,.state=BIND,.tcp=TCP_CONNTRACK_ESTABLISHED};
 struct q28_recent *s=&q28_slots[e.key];
 assert(q28_admit(s,&e,99,1000,true,true));
 e.state=FIN;
 assert(!q28_admit(s,&e,98,1010,true,true));
 assert(!q28_admit(s,&e,99,1010,true,false));
 assert(!q28_admit(s,&e,99,1100,true,true));
 e.path=1;assert(!q28_admit(s,&e,99,1010,true,true));e.path=2;
 e.key+=256;assert(!q28_admit(s,&e,99,1010,true,true));e.key-=256;
 e.reason=16;assert(!q28_admit(s,&e,99,1010,true,true));e.reason=22;
 e.tcp=99;assert(!q28_admit(s,&e,99,1010,true,true));
 e.tcp=TCP_CONNTRACK_CLOSE_WAIT;
 assert(!q28_admit(s,&e,99,1010,false,true) && e.soft);e.soft=false;
 jiffies=1020;
 for(int i=0;i<32;i++){
  e.late=false;assert(q28_admit(s,&e,99,jiffies,true,true) && e.late);
  q28_record(&e,true);
 }
 assert(q28_tail==32 && !q28_admit(s,&e,99,jiffies,true,true));
 e.late=false;
 e.state=INVALID;assert(!q28_admit(s,&e,99,jiffies,true,true));
 for(int i=0;i<16;i++){e.soft=false;q28_record(&e,false);}
 assert(q28_soft==16 && q28_hard==0 && q28_stale==16);
 assert(q28_pending(6019) && !q28_pending(6020));
 q28_record(&e,false);assert(q28_hard==1);
 q28_burst=0;e.soft=false;e.key++;q28_record(&e,false);
 assert(q28_hard==2 && !q28_lock && !q28_fin);
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=str(Path(d)/'test-tail')
 subprocess.run(['gcc','-O2','-Wall','-Werror','-x','c','-','-o',exe],text=True,input=tests,check=True)
 subprocess.run([exe],check=True)
print('EDMA tail gate OK')
