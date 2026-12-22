/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/rtnetlink.h>

static int qnotify(struct notifier_block *nb, unsigned long ev, void *ctx)
{
	struct net_device *dev = netdev_notifier_info_to_dev(ctx);
	if (dev_net(dev) != &init_net) return NOTIFY_DONE;
	if (ev == NETDEV_REGISTER && netif_is_bridge_master(dev) && !strcmp(dev->name, "br-lan") &&
	    !READ_ONCE(qif) && !READ_ONCE(dst_port[1])) {
		WRITE_ONCE(dst_port[1], dev);
		WRITE_ONCE(qif, dev->ifindex);
	} else if ((ev == NETDEV_UNREGISTER || ev == NETDEV_CHANGENAME) &&
		   dev == READ_ONCE(dst_port[1])) {
		WRITE_ONCE(qactive, false);
		WRITE_ONCE(qif, 0);
		WRITE_ONCE(dst_port[1], NULL);
	}
	return NOTIFY_DONE;
}
static struct notifier_block qnb = { .notifier_call = qnotify };
static atomic64_t qstatefail, qattempt, qreject, qctmiss;


#include "egress.inc"

#include "snapshot.inc"
static int q32_flows(struct seq_file *s, void *unused)
{
	unsigned int i;
	struct q32_flow v;

	seq_puts(s, "serial key path client_port server_port edma_frames edma_bytes age_ms last_rx_ms return_ms established_return family proto\n");
	for (i = 0; i < Q32_LOG_SIZE; i++) {
		unsigned long now;
		spin_lock_bh(&q28_lock);
		v = q32_log[i];
		now = jiffies;
		spin_unlock_bh(&q28_lock);
		if (!v.serial) continue;
		seq_printf(s, "%u %u %u %u %u %llu %llu %u %ld %ld %u %u %s\n",
			   v.serial, v.key, v.path, v.sport, v.dport, v.frames, v.bytes,
			   jiffies_to_msecs(now - v.start),
			   v.frames ? (long)jiffies_to_msecs(now - v.last) : -1L,
			   v.returned ? (long)jiffies_to_msecs(v.retired - v.start) : -1L,
			   (unsigned int)v.established, v.v6 ? 6 : 4, v.udp ? "udp" : "tcp");
	}
	return 0;
}
/* Only PPE1 handles the MED downlink. Preserve the upper halfwords
 * (FIN and non-L4 ages). No raw register values come from userspace. */
