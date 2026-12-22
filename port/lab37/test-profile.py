"""Test the shipped profile handler with simulated register access."""
from pathlib import Path
import subprocess,tempfile
d=Path(__file__).resolve().parent/'ppe'
a=(d/'arbitrate.inc').read_text()
i=(d/'q10-init.inc').read_text()
code=r"""
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <string.h>
#include <sys/types.h>
typedef unsigned int u32;
struct file { int dummy; };
#define __user
#define smp_load_acquire(p) (*(p))
#define READ_ONCE(v) (v)
#define WRITE_ONCE(v,x) ((v)=(x))
#define mutex_lock(p) assert(!locked++)
#define mutex_unlock(p) assert(!--locked)
#define copy_from_user(a,b,n) (memcpy(a,b,n),0)
#define capable(c) access_ok
#define q10_med_ready() ready
#define PPE1_FOE_BND_AGE1 (&mock_tcp)
#define PPE1_FOE_BND_AGE0 (&mock_udp)
static u32 mock_tcp, mock_udp, q33_profile=7;
static int locked, ready=1, qphase=4, qprepared=1, qerr, access_ok=1, fault, writes;
static u32 readl(u32 *p) {return *p;}
static void writel(u32 value,u32 *p) {
 writes++;
 if(fault && writes==2)return;
 *p=value;
}
""" + a[a.index("static inline unsigned int q33_tcp_age"):a.index("struct q31_watch {")] + i[i.index("static int q33_set("):i.index("static const struct proc_ops q33_ops")] + r"""
#define apply(s) q33_write(NULL,s,sizeof(s)-1,NULL)
int main(void){
 mock_tcp=0xabcd0005;mock_udp=0xba980005;
 assert(apply("8")==-EINVAL && apply("10")==-EINVAL && apply("")==-EINVAL);
 assert(apply("00\n")==-EINVAL && apply("1x")==-EINVAL);
 access_ok=0;assert(apply("7")==-EPERM);access_ok=1;
 ready=0;assert(apply("1")==-EAGAIN);ready=1;
 qphase=3;assert(apply("7")==-EAGAIN);qphase=2;
 qerr=-1;assert(apply("7")==-EAGAIN);qerr=0;
 assert(!writes && !locked);
 for(unsigned int n=0;n<8;n++){
  char buf[]={'0'+n,'\n'};
  assert(q33_write(NULL,buf,2,NULL)==2 && q33_profile==n);
  assert(mock_tcp==(0xabcd0000u|(n%2?20u:5u)));
  assert(mock_udp==(0xba980000u|(n%2?10u:5u)));
 }
 qphase=4;writes=0;fault=1;
 assert(apply("0")==-EIO && q33_profile==7 && writes==4);
 assert(mock_tcp==0xabcd0014 && mock_udp==0xba98000a);
 fault=0;assert(apply("0")==1 && !q33_profile && !locked);
 mock_tcp=0;assert(apply("1")==-EIO);
 mock_udp=~0U;mock_tcp=5;assert(apply("1")==-EIO && !locked);
}
"""
with tempfile.TemporaryDirectory() as tmp:
 exe=str(Path(tmp)/'test-profile')
 subprocess.run(['gcc','-Wall','-Werror','-O2','-x','c','-','-o',exe],input=code,text=True,check=True)
 subprocess.run([exe],check=True)
print('Lab37 profile masks, readiness, access checks, 8 profiles and rollback passed (simulated MMIO)')
