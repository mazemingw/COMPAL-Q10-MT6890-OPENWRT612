int q10_lan_egress(struct sk_buff *skb, struct net_device *net);
int q10_lan_egress(struct sk_buff *skb, struct net_device *net)
{
	const struct dmad_rx_descinfo4 *tag;
	struct sk_buff *probe;
	struct foe_entry *entry;
	int path;
	u32 cookie;
	struct q29_slot *slot;
	if (!smp_load_acquire(&qactive) || !skb || net != READ_ONCE(dst_port[1]) ||
	    skb->dev != net || !q10_med_ready()) return 1;
	tag = q19_get(skb);
	if (!tag) return 1;
	atomic64_inc(&q19_seen);
	entry = &ppe1_foe_base[tag->foe_entry_num];
	if (tag->CRSN == HIT_BIND_KEEPALIVE_DUP_OLD_HDR ||
	    tag->CRSN == HIT_BIND_KEEPALIVE_MC_NEW_HDR)
		return entry->bfib1.state == BIND ? 0 : 1;
	if (tag->CRSN != HIT_UNBIND_RATE_REACH || qpaused()) return 1;
	atomic64_inc(&qrate);
	if (skb_is_gso(skb) || skb->len > net->mtu + ETH_HLEN) {
		atomic64_inc(&q19_large);
		return 1;
	}
	/* Run the SDK parser on a private linear copy. No changes to the
	 * original skb or its owner, including on failure or retransmission. */
	probe = skb_copy_expand(skb, NET_SKB_PAD + 2, 16, GFP_ATOMIC);
	if (!probe) { atomic64_inc(&q19_nomem); return 1; }
	memcpy(probe->head, tag, FOE_INFO_LEN);
	path = qpeer(net, probe);
	if (path < 1 || path > 3) { atomic64_inc(&qpeer_fail); goto done; }
	atomic64_inc(&qpath_tag[path]);
	atomic64_inc(&qtx);
	if (!qflow(probe, &entry->ipv4_hnapt, NULL, NULL, NULL)) {
		atomic64_inc(&q43_probe_reject);
		atomic64_inc(&qctmiss);
		goto done;
	}
	atomic64_inc(&qeligible);
	spin_lock_bh(&qbind_lock);
	if (entry->bfib1.state != UNBIND ||
	    (entry->bfib1.pkt_type != IPV4_HNAPT && entry->bfib1.pkt_type != IPV6_5T_ROUTE) ||
	    !READ_ONCE(qactive) || qpaused() || net != READ_ONCE(dst_port[1])) {
		atomic64_inc(&q43_entry_state);
		atomic64_inc(&qstatefail);
	} else if (!qflow(probe, &entry->ipv4_hnapt, NULL, &cookie, NULL)) {
		atomic64_inc(&q43_second_check);
		atomic64_inc(&qstatefail);
	} else if (!(slot = q29_pending(cookie))) {
		atomic64_inc(&q43_not_waiting);
		atomic64_inc(&qstatefail);
	} else {
		const struct iphdr *ip = (const void *)(probe->data + ETH_HLEN);
		bool v6 = entry->bfib1.pkt_type == IPV6_5T_ROUTE;
		bool udp = entry->bfib1.udp;
		const __be16 *ports = (const void *)((const u8 *)ip + (v6 ? sizeof(struct ipv6hdr) : sizeof(*ip)));
		u16 server = ntohs(ports[0]), client = ntohs(ports[1]);

		atomic64_inc(&qattempt);
		WRITE_ONCE(q31_rx[tag->foe_entry_num], 0);
		q30_bind(tag->foe_entry_num, cookie, path);
		skb_set_network_header(probe, ETH_HLEN);
		ppe_tx_rndis_handler(probe);
		dma_wmb();
		if (entry->bfib1.state == BIND) {
			atomic64_inc(&qpath_bind[path]);
			q32_track(tag->foe_entry_num, cookie, client, server, udp, v6);
			if (udp) atomic64_inc(&q32_udp_bind);
			if (v6) atomic64_inc(&q32_v6_bind);
			if (!udp && server != 443)
				atomic64_inc(&q32_non443_bind);
			if (slot->retried) atomic64_inc(&q33_rebound);
			slot->key = tag->foe_entry_num;
			slot->stage = Q29_BOUND;
			q29_keys[slot->key] = cookie;
			if (atomic64_inc_return(&qbind) == 1)
				pr_info("Q10 PPE: first LAN BIND\n");
		} else atomic64_inc(&qreject);
	}
	spin_unlock_bh(&qbind_lock);
done:
	consume_skb(probe);
	return 1;
}
