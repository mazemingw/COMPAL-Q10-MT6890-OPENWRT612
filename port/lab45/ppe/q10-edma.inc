/* SPDX-License-Identifier: GPL-2.0-only */
/* RX only. Register offsets and descriptor format from FG360 mtk_edma.c.
 * Never attach a synthetic eth0 or enable switched Ethernet on this board.
 */
#include <linux/interrupt.h>
#include <linux/unaligned.h>
#include <linux/iopoll.h>
#include <linux/bitfield.h>
#include <linux/clk.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/if_ether.h>
#include <linux/ip.h>
#include <linux/tcp.h>
#include <net/ip.h>
#include <net/netfilter/nf_conntrack.h>
#include <net/netfilter/nf_conntrack_core.h>
#include <net/netfilter/nf_conntrack_l4proto.h>
#include <net/netfilter/nf_conntrack_zones.h>
#include <net/netfilter/nf_conntrack_helper.h>

extern u32 q10_med_host_pa(void);
extern bool q10_med_ready(void);
static atomic64_t qmd, qbad, qskip, qtx, qbind, qedma, qout, qdrop;
static atomic64_t qinvalid, qbadmeta, qbadout;
static int qphase, qerr, qif;
static bool qactive, qpause;
static DEFINE_SPINLOCK(qtag_lock);
static DEFINE_SPINLOCK(qbind_lock);
static struct net_device qpoll;
static struct platform_device *qdev;
static struct clk_bulk_data *qclks;
static int qnclk;
static atomic64_t qempty, qbusy, qlayout, qindex, qnotready, qnonhost, qbid, qrate, qeligible;

#include "tag.h"
static atomic64_t q19_rate, q19_tag, q19_seen, q19_large, q19_nomem, q19_tls, q19_lookup, q19_tuple;
/* The service renews this while the user-selected mode remains healthy. */
static unsigned long q29_heartbeat;
static atomic64_t qpath_tag[4], qpath_bind[4], qpath_queue[4], qpeer_fail;
#include <net/arp.h>
#include <net/ipv6.h>
#include <net/ndisc.h>
#include <linux/udp.h>
static atomic64_t q32_up_seen, q32_up_sw, q32_udp_bind, q32_udp_queue, q32_v6_bind, q32_v6_queue;
extern int q10_lan_peer(struct net_device *, const unsigned char *);
static int qpeer(struct net_device *br, struct sk_buff *skb)
{
	const struct iphdr *ip;
	struct neighbour *n;
	unsigned char ha[MAX_ADDR_LEN] __aligned(2);
	if (!netif_is_bridge_master(br) || strcmp(br->name, "br-lan") ||
	    skb_headlen(skb) < ETH_HLEN + sizeof(*ip) ||
	    !ether_addr_equal(skb->data + ETH_ALEN, br->dev_addr))
		return 0;
	ip = (void *)(skb->data + ETH_HLEN);
	if (((struct ethhdr *)skb->data)->h_proto == htons(ETH_P_IPV6)) {
		const struct ipv6hdr *v = (const void *)ip;
		if (skb_headlen(skb) < ETH_HLEN + sizeof(*v)) return 0;
		n = __ipv6_neigh_lookup_noref(br, &v->daddr);
	} else if (((struct ethhdr *)skb->data)->h_proto == htons(ETH_P_IP))
		n = __ipv4_neigh_lookup_noref(br, ip->daddr);
	else return 0;
	if (!n || !(READ_ONCE(n->nud_state) & NUD_VALID)) return 0;
	neigh_ha_snapshot(ha, n, br);
	if (!ether_addr_equal(ha, skb->data)) return 0;
	return q10_lan_peer(br, ha);
}
#include "tail.inc"
#include <net/netfilter/nf_conntrack_acct.h>
#include "account.inc"
static bool qpaused(void)
{
	return !READ_ONCE(qactive) || READ_ONCE(qpause) || time_after_eq(jiffies, READ_ONCE(q29_heartbeat) + 20 * HZ) ||
		atomic64_read(&q28_hard) || q28_pending(jiffies) || atomic64_read(&qbad) || atomic64_read(&qbid) ||
		atomic64_read(&qnonhost);
}
#include "arbitrate.inc"
static u32 qmed_addr(void)
{
	/* MT6890 RV33 drivers/common/dma/dma_api.c: ap_to_scp().
	 * Only the aperture validated by medmcu_helper.c is legal here.
	 * The translated address is only for verifying SSR1, never dereference it. */
	u32 ap = q10_med_host_pa();
	return (ap >> 28) == 6 ? 0x10000000 | (ap & 0x0fffffff) : 0;
}
static bool qring_valid(void)
{
	u32 count = readl(med_base + 0x88) & GENMASK(17, 0);
	u32 addr = qmed_addr();
	return addr && count == 0xb4a0 / 8 &&
	       readl(med_base + 0x80) == addr &&
	       !(readl(med_base + 0x84) & 0xff);
}

