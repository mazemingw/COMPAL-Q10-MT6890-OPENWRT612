/* SPDX-License-Identifier: GPL-2.0-only */
/* The FOE is live DMA memory. A FIN can retire the entry while earlier
 * segments are still queued. Never route using a cached tuple or peer. */
enum q30_reason {
	Q30_OK, Q30_CONTROL, Q30_UNSYNCED, Q30_EXPIRED, Q30_BUDGET,
	Q30_RETIRED, Q30_TX, Q30_IDENTITY, Q30_OTHER, Q34_UDP_ZERO, Q34_UDP_LENGTH,
	Q35_CLOSED, Q35_DRAIN
};
struct q28_event {
	u32 key, ring, idx, reason, sp, len, state, flags, tcp, path;
	u32 drop_code, remaining, serial, ip_bytes, seq, data_bytes;
	bool pure_ack, extended;
	bool late, soft, non443, udp, v6;
};
struct q28_recent {
	u32 key, cookie, path, budget, serial;
	unsigned long expires;
	bool valid, owner;
	u32 seq, data_bytes;
	bool seq_valid;
	/* A tombstone only classifies discarded IPv4 frames. Never forward
	 * from it. q30_bind clears it even when a FOE index is reused. */
	bool closed;
	u32 src, dst, ports, wan, wan_port;
	unsigned long drain_until;
};
static struct q28_recent q28_slots[FOE_4TB_SIZ];
static DEFINE_SPINLOCK(q28_lock);
static struct q28_event q28_last, q30_first, q30_drop;
static atomic64_t q34_zero, q34_length;
static atomic64_t q35_closed, q35_drain;
static atomic64_t q30_control, q30_unsynced, q30_expired, q30_limit;
static atomic64_t q30_transient, q30_cooldowns;
static atomic64_t q44_tx_cooldowns, q44_burst_cooldowns;
static bool q30_saved;
/* One full primary RX ring. This is a per-flow ceiling, not a fault threshold. */
#define Q30_TAIL_MAX 512
/* No refresh from late frames. A previous, validated established packet
 * must precede every tail burst, including payload-free ACKs. */
#define Q43_TAIL_MS 1000
static atomic64_t q43_ack, q43_late_data, q43_extended, q43_seq_repeat;
static atomic64_t q43_tail_expired_ack, q43_tail_expired_data;
static void q30_bind(u32 key, u32 cookie, u32 path)
{
	spin_lock_bh(&q28_lock);
	q28_slots[key] = (struct q28_recent){ .owner = true, .key = key,
		.cookie = cookie, .path = path };
	spin_unlock_bh(&q28_lock);
}

/* Last 256 successful bindings. This is observation only. Never derive a
 * forwarding decision from the history. Serialize reuse with q28_admit(). */
#define Q32_LOG_SIZE 256
struct q32_flow {
	u32 serial, key, path, sport, dport;
	unsigned long start, last, retired;
	u64 frames, bytes;
	bool returned, established, udp, v6;
};
static struct q32_flow q32_log[Q32_LOG_SIZE];
static u32 q32_serial;
static void q32_track(u32 key, u32 cookie, u32 sport, u32 dport, bool udp, bool v6)
{
	struct q28_recent *owner = &q28_slots[key];
	u32 id;

	spin_lock_bh(&q28_lock);
	if (owner->owner && owner->cookie == cookie) {
		id = ++q32_serial;
		if (!id) id = ++q32_serial;
		owner->serial = id;
		q32_log[id % Q32_LOG_SIZE] = (struct q32_flow){
			.serial = id, .key = key, .path = owner->path,
			.udp = udp, .v6 = v6, .sport = sport, .dport = dport, .start = jiffies };
	}
	spin_unlock_bh(&q28_lock);
}
static void q32_returned(u32 key, u32 cookie, bool established)
{
	struct q28_recent *owner = &q28_slots[key];
	struct q32_flow *v;

	spin_lock_bh(&q28_lock);
	v = &q32_log[owner->serial % Q32_LOG_SIZE];
	if (owner->owner && owner->cookie == cookie && owner->serial &&
	    v->serial == owner->serial && v->key == key && !v->returned) {
		v->returned = true;
		v->established = established;
		v->retired = jiffies;
	}
	spin_unlock_bh(&q28_lock);
}
static void q32_sent(const struct q28_event *rx)
{
	struct q32_flow *v;

	if (rx->late) {
		if (rx->pure_ack) atomic64_inc(&q43_ack);
		else atomic64_inc(&q43_late_data);
		if (rx->extended) atomic64_inc(&q43_extended);
	}
	if (!rx->serial) return;
	spin_lock_bh(&q28_lock);
	v = &q32_log[rx->serial % Q32_LOG_SIZE];
	if (v->serial == rx->serial && v->key == rx->key && v->path == rx->path) {
		struct q28_recent *owner = &q28_slots[rx->key];
		if (owner->serial == rx->serial && rx->data_bytes && !rx->udp) {
			if (owner->seq_valid && owner->seq == rx->seq &&
			    owner->data_bytes == rx->data_bytes)
				atomic64_inc(&q43_seq_repeat);
			owner->seq = rx->seq;
			owner->data_bytes = rx->data_bytes;
			owner->seq_valid = true;
		}
		v->frames++;
		v->bytes += rx->len;
		v->last = jiffies;
	}
	spin_unlock_bh(&q28_lock);
}

