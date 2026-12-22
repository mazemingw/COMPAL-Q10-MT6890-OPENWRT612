/* SPDX-License-Identifier: GPL-2.0-only */
/* Only defer the software flow add, never the firewall's verdict.
 * No ct pointers are retained. The same lock serializes the final
 * IPS_OFFLOAD claim and publishing a new FOE binding. */
/* Seen only for a still-live hardware flow. A period of silence alone
 * is not evidence of demand. Never write the hardware entry on timeout. */
static atomic64_t q32_wait_timeout, q32_wait_cancel, q32_lost, q32_live_return;
static atomic64_t q32_non443_bind, q32_non443_queue, q32_tcp_checks;

/* Both arbitration and EDMA must agree on eligibility. Input is host order.
 * A service port is not a security boundary. Keep all peer, NAT, state,
 * namespace, mark, and helper checks at their original call sites. */
static inline bool q32_tcp_ports(u8 proto, u16 server, u16 client)
{
	return proto == IPPROTO_TCP && server != 0 && client >= 1024;
}

static inline bool q32_udp_ports(u8 proto, u16 server, u16 client)
{
	return proto == IPPROTO_UDP && server && client >= 1024 &&
	       server != 53 && server != 500 && server != 4500 && server != 51820 &&
	       client != 4500 && client != 51820;
}

/* Bit 0: longer PPE1 idle ages. Bit 1: UDP admission.
 * Bit 2: a single fresh TCP reservation after observed retirement. */
static unsigned int q33_profile = 7;
static atomic64_t q33_udp_grace, q33_udp_gaps, q33_retry, q33_rebound, q33_retry_sw;
static inline unsigned int q33_tcp_age(unsigned int mode)
{
	return mode & 1 ? 20 : 5;
}
static inline unsigned int q33_udp_age(unsigned int mode)
{
	return mode & 1 ? 10 : 5;
}

struct q31_watch {
	unsigned long since;
	u32 seq, ack, progress;
	unsigned int repeats;
	bool valid, notified;
};
static atomic64_t q31_stalls, q43_repeat_ack;
static u32 q31_rx[FOE_4TB_SIZ];
static void q31_observe(struct q31_watch *w, u32 seq, u32 ack, u32 progress,
			unsigned long now, bool open_window)
{
	if (!open_window) {
		w->valid = false;
		return;
	}
	if (!w->valid || w->progress != progress || w->seq != seq || w->ack != ack ||
	    time_after_eq(now, w->since + 90 * HZ)) {
		*w = (struct q31_watch){.valid=true, .since=now, .progress=progress,
					 .seq=seq, .ack=ack};
		return;
	}
	atomic64_inc(&q43_repeat_ack);
	if (!w->notified && ++w->repeats >= 3 && time_after_eq(now, w->since + 12 * HZ)) {
		w->notified = true;
		atomic64_inc(&q31_stalls);
	}
}
/* UDP has no sequence or ACK semantics. Count sustained small outgoing
 * packets without progress only after EDMA has actually returned data.
 * No global pause on this signal: a send-only phase may be legitimate. */
static void q33_observe_udp(struct q31_watch *w, u32 progress, unsigned long now,
			    unsigned int len)
{
	if (!progress || len > 512) {
		w->valid = false;
		return;
	}
	if (!w->valid || w->progress != progress ||
	    (u32)now - w->seq > 3 * HZ) {
		*w = (struct q31_watch){ .valid = true, .since = now,
					 .seq = now, .progress = progress };
		return;
	}
	w->seq = now;
	if (!w->notified && ++w->repeats >= 3 && time_after_eq(now, w->since + 6 * HZ)) {
		w->notified = true;
		atomic64_inc(&q33_udp_gaps);
	}
}
struct q29_slot {
	struct q31_watch watch;
	u32 cookie;
	u16 key;
	u8 stage, large_up;
	bool retried, udp_grace;
	unsigned long expires;
};
enum { Q29_EMPTY, Q29_WAIT, Q29_BOUND, Q29_SOFTWARE };
static struct q29_slot q29_slots[FOE_4TB_SIZ];
static u32 q29_keys[FOE_4TB_SIZ];
static atomic64_t q29_wait, q29_return, q29_conflict;