/* RX on DPMAIF may run on multiple CPUs. Consume exactly one matching
 * sideband slot, even for a dropped packet, before releasing it to MED. */
static bool qtake(struct MED_HNAT_INFO_HOST *tag)
{
	unsigned long flags;
	u32 count, rd, wr, cmd;
	bool ok = false;
	BUILD_BUG_ON(sizeof(*tag) != 8);
	spin_lock_irqsave(&qtag_lock, flags);
	if (!q10_med_ready()) {
		atomic64_inc(&qnotready);
		goto out;
	}
	if (!qring_valid()) {
		atomic64_inc(&qlayout);
		goto out;
	}
	if (readl_poll_timeout_atomic(MEDHW_SSR1_DST_RB0_DEC, cmd,
				      !(cmd & BIT(31)), 0, 25)) {
		atomic64_inc(&qbusy);
		goto out;
	}
	count = readl(med_base + 0x88) & 0x3ffff;
	rd = readl(med_base + 0x94) & 0x3ffff;
	wr = readl(med_base + 0x90) & 0x3ffff;
	if (count != 0xb4a0 / sizeof(*tag) || rd >= count || wr >= count) {
		atomic64_inc(&qindex);
		goto out;
	}
	if (rd == wr) {
		atomic64_inc(&qempty);
		goto out;
	}
	dma_rmb();
	memcpy_fromio(tag, medmcu_hnat_info_host_base_virt +
		      rd * sizeof(*tag), sizeof(*tag));
	mb();
	writel(BIT(31) | 1, MEDHW_SSR1_DST_RB0_DEC);
	if (readl_poll_timeout_atomic(MEDHW_SSR1_DST_RB0_DEC, cmd,
				      !(cmd & BIT(31)), 0, 25)) {
		atomic64_inc(&qbusy);
		goto out;
	}
	ok = true;
out:
	spin_unlock_irqrestore(&qtag_lock, flags);
	atomic64_inc(ok ? &qmd : &qbad);
	if (!ok) WRITE_ONCE(qactive, false);
	return ok;
}

/* EDMA skips conntrack's TCP receive-window update. Like nft_flow_offload,
 * relax sequence tracking only for this confirmed connection, before the
 * LAN host can ACK the first hardware-delivered segment. */
static atomic64_t q27_synced;
static bool q27_tcp_ready(const struct nf_conn *ct)
{
	return (READ_ONCE(ct->proto.tcp.seen[0].flags) &
		READ_ONCE(ct->proto.tcp.seen[1].flags) & IP_CT_TCP_FLAG_BE_LIBERAL) != 0;
}

static bool q27_sync(struct nf_conn *ct, const struct _ipv4_hnapt *foe)
{
	bool ok;

	if (foe->bfib1.state != BIND)
		return false;
	if (q27_tcp_ready(ct))
		return true;
	spin_lock_bh(&ct->lock);
	ok = nf_conntrack_tcp_established(ct) && !nf_ct_is_dying(ct);
	if (ok && !q27_tcp_ready(ct)) {
		nf_ct_set_tcp_be_liberal(ct);
		atomic64_inc(&q27_synced);
	}
	spin_unlock_bh(&ct->lock);
	return ok;
}