static atomic64_t q28_fin, q28_tail, q28_soft, q28_hard, q28_stale;
static unsigned long q28_until, q29_last_soft;
static bool q28_cooling;
static unsigned int q28_burst;

static bool q28_pending(unsigned long now)
{
	return READ_ONCE(q28_cooling) && time_before(now, READ_ONCE(q28_until));
}

static bool q28_recent_key(const struct q28_recent *s, const struct q28_event *e,
			   unsigned long now)
{
	return s->valid && s->key == e->key && time_before(now, s->expires) &&
	       e->reason == HIT_BIND_FORCE_TO_CPU && e->sp == 10;
}

/* The first close requires the live conntrack cookie, peer and both NAT
 * tuples. A later lookup miss is local only for that exact closed mapping.
 * Do not renew this window, accept a new owner, or deliver either packet. */
static void q35_retire(struct q28_recent *s, struct q28_event *e,
		       unsigned long now, u32 src, u32 dst, u32 ports,
		       u32 wan, u32 wan_port, bool missing)
{
	if (!s->owner || !s->serial || s->key != e->key || s->path != e->path ||
	    e->udp || e->v6 || (e->state != BIND && e->state != FIN) ||
	    e->reason != HIT_BIND_FORCE_TO_CPU || e->sp != 10)
		return;
	if (!missing && (e->serial != s->serial || e->drop_code != Q35_CLOSED))
		return;
	if (s->closed) {
		if (!time_before(now, s->drain_until) || s->src != src || s->dst != dst ||
		    s->ports != ports || s->wan != wan || s->wan_port != wan_port)
			return;
	} else {
		if (missing || !s->valid)
			return;
		s->closed = true;
		s->valid = false;
		s->budget = 0;
		s->src = src; s->dst = dst; s->ports = ports;
		s->wan = wan; s->wan_port = wan_port;
		s->drain_until = now + 20 * HZ;
	}
	e->drop_code = missing ? Q35_DRAIN : Q35_CLOSED;
	e->soft = true;
}

/* Called under q28_lock only after the peer and both NAT tuples match.
 * A collision or a reused connection never admits a late frame. */
