from pathlib import Path
import sys
base,k=map(Path,sys.argv[1:])
def edit(path,changes):
 s=(base/path).read_text()
 for old,new in changes:
  assert old in s,old
  s=s.replace(old,new)
 (k/path).write_text(s)
usb='drivers/usb/gadget/function/u_ether.c'
s=(base/usb).read_text()
i=s.rindex('#ifdef CONFIG_HW_NAT',0,s.index('extern int q10_usb_egress'))
edit(usb,[(s[i:s.index('/* apply outgoing CDC',i)],'')])
# br_fdb_find_port requires RTNL. Use bridge's internal RCU lookup instead.
edit('net/bridge/br_device.c',[
('/* net device transmit always',r'''#ifdef CONFIG_HW_NAT
extern int q10_lan_egress(struct sk_buff *, struct net_device *);
int q10_lan_peer(struct net_device *, const unsigned char *);
/* Caller holds RCU. Reject missing, locked, local or non-forwarding entries. */
int q10_lan_peer(struct net_device *dev, const unsigned char *addr)
{
 struct net_bridge_fdb_entry *f;
 struct net_bridge_port *p;
 if (!netif_is_bridge_master(dev) || br_vlan_enabled(dev) ||
     !is_valid_ether_addr(addr)) return 0;
 f = br_fdb_find_rcu(netdev_priv(dev), addr, 0);
 if (!f || test_bit(BR_FDB_LOCAL, &f->flags) ||
     test_bit(BR_FDB_LOCKED, &f->flags)) return 0;
 p = READ_ONCE(f->dst);
 if (!p || READ_ONCE(p->state) != BR_STATE_FORWARDING ||
     !netif_running(p->dev) || !netif_carrier_ok(p->dev)) return 0;
 if (!strcmp(p->dev->name, "usb0")) return 1;
 if (!strcmp(p->dev->name, "uap0") || !strcmp(p->dev->name, "muap0")) return 2;
 return 0;
}
#endif

/* net device transmit always'''),
('dev_sw_netstats_tx_add(dev, 1, skb->len);','''#ifdef CONFIG_HW_NAT
	if (!q10_lan_egress(skb, dev)) {
		rcu_read_unlock();
		dev_kfree_skb_any(skb);
		return NETDEV_TX_OK;
	}
#endif
	dev_sw_netstats_tx_add(dev, 1, skb->len);''')])
