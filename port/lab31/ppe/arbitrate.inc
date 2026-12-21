/* SPDX-License-Identifier: GPL-2.0-only */
/* Only defer the software flow add, never the firewall's verdict.
 * No ct pointers are retained. The same lock serializes the final
 * IPS_OFFLOAD claim and publishing a new FOE binding. */
/* Seen only for a still-live hardware flow. A period of silence alone
 * is not evidence of demand. Never write the hardware entry on timeout. */
struct q31_watch {
	unsigned long since;
	u32 seq, ack, progress;
	unsigned int repeats;
	bool valid, notified;
};
static atomic64_t q31_stalls;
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
	if (!w->notified && ++w->repeats >= 3 && time_after_eq(now, w->since + 12 * HZ)) {
		w->notified = true;
		atomic64_inc(&q31_stalls);
	}
}
struct q29_slot {
	struct q31_watch watch;
	u32 cookie;
	u16 key;
	u8 stage;
	unsigned long expires;
};
enum { Q29_EMPTY, Q29_WAIT, Q29_BOUND, Q29_SOFTWARE };
static struct q29_slot q29_slots[FOE_4TB_SIZ];
static u32 q29_keys[FOE_4TB_SIZ];
static atomic64_t q29_wait, q29_return, q29_conflict;

static bool q29_reserve(struct q29_slot *s, u32 id, unsigned long now,
			bool allow, bool live)
{
	if (s->stage == Q29_BOUND) {
		if (live)
			return s->cookie == id;
		if (s->cookie == id) {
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
		atomic64_inc(&q29_return);
		s->stage = Q29_SOFTWARE;
		s->expires = now + HZ;
		return false;
	}
	if (!allow || (s->stage && time_before(now, s->expires)))
		return false;
	*s = (struct q29_slot){ .cookie = id, .stage = Q29_WAIT, .expires = now + 3 * HZ };
	atomic64_inc(&q29_wait);
	return true;
}

static struct q29_slot *q29_pending(u32 id)
{
	struct q29_slot *s = &q29_slots[id & (FOE_4TB_SIZ - 1)];

	return s->cookie == id && s->stage == Q29_WAIT &&
	       time_before(jiffies, s->expires) ? s : NULL;
}

bool q10_ppe_defer(struct nf_conn *ct, const struct net_device *in, const struct net_device *out, const struct tcphdr *th);
bool q10_ppe_defer(struct nf_conn *ct, const struct net_device *in, const struct net_device *out, const struct tcphdr *th)
{
	const struct nf_conntrack_tuple *t = &ct->tuplehash[IP_CT_DIR_ORIGINAL].tuple;
	struct q29_slot *s;
	bool live = false, allow, skip;
	u32 id;

	BUILD_BUG_ON(!is_power_of_2(FOE_4TB_SIZ));
	if (t->src.l3num != NFPROTO_IPV4 || t->dst.protonum != IPPROTO_TCP ||
	    t->dst.u.all != htons(443) || ntohs(t->src.u.all) < 1024 ||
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
		(ct->status & IPS_SRC_NAT) && !(ct->status & (IPS_DST_NAT | IPS_HELPER)) &&
		!READ_ONCE(ct->mark) && !nfct_help(ct) && !nf_ct_is_dying(ct) &&
		q10_med_ready();
	if (live && allow && s->cookie == id && th && th->ack &&
	    in->ifindex == READ_ONCE(qif))
		q31_observe(&s->watch, th->seq, th->ack_seq, READ_ONCE(q31_rx[s->key]),
			    jiffies, th->window != 0 && READ_ONCE(ct->proto.tcp.state) == TCP_CONNTRACK_ESTABLISHED && ppe1_foe_base[s->key].ipv4_hnapt.bfib1.state == BIND);
	skip = q29_reserve(s, id, jiffies, allow, live);
	if (!skip) {
		if (allow && s->cookie != id)
			atomic64_inc(&q29_conflict);
		skip = test_and_set_bit(IPS_OFFLOAD_BIT, &ct->status);
	}
done:
	spin_unlock_bh(&qbind_lock);
	return skip;
}