static bool qprepared, qrequested;
static DEFINE_MUTEX(q33_lock);
static int q33_set(unsigned int mode)
{
	u32 tcp = readl(PPE1_FOE_BND_AGE1), udp = readl(PPE1_FOE_BND_AGE0);
	u32 t = (tcp & 0xffff0000) | q33_tcp_age(mode);
	u32 u = (udp & 0xffff0000) | q33_udp_age(mode);

	if (tcp == ~0U || udp == ~0U || !(tcp & 0xffff) || !(udp & 0xffff))
		return -EIO;
	writel(t, PPE1_FOE_BND_AGE1);
	writel(u, PPE1_FOE_BND_AGE0);
	if (readl(PPE1_FOE_BND_AGE1) != t || readl(PPE1_FOE_BND_AGE0) != u) {
		writel(tcp, PPE1_FOE_BND_AGE1);
		writel(udp, PPE1_FOE_BND_AGE0);
		return -EIO;
	}
	WRITE_ONCE(q33_profile, mode);
	return 0;
}
static ssize_t q33_write(struct file *file, const char __user *buf, size_t len, loff_t *off)
{
	char v[2];
	int ret;
	if (!capable(CAP_NET_ADMIN) || !capable(CAP_SYS_ADMIN)) return -EPERM;
	if (!len || len > sizeof(v)) return -EINVAL;
	if (copy_from_user(v, buf, len)) return -EFAULT;
	if (v[0] < '0' || v[0] > '7' || (len == 2 && v[1] != '\n')) return -EINVAL;
	mutex_lock(&q33_lock);
	if (!smp_load_acquire(&qprepared) || !q10_med_ready() ||
	    (READ_ONCE(qphase) != 2 && READ_ONCE(qphase) != 4) || READ_ONCE(qerr))
		ret = -EAGAIN;
	else
		ret = q33_set(v[0] - '0');
	mutex_unlock(&q33_lock);
	if (ret) return ret;
	return len;
}
static const struct proc_ops q33_ops = { .proc_write = q33_write };
static int qstatus(struct seq_file *s, void *v)
{
	struct q28_event ev, first, drop;
	unsigned long now, delay = 0;

	spin_lock_bh(&q28_lock);
	ev = q28_last;
	first = q30_first;
	drop = q30_drop;
	now = jiffies;
	if (q28_pending(now)) delay = DIV_ROUND_UP(q28_until - now, HZ);
	spin_unlock_bh(&q28_lock);
	seq_printf(s, "stage=%d errno=%d med_ready=%d bridge_ifindex=%d binding_enabled=%d\n",
		   READ_ONCE(qphase), READ_ONCE(qerr), q10_med_ready(), READ_ONCE(qif),
		   READ_ONCE(qactive));
	mutex_lock(&q33_lock);
	if (smp_load_acquire(&qprepared) && q10_med_ready())
		seq_printf(s, "profile=%u tcp_age=%u udp_age=%u\n", READ_ONCE(q33_profile),
			   readl(PPE1_FOE_BND_AGE1) & 0xffff, readl(PPE1_FOE_BND_AGE0) & 0xffff);
	mutex_unlock(&q33_lock);
	seq_printf(s, "udp_grace=%lld udp_gaps=%lld tcp_retry=%lld tcp_rebound=%lld retry_sw=%lld\n",
		atomic64_read(&q33_udp_grace), atomic64_read(&q33_udp_gaps), atomic64_read(&q33_retry),
		atomic64_read(&q33_rebound), atomic64_read(&q33_retry_sw));
	seq_printf(s, "med_consumed=%lld med_rejected=%lld skipped=%lld lan_tagged=%lld bind_transitions=%lld\n",
		   atomic64_read(&qmd), atomic64_read(&qbad), atomic64_read(&qskip),
		   atomic64_read(&qtx), atomic64_read(&qbind));
	{
		s64 usb = atomic64_read(&q43_ip[1]), wifi = atomic64_read(&q43_ip[2]);
		s64 ext = atomic64_read(&q43_ip[3]);
		seq_printf(s, "ppe_ip_bytes=%lld usb_ip_bytes=%lld wifi_ip_bytes=%lld ext_ip_bytes=%lld\n",
			usb + wifi + ext, usb, wifi, ext);
	}
	seq_printf(s, "ppe_l2_bytes=%lld v6_ip_bytes=%lld udp_ip_bytes=%lld\n",
		atomic64_read(&q43_l2), atomic64_read(&q43_v6), atomic64_read(&q43_udp));
	seq_printf(s, "ct_ip_bytes=%lld tail_ack_ok=%lld tail_data_ok=%lld\n",
		atomic64_read(&q43_ct_bytes), atomic64_read(&q43_ack), atomic64_read(&q43_late_data));
	seq_printf(s, "tail_extended=%lld tail_ack_expired=%lld tail_data_expired=%lld\n",
		atomic64_read(&q43_extended), atomic64_read(&q43_tail_expired_ack), atomic64_read(&q43_tail_expired_data));
	seq_printf(s, "repeat_seq=%lld repeat_ack=%lld probe_reject=%lld\n",
		atomic64_read(&q43_seq_repeat), atomic64_read(&q43_repeat_ack), atomic64_read(&q43_probe_reject));
	seq_printf(s, "probe_state=%lld probe_policy=%lld probe_tuple=%lld\n",
		atomic64_read(&q43_state), atomic64_read(&q43_policy), atomic64_read(&q43_tuple));
	seq_printf(s, "bind_changed=%lld bind_recheck=%lld bind_no_wait=%lld\n",
		atomic64_read(&q43_entry_state), atomic64_read(&q43_second_check), atomic64_read(&q43_not_waiting));
	seq_printf(s, "edma_rx=%lld lan_queued=%lld edma_drops=%lld\n",
		   atomic64_read(&qedma), atomic64_read(&qout), atomic64_read(&qdrop));
	seq_printf(s, "ct_synced=%lld\n", atomic64_read(&q27_synced));
	seq_printf(s, "lab=45 not_ready=%lld layout=%lld index=%lld empty=%lld busy=%lld nonhost=%lld\n",
		   atomic64_read(&qnotready), atomic64_read(&qlayout), atomic64_read(&qindex),
		   atomic64_read(&qempty), atomic64_read(&qbusy), atomic64_read(&qnonhost));
	seq_printf(s, "bid_mismatch=%lld rate_hits=%lld eligible=%lld\n",
		   atomic64_read(&qbid), atomic64_read(&qrate), atomic64_read(&qeligible));
	seq_printf(s, "paused=%d ct_miss=%lld state_miss=%lld attempted=%lld bind_reject=%lld\n",
		   qpaused(), atomic64_read(&qctmiss), atomic64_read(&qstatefail),
		   atomic64_read(&qattempt), atomic64_read(&qreject));
	seq_printf(s, "bad_meta=%lld bad_foe=%lld bad_output=%lld\n",
		   atomic64_read(&qbadmeta), atomic64_read(&qinvalid), atomic64_read(&qbadout));
	seq_printf(s, "rx_rate=%lld rx_tag=%lld bridge_seen=%lld large=%lld tag_failed=%lld tls_checks=%lld ct_lookup=%lld ct_tuple=%lld\n",
		atomic64_read(&q19_rate), atomic64_read(&q19_tag), atomic64_read(&q19_seen),
		atomic64_read(&q19_large), atomic64_read(&q19_nomem), atomic64_read(&q19_tls),
		atomic64_read(&q19_lookup), atomic64_read(&q19_tuple));
	seq_printf(s, "usb_tagged=%lld wifi_tagged=%lld usb_bound=%lld wifi_bound=%lld usb_queued=%lld wifi_queued=%lld peer_fail=%lld\n",
		atomic64_read(&qpath_tag[1]), atomic64_read(&qpath_tag[2]),
		atomic64_read(&qpath_bind[1]), atomic64_read(&qpath_bind[2]),
		atomic64_read(&qpath_queue[1]), atomic64_read(&qpath_queue[2]),
		atomic64_read(&qpeer_fail));
	seq_printf(s, "ext_tagged=%lld ext_bound=%lld ext_queued=%lld udp_bound=%lld udp_queued=%lld v6_bound=%lld v6_queued=%lld up_seen=%lld up_sw=%lld\n",
		atomic64_read(&qpath_tag[3]), atomic64_read(&qpath_bind[3]), atomic64_read(&qpath_queue[3]),
		atomic64_read(&q32_udp_bind), atomic64_read(&q32_udp_queue),
		atomic64_read(&q32_v6_bind), atomic64_read(&q32_v6_queue), atomic64_read(&q32_up_seen), atomic64_read(&q32_up_sw));
	seq_printf(s, "tcp_checks=%lld non443_bound=%lld non443_queued=%lld\n",
		atomic64_read(&q32_tcp_checks), atomic64_read(&q32_non443_bind),
		atomic64_read(&q32_non443_queue));
	seq_printf(s, "wait_timeout=%lld wait_cancel=%lld bound_lost=%lld established_return=%lld\n",
		atomic64_read(&q32_wait_timeout), atomic64_read(&q32_wait_cancel),
		atomic64_read(&q32_lost), atomic64_read(&q32_live_return));
	seq_printf(s, "flow_stalls=%lld\n", atomic64_read(&q31_stalls));
	seq_printf(s, "sw_wait=%lld sw_return=%lld sw_conflict=%lld\n",
		   atomic64_read(&q29_wait), atomic64_read(&q29_return), atomic64_read(&q29_conflict));
	seq_printf(s, "fin_seen=%lld tail_queued=%lld stale_drop=%lld soft_drop=%lld hard_drop=%lld cooldown=%lu\n",
		atomic64_read(&q28_fin), atomic64_read(&q28_tail), atomic64_read(&q28_stale),
		atomic64_read(&q28_soft), atomic64_read(&q28_hard), delay);
	seq_printf(s, "tail_control=%lld tail_unsynced=%lld tail_expired=%lld tail_limit=%lld tx_pressure=%lld recoveries_started=%lld\n",
		atomic64_read(&q30_control), atomic64_read(&q30_unsynced),
		atomic64_read(&q30_expired), atomic64_read(&q30_limit),
		atomic64_read(&q30_transient), atomic64_read(&q30_cooldowns));
	seq_printf(s, "tcp_closed_drop=%lld tcp_drain_drop=%lld cooldown_tx=%lld cooldown_burst=%lld\n",
		   atomic64_read(&q35_closed), atomic64_read(&q35_drain),
		   atomic64_read(&q44_tx_cooldowns), atomic64_read(&q44_burst_cooldowns));
	seq_printf(s, "udp_zero_reject=%lld udp_length_reject=%lld\n",
		   atomic64_read(&q34_zero), atomic64_read(&q34_length));
	seq_printf(s, "first_code=%u first_key=%u first_len=%u first_path=%u first_foe=%u first_tcp=%u first_flags=%u first_remaining=%u\n",
		first.drop_code, first.key, first.len, first.path, first.state, first.tcp, first.flags, first.remaining);
	seq_printf(s, "drop_code=%u drop_key=%u drop_len=%u drop_path=%u drop_foe=%u drop_tcp=%u drop_flags=%u drop_remaining=%u\n",
		drop.drop_code, drop.key, drop.len, drop.path, drop.state, drop.tcp, drop.flags, drop.remaining);
	seq_printf(s, "last_foe=%u last_tcp=%u last_flags=%u last_crsn=%u last_sp=%u last_ring=%u last_idx=%u last_len=%u last_key=%u last_path=%u last_late=%d\n",
		ev.state, ev.tcp, ev.flags, ev.reason, ev.sp, ev.ring, ev.idx, ev.len, ev.key, ev.path, ev.late);
	if (READ_ONCE(qphase) && q10_med_ready()) {
		seq_printf(s, "mdma_ctx=%u mdma_done=%u fdma_done=%u pit_rd=%u cport=%x/%x tables=%d/%d\n",
			   readl(MDMA_TX_CTX_IDX_0), readl(MDMA_TX_DTX_IDX_0),
			   readl(fe_base+0x450c), readl(med_base+0xd4),
			   readl(PPE_DFT_CPORT1), readl(PPE1_DFT_CPORT1),
			   !!readl(PPE_FOE_BASE), !!readl(PPE1_FOE_BASE));
		seq_printf(s, "ap=%08x med_expected=%08x med_actual=%08x count=%u rd=%u wr=%u pit_wr=%u\n",
			   q10_med_host_pa(), qmed_addr(), readl(med_base+0x80),
			   readl(med_base+0x88)&0x3ffff, readl(med_base+0x94)&0x3ffff,
			   readl(med_base+0x90)&0x3ffff, readl(med_base+0xd0)&0x3ffff);
	}
	return 0;
}