static bool q29_reserve(struct q29_slot *s, u32 id, unsigned long now,
			bool allow, bool live, bool udp)
{
	if (s->stage == Q29_BOUND) {
		if (live)
			return s->cookie == id;
		if (s->cookie == id) {
			atomic64_inc(&q32_lost);
			s->stage = Q29_SOFTWARE;
			s->expires = now + HZ;
			atomic64_inc(&q29_return);
			return false;
		}
		s->stage = Q29_EMPTY;
	}
	if (s->stage == Q29_WAIT && s->cookie == id) {
		if (allow && time_before(now, s->expires))
			return true;
		if (s->retried)
			atomic64_inc(&q33_retry_sw);
		if (allow)
			atomic64_inc(&q32_wait_timeout);
		else
			atomic64_inc(&q32_wait_cancel);
		atomic64_inc(&q29_return);
		s->stage = Q29_SOFTWARE;
		s->expires = now + HZ;
		return false;
	}
	if (!allow || (s->stage && time_before(now, s->expires)))
		return false;
	*s = (struct q29_slot){ .cookie = id, .stage = Q29_WAIT,
		.udp_grace = udp && (READ_ONCE(q33_profile) & 2) };
	s->expires = now + (s->udp_grace ? 6 : 3) * HZ;
	atomic64_inc(&q29_wait);
	return true;
}

/* Sustained uploads benefit from the bidirectional software table.
 * Never revoke a live MED binding or count this as a hardware hit. */
static bool q32_upload(struct q29_slot *s, u32 id, unsigned int len)
{
	if (s->stage != Q29_WAIT || s->cookie != id || len < 1024)
		return false;
	++s->large_up;
	if (s->udp_grace && s->large_up == 4)
		atomic64_inc(&q33_udp_grace);
	return s->large_up >= (s->udp_grace ? 24 : 4);
}

/* Never rewrite a hardware entry. A new candidate must pass all normal
 * checks and have a new unbound rate hit before a second publication. */
static bool q33_rearm(struct q29_slot *s, bool eligible, unsigned long now)
{
	if (!eligible || !(READ_ONCE(q33_profile) & 4) || s->retried ||
	    s->stage != Q29_BOUND || s->watch.notified)
		return false;
	*s = (struct q29_slot){ .stage = Q29_WAIT, .cookie = s->cookie,
		.retried = true, .expires = now + 3 * HZ };
	atomic64_inc(&q33_retry);
	atomic64_inc(&q29_wait);
	atomic64_inc(&q32_lost);
	return true;
}

static struct q29_slot *q29_pending(u32 id)
{
	struct q29_slot *s = &q29_slots[id & (FOE_4TB_SIZ - 1)];

	return s->cookie == id && s->stage == Q29_WAIT &&
	       time_before(jiffies, s->expires) ? s : NULL;
}

