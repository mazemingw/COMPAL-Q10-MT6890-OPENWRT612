"""Exercise the per-connection window change without a live modem."""
import tempfile, subprocess
from pathlib import Path
src = Path('port/lab44/ppe/q10-edma.inc').read_text()
eg = Path('port/lab44/ppe/egress.inc').read_text()
assert eg.count('qflow(probe, &entry->ipv4_hnapt, NULL,') == 2 and 'q29_pending(cookie)' in eg
assert src.index('path = qpeer(out, skb)') < src.index('qflow(skb, f, rx, NULL, &held)') < src.index('sent = q10_xmit_once(skb)')
assert 'if (ok && normal)\n\t\t\tok = q27_sync(ct, foe);' in src
assert src.count('nf_ct_set_tcp_be_liberal(ct)') == 1
code = src[src.index('static atomic64_t q27_synced;'):src.index('/* Only reply traffic')]
test = r'''
#include <assert.h>
#include <stdbool.h>
typedef int atomic64_t;
#define atomic64_inc(p) (++*(p))
#define BIND 2
#define IP_CT_TCP_FLAG_BE_LIBERAL 8
#define READ_ONCE(x) (x)
struct _ipv4_hnapt { struct {int state;} bfib1; };
struct nf_conn {struct {struct {struct {unsigned char flags;} seen[2];} tcp;} proto; int lock, established, dying;};
#define spin_lock_bh(p) assert(++*(p)==1)
#define spin_unlock_bh(p) assert(--*(p)==0)
#define nf_conntrack_tcp_established(c) ((c)->established)
#define nf_ct_is_dying(c) ((c)->dying)
static void nf_ct_set_tcp_be_liberal(struct nf_conn *c) {
 assert(c->lock==1);
 for(int i=0;i<2;i++) c->proto.tcp.seen[i].flags |= IP_CT_TCP_FLAG_BE_LIBERAL;
}
''' + code + r'''
int main(void) {
 struct _ipv4_hnapt f={0}; struct nf_conn a={0}, b={0};
 a.established=1;
 assert(!q27_sync(&a,&f));
 f.bfib1.state=BIND; a.dying=1; assert(!q27_sync(&a,&f));
 a.dying=0; a.established=0; assert(!q27_sync(&a,&f));
 assert(!q27_synced && !a.lock);
 a.established=1; a.proto.tcp.seen[0].flags=9;
 assert(q27_sync(&a,&f)); assert(q27_sync(&a,&f));
 assert(q27_synced==1 && !a.lock && a.proto.tcp.seen[0].flags==9 && a.proto.tcp.seen[1].flags==8);
 assert(!q27_tcp_ready(&b));
 b.established=1; assert(q27_sync(&b,&f)); assert(q27_synced==2);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe = str(Path(d)/'test-ct')
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',exe],input=test,text=True,check=True)
 subprocess.run([exe],check=True)
print('EDMA TCP per-flow gate OK')
