"""Host replay of Lab44's actual EDMA accounting and netdev snapshot code."""
from pathlib import Path
import subprocess, tempfile

src=Path(__file__).resolve().parent/'ppe'
ed=(src/'q10-edma.inc').read_text()
assert ed.index('sent = q10_xmit_once(skb)') < ed.index('q43_complete(held, rx, sent)')
assert 'rx->ip_bytes = v6 ? sizeof(*ip6) + payload : ntohs(ip->tot_len);' in ed
assert 'rx->pure_ack = tcp[13] == 0x10 && payload == hlen;' in ed
assert 'if (ok && hold)\n\t\t*hold = ct;\n\telse\n\t\tnf_ct_put(ct);' in ed
assert 'if (path < 1 || path > 3)' in ed
c=r'''
#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
typedef uint64_t atomic64_t;
#define atomic64_inc(p) (++*(p))
#define atomic64_read(p) (*(p))
#define atomic64_add(v,p) (*(p)+=(v))
#define IP_CT_DIR_REPLY 1
struct nf_conn { int enabled,refs; uint64_t total; };
struct q28_event { unsigned path,ip_bytes,len; bool udp,v6; };
struct rtnl_link_stats64 { uint64_t rx_bytes,rx_packets,tx_bytes; };
#define nf_ct_put(ct) assert(--(ct)->refs==0)
#define nf_conn_acct_find(ct) ((ct)->enabled)
static void nf_ct_acct_update(struct nf_conn *ct, unsigned dir, unsigned n)
{
 assert(dir==1 && ct->refs==1);
 ct->total+=n;
}
''' + (src/'account.inc').read_text()+r'''
int main(void){
 struct nf_conn ct={.enabled=1};
 struct q28_event r={1,40,60,0,0};
 ct.refs=1;q43_complete(&ct,&r,false);
 assert(!ct.refs && !q43_ip[1] && !ct.total && !q43_packets[1]);
 ct.refs=1;q43_complete(&ct,&r,true);
 r=(struct q28_event){2,1300,1314,1,1};
 ct.refs=1;q43_complete(&ct,&r,true);
 r=(struct q28_event){3,100,114,0,1};
 ct.enabled=0;ct.refs=1;q43_complete(&ct,&r,true);
 assert(!ct.refs && ct.total==1340 && q43_ct_bytes==1340);
 assert(q43_ip[1]==40 && q43_ip[2]==1300 && q43_ip[3]==100);
 assert(q43_l2==1488 && q43_v6==1400 && q43_udp==1300);
 for(int i=0;i<100;i++){
  struct rtnl_link_stats64 s={23,1,7};
  q43_ccmni_stats(&s);
  assert(s.rx_bytes==1463 && s.rx_packets==4 && s.tx_bytes==7);
 }
 q43_ip[1]+=UINT64_C(1)<<34;
 struct rtnl_link_stats64 big={0};
 q43_ccmni_stats(&big);
 assert(big.rx_bytes==(UINT64_C(1)<<34)+1440);
 return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=str(Path(tmp)/'account')
    subprocess.run(['gcc','-O2','-Wall','-Werror','-Wno-unused-variable','-fsanitize=undefined','-fno-sanitize-recover=all','-x','c','-','-o',exe],input=c,text=True,check=True)
    subprocess.run([exe],check=True)
print('PASS EDMA IP/L2, IPv6/UDP overlap, USB/WiFi/EXT, failed TX, CT on/off, 100 reads, >4 GiB')