/* Only reply traffic. IPv4 requires source NAT, IPv6 requires native routing.
 * Compare the whole 5-tuple, including every IPv6 word, before forwarding. */
static bool q32_match6(const struct _ipv6_5t_route *v, const struct nf_conntrack_tuple *r)
{
	const __be32 *a = r->src.u3.in6.s6_addr32, *b = r->dst.u3.in6.s6_addr32;
	return v->ipv6_sip0 == ntohl(a[0]) && v->ipv6_sip1 == ntohl(a[1]) &&
	       v->ipv6_sip2 == ntohl(a[2]) && v->ipv6_sip3 == ntohl(a[3]) &&
	       v->ipv6_dip0 == ntohl(b[0]) && v->ipv6_dip1 == ntohl(b[1]) &&
	       v->ipv6_dip2 == ntohl(b[2]) && v->ipv6_dip3 == ntohl(b[3]) &&
	       v->sport == ntohs(r->src.u.all) && v->dport == ntohs(r->dst.u.all);
}
static bool qflow(struct sk_buff *skb, const struct _ipv4_hnapt *foe, struct q28_event *rx, u32 *id, struct nf_conn **hold)
{
	const struct iphdr *ip;
	const __be16 *ports;
	const struct nf_conntrack_tuple *reply;
	struct nf_conntrack_tuple orig = {};
	struct nf_conntrack_tuple_hash *h;
	struct nf_conn *ct;
	bool ok = false, matchable;
	const u8 *tcp;
	u32 hlen = 0, cookie, payload, reject = 0;
	bool udp, v6;
	const struct ipv6hdr *ip6;
	if (skb_is_nonlinear(skb) || skb_is_gso(skb) ||
	    skb->len < ETH_HLEN + sizeof(*ip) + 8 ||
	    skb_vlan_tag_present(skb) || skb->mark || skb->encapsulation ||
	    !is_valid_ether_addr(skb->data))
		return false;
	ip = (const void *)(skb->data + ETH_HLEN);
	ip6 = (const void *)ip;
	v6 = ((struct ethhdr *)skb->data)->h_proto == htons(ETH_P_IPV6);
	if (v6) {
		if (skb->len < ETH_HLEN + sizeof(*ip6) + 8 || ip6->version != 6 ||
		    foe->bfib1.pkt_type != IPV6_5T_ROUTE ||
		    (ip6->saddr.s6_addr[0] >> 5) != 1 || (ip6->daddr.s6_addr[0] >> 5) != 1)
			return false;
		payload = ntohs(ip6->payload_len);
		if (payload > skb->len - ETH_HLEN - sizeof(*ip6)) return false;
		ports = (const void *)(ip6 + 1);
		orig.src.l3num = NFPROTO_IPV6;
		orig.src.u3.in6 = ip6->daddr;
		orig.dst.u3.in6 = ip6->saddr;
		orig.dst.protonum = ip6->nexthdr;
	} else {
		if (((struct ethhdr *)skb->data)->h_proto != htons(ETH_P_IP) ||
		    foe->bfib1.pkt_type != IPV4_HNAPT || ip->version != 4 || ip->ihl != 5 ||
		    ip_is_fragment(ip) || ntohs(ip->tot_len) > skb->len - ETH_HLEN ||
		    ntohs(ip->tot_len) < sizeof(*ip) + 8) return false;
		payload = ntohs(ip->tot_len) - sizeof(*ip);
		ports = (const void *)(ip + 1);
		orig.src.l3num = NFPROTO_IPV4;
		orig.src.u3.ip = ip->daddr;
		orig.dst.u3.ip = ip->saddr;
		orig.dst.protonum = ip->protocol;
	}
	udp = orig.dst.protonum == IPPROTO_UDP;
	tcp = (const u8 *)ports;
	if (udp) {
		const struct udphdr *u = (const void *)ports;
		if (payload < sizeof(*u) ||
			 !q32_udp_ports(orig.dst.protonum, ntohs(ports[0]), ntohs(ports[1])))
			return false;
		if (ntohs(u->len) != payload)
			reject = Q34_UDP_LENGTH;
		else if (!u->check)
			reject = Q34_UDP_ZERO;
		/* Never publish a bad probe. On RX, check ownership and the
		 * translated tuple before isolating a single rejected datagram. */
		if (reject && !rx)
			return false;
	} else {
		if (payload < 20 || !q32_tcp_ports(orig.dst.protonum, ntohs(ports[0]), ntohs(ports[1])))
			return false;
		hlen = (tcp[12] >> 4) * 4;
		if (hlen < 20 || hlen > payload) return false;
		if (foe->bfib1.state == UNBIND) {
			atomic64_inc(&q32_tcp_checks);
			if (ports[0] == htons(443)) atomic64_inc(&q19_tls);
		}
	}
	if (rx) {
		rx->udp = udp;
		rx->v6 = v6;
		rx->ip_bytes = v6 ? sizeof(*ip6) + payload : ntohs(ip->tot_len);
		rx->flags = udp ? 0 : tcp[13];
		if (!udp) {
			rx->seq = get_unaligned_be32(tcp + 4);
			rx->data_bytes = payload - hlen;
			rx->pure_ack = tcp[13] == 0x10 && payload == hlen;
		}
		rx->non443 = !udp && ports[0] != htons(443);
	}
	orig.src.u.all = ports[1];
	orig.dst.u.all = ports[0];
	h = nf_conntrack_find_get(&init_net, &nf_ct_zone_dflt, &orig);
	if (!h) {
		atomic64_inc(&q19_lookup);
		if (rx && !v6 && !udp && !foe->bfib1.udp &&
		    foe->sip == ntohl(ip->saddr) && foe->sport == ntohs(ports[0]) &&
		    foe->new_sip == ntohl(ip->saddr) && foe->new_dip == ntohl(ip->daddr) &&
		    foe->new_sport == ntohs(ports[0]) && foe->new_dport == ntohs(ports[1])) {
			spin_lock_bh(&q28_lock);
			q35_retire(&q28_slots[rx->key], rx, jiffies, ntohl(ip->saddr),
				   ntohl(ip->daddr), ((u32)ntohs(ports[0]) << 16) | ntohs(ports[1]),
				   foe->dip, foe->dport, true);
			spin_unlock_bh(&q28_lock);
		}
		return false;
	}
	ct = nf_ct_tuplehash_to_ctrack(h);
	if (rx && !udp) rx->tcp = READ_ONCE(ct->proto.tcp.state);
	reply = &ct->tuplehash[IP_CT_DIR_REPLY].tuple;
	ok = NF_CT_DIRECTION(h) == IP_CT_DIR_ORIGINAL &&
	     (rx || udp || READ_ONCE(ct->proto.tcp.state) == TCP_CONNTRACK_ESTABLISHED) &&
	     nf_ct_is_confirmed(ct) && !nf_ct_is_dying(ct) &&
	     (ct->status & IPS_ASSURED) &&
	     (v6 ? !(ct->status & IPS_NAT_MASK) : !!(ct->status & IPS_SRC_NAT)) &&
	     !(ct->status & (IPS_DST_NAT | IPS_HELPER | IPS_OFFLOAD)) &&
	     !READ_ONCE(ct->mark) && !nfct_help(ct) &&
	     foe->bfib1.udp == udp;
	matchable = ok;
	if (!ok && !rx && !id) {
		if (!nf_ct_is_confirmed(ct) || nf_ct_is_dying(ct) ||
		    !(ct->status & IPS_ASSURED) ||
		    (!udp && READ_ONCE(ct->proto.tcp.state) != TCP_CONNTRACK_ESTABLISHED))
			atomic64_inc(&q43_state);
		else
			atomic64_inc(&q43_policy);
	}
	if (ok && v6)
		ok = q32_match6((const void *)foe, reply) &&
		     ipv6_addr_equal(&reply->src.u3.in6, &ip6->saddr) &&
		     ipv6_addr_equal(&reply->dst.u3.in6, &ip6->daddr) &&
		     reply->src.u.all == ports[0] && reply->dst.u.all == ports[1];
	else if (ok)
		ok =
	     foe->sip == ntohl(reply->src.u3.ip) && foe->dip == ntohl(reply->dst.u3.ip) &&
	     foe->sport == ntohs(reply->src.u.all) && foe->dport == ntohs(reply->dst.u.all);
	if (!rx && !id && matchable && !ok)
		atomic64_inc(&q43_tuple);
	if (ok && id) *id = nf_ct_get_id(ct);
	if (ok && rx) {
		bool normal = !udp && rx->state == BIND && rx->tcp == TCP_CONNTRACK_ESTABLISHED;
		bool data_ack = !udp && (tcp[13] & 0x37) == 0x10 && payload > hlen;

		if (!v6) ok = foe->new_sip == ntohl(ip->saddr) && foe->new_dip == ntohl(ip->daddr) &&
		     foe->new_sport == ntohs(ports[0]) && foe->new_dport == ntohs(ports[1]);
		if (ok && normal)
			ok = q27_sync(ct, foe);
		if (ok) {
			cookie = nf_ct_get_id(ct);
			spin_lock_bh(&q28_lock);
			ok = q28_admit(&q28_slots[rx->key], rx, cookie, jiffies,
				       data_ack, !udp && q27_tcp_ready(ct));
			if (!ok && !v6 && !udp && rx->drop_code == Q35_CLOSED)
				q35_retire(&q28_slots[rx->key], rx, jiffies, ntohl(ip->saddr),
					   ntohl(ip->daddr), ((u32)ntohs(ports[0]) << 16) | ntohs(ports[1]),
					   foe->dip, foe->dport, false);
			spin_unlock_bh(&q28_lock);
		}
	}
	if (reject) {
		if (ok && rx && !v6 && rx->serial && rx->state == BIND) {
			rx->soft = true;
			rx->drop_code = reject;
		}
		ok = false;
	}
	if (!ok && !(rx && rx->soft)) atomic64_inc(&q19_tuple);
	/* Transfer the lookup reference only on a validated EDMA RX. */
	if (ok && hold)
		*hold = ct;
	else
		nf_ct_put(ct);
	return ok;
}

