"""Complete both GRO lists in the legacy workqueue path on Linux 6.12."""
import hashlib, sys
from pathlib import Path

path = Path(sys.argv[1]) / "drivers/misc/mediatek/ccmni/ccmni.c"
src = path.read_text()
mark = "/* Q10: WQ GRO has no napi_complete_done()"
if mark not in src:
    assert hashlib.sha256(src.encode()).hexdigest() == "26dabd086110ad48577d9d9a98a214487a4459f62a69c8116c0f56fa42a39f11"
    src = src.replace("#include <net/ip.h>", "#include <net/ip.h>\n#include <net/gro.h>")
    flush = "napi_gro_flush(ccmni->napi, false);"
    assert src.count(flush) == 2
    src = src.replace(flush, "ccmni_wq_complete(ccmni->napi);")
    hook = "static void ccmni_gro_flush(struct ccmni_instance *ccmni)"
    assert src.count(hook) == 1
    src = src.replace(hook, """/* Q10: WQ GRO has no napi_complete_done() to drain rx_list.
 * The timer path and DPMAIF RX_FLUSH run under the same BH lock.
 * Flush held skbs first, then deliver the short final batch. */
static inline void ccmni_wq_complete(struct napi_struct *napi)
{
	napi_gro_flush(napi, false);
	gro_normal_list(napi);
}

""" + hook)
    old = "napi_gro_receive(ccmni->napi, skb);\n\t\t\tccmni_gro_flush(ccmni);"
    assert src.count(old) == 1
    # GRO_NORMAL includes SYN-ACK. Avoid waiting for another packet even
    # if the modem fails to broadcast RX_FLUSH on this logical channel.
    src = src.replace(old, """if (napi_gro_receive(ccmni->napi, skb) == GRO_NORMAL)
				gro_normal_list(ccmni->napi);
			ccmni_gro_flush(ccmni);""")
    # Netlink/sysfs counters are snapshots. Never add cumulative hardware
    # totals back to dev->stats or fold the legacy SDK's hook in as well.
    start = src.index('static void ccmni_get_stats64(')
    end = src.index('static int ccmni_open(', start)
    src = src[:start] + '''extern void q43_ccmni_stats(struct rtnl_link_stats64 *storage);
static void ccmni_get_stats64(struct net_device *dev,
                             struct rtnl_link_stats64 *storage)
{
    netdev_stats_to_stats64(storage, &dev->stats);
    if (dev_net(dev) == &init_net && !strcmp(dev->name, "ccmni2"))
        q43_ccmni_stats(storage);
}

''' + src[end:]
    path.write_text(src)
assert 'q43_ccmni_stats(storage)' in src
assert src.count("ccmni_wq_complete(ccmni->napi);") == 2
assert src.count("gro_normal_list(") == 2
