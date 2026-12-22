/* SPDX-License-Identifier: GPL-2.0-only */
/* EDMA RX bypasses the ccmni2 software RX callback. Account exactly once,
 * after bridge submission succeeds. These are IP lengths, not Ethernet
 * lengths or estimates from packet counts. This image only binds ccmni2. */
static atomic64_t q43_ip[4], q43_packets[4], q43_l2;
static atomic64_t q43_v6, q43_udp, q43_ct_bytes;
static atomic64_t q43_policy, q43_state, q43_tuple, q43_not_waiting;
static atomic64_t q43_entry_state, q43_second_check, q43_probe_reject;

void q43_ccmni_stats(struct rtnl_link_stats64 *storage);
void q43_ccmni_stats(struct rtnl_link_stats64 *storage)
{
	int i;
	for (i = 1; i <= 3; i++) {
		storage->rx_bytes += atomic64_read(&q43_ip[i]);
		storage->rx_packets += atomic64_read(&q43_packets[i]);
	}
}

static void q43_complete(struct nf_conn *ct, const struct q28_event *rx, bool sent)
{
	if (sent) {
		atomic64_add(rx->ip_bytes, &q43_ip[rx->path]);
		atomic64_inc(&q43_packets[rx->path]);
		atomic64_add(rx->len, &q43_l2);
		if (rx->v6) atomic64_add(rx->ip_bytes, &q43_v6);
		if (rx->udp) atomic64_add(rx->ip_bytes, &q43_udp);
		if (nf_conn_acct_find(ct)) {
			nf_ct_acct_update(ct, IP_CT_DIR_REPLY, rx->ip_bytes);
			atomic64_add(rx->ip_bytes, &q43_ct_bytes);
		}
	}
	nf_ct_put(ct);
}