bool q10_ppe_defer(struct nf_conn *ct, const struct net_device *in, const struct net_device *out, const struct tcphdr *th, unsigned int len);
bool q10_ppe_defer(struct nf_conn *ct, const struct net_device *in, const struct net_device *out, const struct tcphdr *th, unsigned int len)
{
	const struct nf_conntrack_tuple *t = &ct->tuplehash[IP_CT_DIR_ORIGINAL].tuple;
	struct q29_slot *s;
	bool live = false, allow, skip;
	bool udp = t->dst.protonum == IPPROTO_UDP;
	u32 id;

	BUILD_BUG_ON(!is_power_of_2(FOE_4TB_SIZ));
	if ((t->src.l3num != NFPROTO_IPV4 && t->src.l3num != NFPROTO_IPV6) ||
	    !(udp ? q32_udp_ports : q32_tcp_ports)(t->dst.protonum,
		ntohs(t->dst.u.all), ntohs(t->src.u.all)) ||
	    !net_eq(nf_ct_net(ct), &init_net) || READ_ONCE(qphase) != 4)
		return test_and_set_bit(IPS_OFFLOAD_BIT, &ct->status);
	id = nf_ct_get_id(ct);
	s = &q29_slots[id & (FOE_4TB_SIZ - 1)];
	spin_lock_bh(&qbind_lock);
	if (test_bit(IPS_OFFLOAD_BIT, &ct->status)) {
		skip = true;
		goto done;
	}
	if (s->stage == Q29_BOUND && ppe1_foe_base) {
		struct _ipv4_hnapt *f = &ppe1_foe_base[s->key].ipv4_hnapt;
		u32 state = f->bfib1.state;

		live = q29_keys[s->key] == s->cookie && (state == BIND || state == FIN);
	}
	allow = in && out && smp_load_acquire(&qactive) && !qpaused() &&
		((in->ifindex == READ_ONCE(qif) && !strcmp(out->name, "ccmni2")) ||
		 (out->ifindex == READ_ONCE(qif) && !strcmp(in->name, "ccmni2"))) &&
		(t->src.l3num == NFPROTO_IPV4 ? !!(ct->status & IPS_SRC_NAT) :
		 (!(ct->status & IPS_NAT_MASK) && (t->src.u3.in6.s6_addr[0] >> 5) == 1 &&
		  (t->dst.u3.in6.s6_addr[0] >> 5) == 1)) &&
		!(ct->status & (IPS_DST_NAT | IPS_HELPER)) &&
		!READ_ONCE(ct->mark) && !nfct_help(ct) && !nf_ct_is_dying(ct) &&
		q10_med_ready();
	if (live && allow && s->cookie == id && !udp && th && th->ack &&
	    in->ifindex == READ_ONCE(qif))
		q31_observe(&s->watch, th->seq, th->ack_seq, READ_ONCE(q31_rx[s->key]),
			    jiffies, th->window != 0 && READ_ONCE(ct->proto.tcp.state) == TCP_CONNTRACK_ESTABLISHED && ppe1_foe_base[s->key].ipv4_hnapt.bfib1.state == BIND);
	if (live && allow && s->cookie == id && udp && in->ifindex == READ_ONCE(qif))
		q33_observe_udp(&s->watch, READ_ONCE(q31_rx[s->key]), jiffies, len);
	/* A lost slot can reflect retirement, key reuse or eviction. Do not
	 * relabel it as an idle timeout or overwrite the DMA table. */
	if (!live && s->stage == Q29_BOUND && s->cookie == id) {
		bool established = udp ? !!(ct->status & IPS_ASSURED) : READ_ONCE(ct->proto.tcp.state) == TCP_CONNTRACK_ESTABLISHED;

		bool retry = allow && !udp && established && ppe1_foe_base &&
			q29_keys[s->key] == id && READ_ONCE(q31_rx[s->key]) &&
			(ppe1_foe_base[s->key].bfib1.state == UNBIND ||
			 ppe1_foe_base[s->key].bfib1.state == INVALID);

		q32_returned(s->key, id, established);
		if (q33_rearm(s, retry, jiffies)) {
			skip = true;
			goto done;
		}
		if (established)
			atomic64_inc(&q32_live_return);
	}
	if (allow && in->ifindex == READ_ONCE(qif)) {
		atomic64_inc(&q32_up_seen);
		if (q32_upload(s, id, len)) {
			atomic64_inc(&q32_up_sw);
			allow = false;
		}
	}
	skip = q29_reserve(s, id, jiffies, allow, live, udp);
	if (!skip) {
		if (allow && s->cookie != id)
			atomic64_inc(&q29_conflict);
		skip = test_and_set_bit(IPS_OFFLOAD_BIT, &ct->status);
	}
done:
	spin_unlock_bh(&qbind_lock);
	return skip;
}