d='drivers/net/q10ppe/'
edit(d+'q10-edma.inc',[
('static bool qactive;', 'static bool qactive, qpause;'),
('static u32 qmed_addr(void)',r'''
static unsigned long qdeadline;
static atomic64_t qpath_tag[3], qpath_bind[3], qpath_queue[3], qpeer_fail;
#include <net/arp.h>
extern int q10_lan_peer(struct net_device *, const unsigned char *);
static int qpeer(struct net_device *br, struct sk_buff *skb)
{
	const struct iphdr *ip;
	struct neighbour *n;
	unsigned char ha[MAX_ADDR_LEN] __aligned(2);
	if (!netif_is_bridge_master(br) || strcmp(br->name, "br-lan") ||
	    skb_headlen(skb) < ETH_HLEN + sizeof(*ip) ||
	    ((struct ethhdr *)skb->data)->h_proto != htons(ETH_P_IP) ||
	    !ether_addr_equal(skb->data + ETH_ALEN, br->dev_addr))
		return 0;
	ip = (void *)(skb->data + ETH_HLEN);
	n = __ipv4_neigh_lookup_noref(br, ip->daddr);
	if (!n || !(READ_ONCE(n->nud_state) & NUD_VALID)) return 0;
	neigh_ha_snapshot(ha, n, br);
	if (!ether_addr_equal(ha, skb->data)) return 0;
	return q10_lan_peer(br, ha);
}
static bool qpaused(void)
{
	return READ_ONCE(qpause) || time_after_eq(jiffies, READ_ONCE(qdeadline)) ||
		atomic64_read(&qdrop) || atomic64_read(&qbad) || atomic64_read(&qbid) ||
		atomic64_read(&qnonhost);
}
static u32 qmed_addr(void)'''),
('connections to this USB peer','connections to a verified LAN peer'),
('/* The only destination we program is USB. No fallback to a guessed GMAC. */','/* Reinject through br-lan so Linux retains bridge egress and Wi-Fi TX. */'),
('bool sent = false;', 'int path;\n\tbool sent = false;'),
('strcmp(out->name, "usb0")','strcmp(out->name, "br-lan") || !netif_is_bridge_master(out)'),
('skb->dev = out;', '''path = qpeer(out, skb);
	if (!path) {
		atomic64_inc(&qpeer_fail);
		dev_kfree_skb_any(skb);
		goto done;
	}
	skb->dev = out;'''),
('sent = net_xmit_eval(dev_queue_xmit(skb)) == 0;', '''sent = net_xmit_eval(dev_queue_xmit(skb)) == 0;
	if (sent) atomic64_inc(&qpath_queue[path]);'''),
('first EDMA packet queued to USB','first EDMA packet queued to br-lan')])
edit(d+'q10-init.inc',[
('!strcmp(dev->name, "usb0")','netif_is_bridge_master(dev) && !strcmp(dev->name, "br-lan")'),
('static bool qpause;',''),
('q10_usb_egress','q10_lan_egress'),
('int ret = 1;', 'int path, ret = 1;'),
('atomic64_inc(&qtx);','''path = qpeer(net, skb);
	if (!path) { atomic64_inc(&qpeer_fail); return 1; }
	atomic64_inc(&qpath_tag[path]);
	atomic64_inc(&qtx);'''),
('READ_ONCE(qpause)','qpaused()'),
('if (atomic64_inc_return(&qbind)', 'atomic64_inc(&qpath_bind[path]);\n\t\t\tif (atomic64_inc_return(&qbind)'),
('first USB IPv4 BIND','first LAN IPv4 BIND'),
('usb_ifindex=','bridge_ifindex='),('usb_tagged=','lan_tagged='),('usb_queued=','lan_queued='),
('lab=6 ','lab=7 '),
('if (READ_ONCE(qphase) && q10_med_ready()) {',r'''seq_printf(s, "usb_tagged=%lld wifi_tagged=%lld usb_bound=%lld wifi_bound=%lld usb_queued=%lld wifi_queued=%lld peer_fail=%lld remaining=%lu\n",
		atomic64_read(&qpath_tag[1]), atomic64_read(&qpath_tag[2]),
		atomic64_read(&qpath_bind[1]), atomic64_read(&qpath_bind[2]),
		atomic64_read(&qpath_queue[1]), atomic64_read(&qpath_queue[2]),
		atomic64_read(&qpeer_fail), (unsigned long)(READ_ONCE(qactive) && !qpaused() ?
			(long)max_t(long, 0, (long)(READ_ONCE(qdeadline) - jiffies)) / HZ : 0));
	if (READ_ONCE(qphase) && q10_med_ready()) {'''),
('if (READ_ONCE(qphase) == 4 && READ_ONCE(qactive)) {', '''if (c == '0') { WRITE_ONCE(qpause, true); goto out; }
	if (atomic64_read(&qdrop)) { ret = -EIO; goto out; }
	if (READ_ONCE(qphase) == 4 && READ_ONCE(qactive)) {
		WRITE_ONCE(qdeadline, jiffies + 90 * HZ);'''),
("if (c == '0') { ret = -EAGAIN; goto out; }",''),
('WRITE_ONCE(qrequested, true);','''WRITE_ONCE(qdeadline, jiffies + 90 * HZ);
		WRITE_ONCE(qpause, false);
		WRITE_ONCE(qrequested, true);'''),
('USB downlink experiment','LAN downlink experiment')])