static unsigned int tries;
static DEFINE_MUTEX(qenablelock);
static void qcheck(struct work_struct *work);
static DECLARE_DELAYED_WORK(qwork, qcheck);
static ssize_t qenable(struct file *file, const char __user *buf, size_t len, loff_t *pos)
{
	char c;
	int ret = 0;
	struct net_device *net;
	if (!capable(CAP_NET_ADMIN) || !capable(CAP_SYS_ADMIN)) return -EPERM;
	if (len < 1 || len > 2) return -EINVAL;
	if (len == 2 && (get_user(c, buf+1) || c != '\n')) return -EINVAL;
	if (get_user(c, buf) || (c != '1' && c != '0')) return -EINVAL;
	mutex_lock(&qenablelock);
	if (c == '0') { WRITE_ONCE(qpause, true); goto out; }
	if (atomic64_read(&q28_hard) || atomic64_read(&qbad) || atomic64_read(&qbid) ||
	    atomic64_read(&qnonhost)) { ret = -EIO; goto out; }
	if (q28_pending(jiffies)) { ret = -EAGAIN; goto out; }
	if (READ_ONCE(qphase) == 4 && READ_ONCE(qactive)) {
		if (!q10_med_ready() || !qring_valid() || !READ_ONCE(qif)) { ret = -EAGAIN; goto out; }
		WRITE_ONCE(q29_heartbeat, jiffies);
		WRITE_ONCE(qpause, false);
		goto out;
	}
	if (READ_ONCE(qphase) != 2 || READ_ONCE(qerr) || READ_ONCE(qrequested) ||
	    !smp_load_acquire(&qprepared) || !q10_med_ready() || !qring_valid() ||
	    atomic64_read(&qmd) < 1000 || atomic64_read(&qbad) ||
	    atomic64_read(&qbid) || atomic64_read(&qnonhost)) {
		ret = -EAGAIN;
		goto out;
	}
	rcu_read_lock();
	net = dev_get_by_index_rcu(&init_net, READ_ONCE(qif));
	if (!net || !netif_running(net) || !netif_carrier_ok(net) ||
	    net != READ_ONCE(dst_port[1])) ret = -ENETDOWN;
	rcu_read_unlock();
	if (!ret) {
		WRITE_ONCE(q29_heartbeat, jiffies);
		WRITE_ONCE(qpause, false);
		WRITE_ONCE(qrequested, true);
		mod_delayed_work(system_wq, &qwork, 0);
	}
out:
	mutex_unlock(&qenablelock);
	return ret ? ret : len;
}
static const struct proc_ops qops = { .proc_write = qenable };
static void qcheck(struct work_struct *work)
{
	int ret;
	if (qphase >= 3) return;
	if (!qprepared && q10_med_ready()) {
		if (readl(PPE_FOE_BASE) || readl(PPE1_FOE_BASE)) {
			qerr = -EBUSY;
			return;
		}
		ret = ppe_init_mod(qdev);
		if (ret) goto fail;
		if (q33_set(7)) {
			WRITE_ONCE(q33_profile, 6);
			pr_warn("Q10 PPE: idle ages unavailable, retaining SDK settings\n");
		}
		smp_store_release(&qprepared, true);
		pr_info("Q10 PPE: tables and MED defaults ready, binding off\n");
	}
	if (!qprepared || !q10_med_ready() || !qring_valid() || !atomic64_read(&qmd)) {
		if (++tries == 120) {
			qerr = -ETIMEDOUT;
			pr_warn("Q10 PPE: waiting for first valid MED descriptor, continuing to observe\n");
		}
		schedule_delayed_work(&qwork, tries < 120 ? HZ : 5*HZ);
		return;
	}
	qerr = 0;
	qphase = 2;
	if (atomic64_read(&qbad) || atomic64_read(&qbid) || atomic64_read(&qnonhost)) {
		qerr = -EIO;
		return;
	}
	if (!READ_ONCE(qrequested))
		return;
	if (!READ_ONCE(qif) || atomic64_read(&qmd) < 1000) {
		qerr = -ENETDOWN;
		return;
	}
	ret = qalloc(qdev);
	if (ret) goto fail;
	qphase = 3;
	qstart();
	qphase = 4;
	smp_store_release(&qactive, true);
	if (!READ_ONCE(qif) || atomic64_read(&qbad) || atomic64_read(&qbid) ||
	    atomic64_read(&qnonhost)) {
		WRITE_ONCE(qactive, false);
		qerr = -EIO;
		return;
	}
	pr_info("Q10 PPE: LAN downlink enabled, verify EDMA counters\n");
	return;
fail:
	qerr = ret;
	pr_err("Q10 PPE: stage %d failed %d, binding disabled\n", qphase, ret);
}
static int qprobe(struct platform_device *pd)
{
	struct device *dev = &pd->dev;
	struct resource *res;
	int ret;
	if (!of_machine_is_compatible("mediatek,mt6890") || qdev ||
	    !of_property_read_bool(of_root, "compal,med-lab")) return -ENODEV;
	res = platform_get_resource(pd, IORESOURCE_MEM, 0);
	if (!res || res->start != MTK_FE_BASE || resource_size(res) != MTK_FE_RANGE)
		return -EINVAL;
	ret = dma_set_mask_and_coherent(dev, DMA_BIT_MASK(32));
	if (ret) return ret;
	qnclk = devm_clk_bulk_get_all(dev, &qclks);
	if (qnclk != 6) return qnclk < 0 ? qnclk : -EINVAL;
	fe_base = devm_ioremap_resource(dev, res);
	if (IS_ERR(fe_base)) return PTR_ERR(fe_base);
	med_base = devm_ioremap(dev, MTK_MED_BASE, SZ_4K);
	if (!med_base) return -ENOMEM;
	ret = clk_bulk_prepare_enable(qnclk, qclks);
	if (ret) return ret;
	ret = register_netdevice_notifier(&qnb);
	if (ret) {
		clk_bulk_disable_unprepare(qnclk, qclks);
		return ret;
	}
	qdev = pd;
	qphase = 1;
	smp_store_release(&ppe_hook_rx_modem, ppe_rx_modem_handler);
	schedule_delayed_work(&qwork, HZ);
	return 0;
}
static const struct of_device_id qids[] = {
	{ .compatible = "compal,mt6890-ppe-lab" }, {}
};
static struct platform_driver qdriver = {
	.driver = { .name = "q10-ppe-lab", .of_match_table = qids,
		    .suppress_bind_attrs = true }, .probe = qprobe
};
#include "selftest.inc"
static int __init qinit(void)
{
	if (of_machine_is_compatible("linux,dummy-virt") && q19_test()) return -EINVAL;
	proc_create_single("q10_ppe_flows", 0400, NULL, q32_flows);
	proc_create_single("q10_ppe_status", 0400, NULL, qstatus);
	proc_create_single("q10_ppe_snapshot", 0400, NULL, q6sample);
	proc_create("q10_ppe_profile", 0200, NULL, &q33_ops);
	proc_create("q10_ppe_enable", 0200, NULL, &qops);
	return platform_driver_register(&qdriver);
}
device_initcall(qinit);
