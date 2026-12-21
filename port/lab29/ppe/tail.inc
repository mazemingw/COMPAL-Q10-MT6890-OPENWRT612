/* SPDX-License-Identifier: GPL-2.0-only */
/* The FOE is live DMA memory. A FIN can retire the entry while earlier
 * segments are still queued. Never route using a cached tuple or peer. */
struct q28_event {
	u32 key, ring, idx, reason, sp, len, state, flags, tcp, path;
	bool late, soft;
};
struct q28_recent {
	u32 key, cookie, path, budget;
	unsigned long expires;
	bool valid;
};
static struct q28_recent q28_slots[FOE_4TB_SIZ];
static DEFINE_SPINLOCK(q28_lock);
static struct q28_event q28_last;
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

/* Called under q28_lock only after the peer and both NAT tuples match.
 * A collision or a reused connection never admits a late frame. */
static bool q28_admit(struct q28_recent *s, struct q28_event *e, u32 cookie,
		      unsigned long now, bool data_ack, bool synced)
{
	if (e->state == BIND && e->tcp == TCP_CONNTRACK_ESTABLISHED) {
		*s = (struct q28_recent){ .valid = true, .key = e->key,
			.cookie = cookie, .path = e->path, .budget = 32,
			.expires = now + msecs_to_jiffies(100) };
		return true;
	}
	if (!q28_recent_key(s, e, now) || !synced ||
	    s->cookie != cookie || s->path != e->path ||
	    (e->state != BIND && e->state != FIN) ||
	    (e->tcp != TCP_CONNTRACK_ESTABLISHED &&
	     e->tcp != TCP_CONNTRACK_FIN_WAIT && e->tcp != TCP_CONNTRACK_CLOSE_WAIT))
		return false;
	if (!data_ack) {
		e->soft = true;
		return false;
	}
	if (!s->budget)
		return false;
	s->budget--;
	e->late = true;
	return true;
}

static void q28_record(struct q28_event *e, bool sent)
{
	struct q28_recent *s = &q28_slots[e->key];
	unsigned long now = jiffies;

	if (sent && !e->late)
		return;
	spin_lock_bh(&q28_lock);
	q28_last = *e;
	if (sent) {
		atomic64_inc(&q28_tail);
	} else {
		/* Stale descriptors are dropped, never replayed. Unrelated
		 * metadata, peer, conntrack and transmit errors remain fatal. */
		if ((e->state == INVALID || e->state == UNBIND) &&
		    q28_recent_key(s, e, now)) {
			e->soft = true;
			atomic64_inc(&q28_stale);
		}
		if (e->soft) {
			if (!time_before(now, q29_last_soft + 30 * HZ))
				q28_burst = 0;
			q29_last_soft = now;
		}
		if (e->soft && ++q28_burst <= 16) {
			atomic64_inc(&q28_soft);
			WRITE_ONCE(q28_until, now + 5 * HZ);
			WRITE_ONCE(q28_cooling, true);
		} else {
			atomic64_inc(&q28_hard);
		}
	}
	spin_unlock_bh(&q28_lock);
}