static bool q28_admit(struct q28_recent *s, struct q28_event *e, u32 cookie,
		      unsigned long now, bool data_ack, bool synced)
{
	/* Even a short connection that retired before the first EDMA RX has
	 * a binding owner. It may be dropped locally but never forwarded on
	 * the strength of that owner alone. */
	if (!s->owner || s->key != e->key || s->cookie != cookie || s->path != e->path ||
	    e->reason != HIT_BIND_FORCE_TO_CPU || e->sp != 10) {
		e->drop_code = Q30_IDENTITY;
		return false;
	}
	e->serial = s->serial;
	if (!e->udp && !e->v6 && (e->tcp == TCP_CONNTRACK_CLOSE ||
	    e->tcp == TCP_CONNTRACK_TIME_WAIT || e->tcp == TCP_CONNTRACK_LAST_ACK)) {
		e->drop_code = Q35_CLOSED;
		return false;
	}
	if (s->closed)
		return false;
	if (e->udp)
		return e->state == BIND;
	if (e->state == BIND && e->tcp == TCP_CONNTRACK_ESTABLISHED) {
		s->valid = true;
		s->budget = Q30_TAIL_MAX;
		s->expires = now + msecs_to_jiffies(Q43_TAIL_MS);
		return true;
	}
	if ((e->state != BIND && e->state != FIN) ||
	    (e->tcp != TCP_CONNTRACK_ESTABLISHED &&
	     e->tcp != TCP_CONNTRACK_FIN_WAIT && e->tcp != TCP_CONNTRACK_CLOSE_WAIT))
		return false;

	e->remaining = s->budget;
	if (!data_ack && !e->pure_ack)
		e->drop_code = Q30_CONTROL;
	else if (!s->valid || !synced)
		e->drop_code = Q30_UNSYNCED;
	else if (!q28_recent_key(s, e, now))
		e->drop_code = Q30_EXPIRED;
	else if (!s->budget)
		e->drop_code = Q30_BUDGET;
	else {
		e->extended = !time_before(now, s->expires -
			msecs_to_jiffies(Q43_TAIL_MS) + msecs_to_jiffies(100));
		s->budget--;
		e->late = true;
		return true;
	}
	e->soft = true;
	return false;
}

static void q28_record(struct q28_event *e, bool sent)
{
	unsigned long now = jiffies;

	if (sent && !e->late)
		return;
	spin_lock_bh(&q28_lock);
	q28_last = *e;
	if (sent) {
		atomic64_inc(&q28_tail);
		goto out;
	}
	if ((e->state == INVALID || e->state == UNBIND) &&
	    q28_recent_key(&q28_slots[e->key], e, now)) {
		e->soft = true;
		e->drop_code = Q30_RETIRED;
	}
	if (!e->drop_code)
		e->drop_code = Q30_OTHER;
	if (!q30_saved) {
		q30_first = *e;
		q30_saved = true;
	}
	q30_drop = *e;
	if (!e->soft) {
		atomic64_inc(&q28_hard);
		goto out;
	}
	atomic64_inc(&q28_soft);
	switch (e->drop_code) {
	/* Only q35_retire() classifies these as soft after verifying the
	 * owner or its exact retired mapping. Count each discard above
	 * and here, but never charge unrelated flows for a TCP teardown. */
	case Q35_CLOSED: atomic64_inc(&q35_closed); goto out;
	case Q35_DRAIN: atomic64_inc(&q35_drain); goto out;
	case Q34_UDP_ZERO: atomic64_inc(&q34_zero); break;
	case Q34_UDP_LENGTH: atomic64_inc(&q34_length); break;
	case Q30_CONTROL: atomic64_inc(&q30_control); break;
	case Q30_UNSYNCED: atomic64_inc(&q30_unsynced); break;
	case Q30_EXPIRED:
		atomic64_inc(&q30_expired);
		if (e->pure_ack) atomic64_inc(&q43_tail_expired_ack);
		else atomic64_inc(&q43_tail_expired_data);
		break;
	case Q30_BUDGET: atomic64_inc(&q30_limit); break;
	case Q30_RETIRED: atomic64_inc(&q28_stale); break;
	case Q30_TX: atomic64_inc(&q30_transient); break;
	}
	/* No global pause for a verified connection closing normally. A
	 * burst of overruns, or TX pressure, routes new flows to software.
	 * Repeated frames in the same burst cannot extend this interval. */
	if (e->drop_code == Q30_CONTROL || e->drop_code == Q30_UNSYNCED ||
	    e->drop_code == Q30_EXPIRED || q28_pending(now))
		goto out;
	if (!time_before(now, q29_last_soft + HZ))
		q28_burst = 0;
	q29_last_soft = now;
	if (++q28_burst >= 16 || e->drop_code == Q30_TX) {
		q28_burst = 0;
		atomic64_inc(&q30_cooldowns);
		if (e->drop_code == Q30_TX)
			atomic64_inc(&q44_tx_cooldowns);
		else
			atomic64_inc(&q44_burst_cooldowns);
		WRITE_ONCE(q28_until, now + 5 * HZ);
		WRITE_ONCE(q28_cooling, true);
	}
out:
	spin_unlock_bh(&q28_lock);
}
