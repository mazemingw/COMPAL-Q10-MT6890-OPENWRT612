"""Check skb ownership against the Linux 6.12 net_xmit_eval macro."""
from pathlib import Path
import subprocess
import tempfile

text = Path('ci/linux/drivers/net/q10ppe/q10-edma.inc').read_text()
begin = text.index('static inline bool q10_xmit_once(')
helper = text[begin:text.index('\n}', begin)+2]
delivery = text[text.index('static bool qdeliver('):text.index('static int qpoll_rx(')]
assert delivery.count('q10_xmit_once(skb)') == 1
assert 'dev_queue_xmit(' not in delivery
test = r'''
#include <assert.h>
#include <stdbool.h>
#define NET_XMIT_CN 2
#define net_xmit_eval(e) ((e) == NET_XMIT_CN ? 0 : (e))
struct sk_buff { int rc; int calls; };
static int dev_queue_xmit(struct sk_buff *skb)
{
    skb->calls++;
    return skb->rc;
}
''' + helper + r'''
int main(void)
{
    int cases[] = {0, 1, NET_XMIT_CN, -12, -22};
    for (int i = 0; i < 5; ++i) {
        struct sk_buff skb = { .rc = cases[i] };
        bool ok = q10_xmit_once(&skb);
        assert(skb.calls == 1);
        assert(ok == (i == 0 || i == 2));
    }
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp) / 'one-send'
    subprocess.run(['cc', '-Wall', '-Werror', '-O2', '-x', 'c', '-', '-o', binary],
                   input=test, text=True, check=True)
    subprocess.run([binary], check=True)
print('PASS EDMA: exactly one TX for success, congestion, drop and errors')