#define QINT BIT(30)
#define QBUF 2048
struct qdesc { __le32 d[8]; };
struct qring {
	struct qdesc *desc;
	dma_addr_t bus;
	void *cpu;
	dma_addr_t data;
	u32 n, index;
	void __iomem *regs;
};
struct qengine {
	void __iomem *base;
	struct napi_struct napi;
	struct qring ring[2];
	int irq;
};
static struct qengine engines[2];

static inline bool q10_xmit_once(struct sk_buff *skb)
{
	int rc = dev_queue_xmit(skb);

	return net_xmit_eval(rc) == 0;
}

/* Reinject through br-lan so Linux retains bridge egress and Wi-Fi TX. */
static bool qdeliver(struct qengine *eng, struct qring *r, u32 idx, u32 len, struct q28_event *rx)
{
	struct net_device *out;
	struct nf_conn *held = NULL;
	struct sk_buff *skb;
	unsigned int key = rx->key;
	struct foe_entry snapshot;
	struct _ipv4_hnapt *f = &snapshot.ipv4_hnapt;
	struct _ipv6_5t_route *v = &snapshot.ipv6_5t_route;
	int path;
	bool sent = false;
	if (atomic64_inc_return(&qedma) == 1)
		pr_info("Q10 PPE: first EDMA RX len=%u\n", len);
	if (!READ_ONCE(qactive) || !q10_med_ready() || key >= FOE_4TB_SIZ - 1 ||
	    len < ETH_HLEN || len > QBUF - 2) {
		atomic64_inc(&qbadmeta);
		return false;
	}
	memcpy(&snapshot, &ppe1_foe_base[key], sizeof(snapshot));
	rx->state = f->bfib1.state;
	if (rx->state == FIN) atomic64_inc(&q28_fin);
	if ((rx->state != BIND && rx->state != FIN) ||
	    (f->bfib1.pkt_type == IPV6_5T_ROUTE ?
	     (v->act_dp != 1 || v->rxif_idx < 40 || v->rxif_idx >= 48) :
	     (f->bfib1.pkt_type != IPV4_HNAPT || f->act_dp != 1 || f->rxif_idx < 40 || f->rxif_idx >= 48))) {
		atomic64_inc(&qinvalid);
		return false;
	}
	rcu_read_lock();
	out = dev_get_by_index_rcu(&init_net, READ_ONCE(qif));
	if (!out || strcmp(out->name, "br-lan") || !netif_is_bridge_master(out) || !netif_running(out) ||
	    !netif_carrier_ok(out) || len > out->mtu + ETH_HLEN) goto done;
	skb = napi_alloc_skb(&eng->napi, len + 2);
	if (!skb) { rx->drop_code = Q30_TX; rx->soft = true; goto done; }
	skb_reserve(skb, 2);
	skb_put_data(skb, r->cpu + idx * QBUF + 2, len);
	path = qpeer(out, skb);
	if (path < 1 || path > 3) {
		atomic64_inc(&qpeer_fail);
		dev_kfree_skb_any(skb);
		goto done;
	}
	rx->path = path;
	if (!qflow(skb, f, rx, NULL, &held)) {
		if (!rx->soft) atomic64_inc(&qbadout);
		dev_kfree_skb_any(skb);
		goto done;
	}
	skb->dev = out;
	skb_reset_mac_header(skb);
	skb_set_network_header(skb, ETH_HLEN);
	skb_set_transport_header(skb, ETH_HLEN + (rx->v6 ? sizeof(struct ipv6hdr) : sizeof(struct iphdr)));
	skb->protocol = htons(rx->v6 ? ETH_P_IPV6 : ETH_P_IP);
	/* Do not recycle uninitialized metadata from the NAPI page. */
	memset(skb->head, 0, FOE_INFO_LEN);
	/* dev_queue_xmit consumes skb even on error. net_xmit_eval may
	 * evaluate its argument twice, so give it only the saved status. */
	sent = q10_xmit_once(skb);
	q43_complete(held, rx, sent);
	if (sent) {
		q32_sent(rx);
		if (rx->udp) atomic64_inc(&q32_udp_queue);
		if (rx->v6) atomic64_inc(&q32_v6_queue);
		atomic64_inc(&qpath_queue[path]);
		if (rx->non443)
			atomic64_inc(&q32_non443_queue);
		WRITE_ONCE(q31_rx[key], (u32)jiffies);
	}
	else { rx->drop_code = Q30_TX; rx->soft = true; }
done:
	rcu_read_unlock();
	return sent;
}

static int qpoll_rx(struct napi_struct *napi, int budget)
{
	struct qengine *e = container_of(napi, struct qengine, napi);
	int work = 0, i;
	writel(QINT, e->base + 0x220);
	for (i = 0; i < 2; i++) {
		struct qring *r = e->ring + i;
		while (work < budget) {
			u32 idx = r->index;
			struct qdesc *d = r->desc + idx;
			struct q28_event rx = { .ring = i, .idx = idx, .state = 255, .tcp = 255 };
			u32 meta;
			bool sent;
			u32 ctrl = le32_to_cpu(READ_ONCE(d->d[1]));
			if (!(ctrl & BIT(31))) break;
			dma_rmb();
			meta = le32_to_cpu(d->d[4]);
			rx.key = meta & 0x7fff;
			rx.reason = (meta >> 18) & 31;
			rx.sp = (meta >> 26) & 15;
			rx.len = (ctrl >> 8) & 0xffff;
			sent = (ctrl & BIT(30)) && qdeliver(e, r, idx, rx.len, &rx);
			q28_record(&rx, sent);
			if (sent) {
				if (atomic64_inc_return(&qout) == 1)
					pr_info("Q10 PPE: first EDMA packet queued to br-lan\n");
			} else if (atomic64_inc_return(&qdrop) == 1) {
				pr_warn("Q10 PPE: EDMA drop ctrl=%08x meta=%08x\n",
					ctrl, le32_to_cpu(d->d[4]));
			}
			dma_wmb();
			WRITE_ONCE(d->d[1], cpu_to_le32((QBUF - 2) << 8));
			writel(idx, r->regs + 8);
			r->index = (idx + 1) % r->n;
			work++;
		}
	}
	if (work < budget && napi_complete_done(napi, work))
		writel(QINT, e->base + 0x228);
	return work;
}
static irqreturn_t qirq(int irq, void *data)
{
	struct qengine *e = data;
	if (!(readl(e->base + 0x220) & QINT)) return IRQ_NONE;
	if (napi_schedule_prep(&e->napi)) {
		writel(0, e->base + 0x228);
		__napi_schedule(&e->napi);
	}
	return IRQ_HANDLED;
}
static int qalloc(struct platform_device *pd)
{
	struct device *dev = &pd->dev;
	int i, j, k, ret;
	BUILD_BUG_ON(sizeof(struct qdesc) != 32);
	init_dummy_netdev(&qpoll);
	for (i = 0; i < 2; i++) {
		struct qengine *e = engines + i;
		e->base = fe_base + 0x3800 + i * 0x400;
		if ((readl(e->base + 0x204) & 0xf) || readl(e->base + 0x228))
			return -EBUSY;
		e->irq = platform_get_irq(pd, i);
		if (e->irq < 0) return e->irq;
		for (j = 0; j < 2; j++) {
			struct qring *r = e->ring + j;
			r->regs = e->base + 0x100 + j * 16;
			r->n = j ? 8 : 512;
			r->desc = dmam_alloc_coherent(dev, r->n * sizeof(*r->desc),
						     &r->bus, GFP_KERNEL);
			r->cpu = dmam_alloc_coherent(dev, r->n * QBUF, &r->data, GFP_KERNEL);
			if (!r->desc || !r->cpu) return -ENOMEM;
			for (k = 0; k < r->n; k++) {
				r->desc[k].d[0] = cpu_to_le32(r->data + k * QBUF);
				r->desc[k].d[1] = cpu_to_le32((QBUF - 2) << 8);
			}
		}
	}
	for (i = 0; i < 2; i++) {
		struct qengine *e = engines + i;
		netif_napi_add(&qpoll, &e->napi, qpoll_rx);
		ret = devm_request_irq(dev, e->irq, qirq, 0, "q10-edma", e);
		if (ret) return ret;
	}
	return 0;
}
static void qstart(void)
{
	unsigned int i, j;
	dma_wmb();
	for (i = 0; i < 2; i++) {
		struct qengine *e = engines + i;
		for (j = 0; j < 2; j++) {
			struct qring *r = e->ring + j;
			writel(r->bus, r->regs);
			writel(r->n, r->regs + 4);
			writel(r->n - 1, r->regs + 8);
			writel(BIT(16+j), e->base + 0x208);
		}
		napi_enable(&e->napi);
		writel(0x8f0f8f0f, e->base + 0x20c);
		writel(QINT, e->base + 0x220);
		writel(0x80001c64, e->base + 0x204);
		writel(QINT, e->base + 0x228);
	}
}
