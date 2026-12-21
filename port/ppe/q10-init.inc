/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/rtnetlink.h>

static int qnotify(struct notifier_block *nb, unsigned long ev, void *ctx)
{
	struct net_device *dev = netdev_notifier_info_to_dev(ctx);
	if (dev_net(dev) != &init_net) return NOTIFY_DONE;
	if (ev == NETDEV_REGISTER && !strcmp(dev->name, "usb0") &&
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
static bool qpause;

int q10_usb_egress(struct sk_buff *skb, struct net_device *net);
int q10_usb_egress(struct sk_buff *skb, struct net_device *net)
{
	struct foe_entry *entry;
	int ret = 1;
	u32 key;
	if (!smp_load_acquire(&qactive) || !skb || net != READ_ONCE(dst_port[1]) ||
	    skb->dev != net || !IS_SPACE_AVAILABLE_HEAD(skb) ||
	    skb_cloned(skb) || skb_shared(skb) || !q10_med_ready() ||
	    FOE_TAG_PROTECT(skb) != TAG_PROTECT ||
	    FOE_MAGIC_TAG(skb) != FOE_MAGIC_MED || FOE_SP(skb) != MDMA_PSE_PORT)
		return 1;
	atomic64_inc(&qtx);
	key = FOE_ENTRY_NUM(skb);
	if (key >= FOE_4TB_SIZ - 1 || FOE_ALG(skb)) return 1;
	entry = &ppe1_foe_base[key];
	if (FOE_AI(skb) == HIT_BIND_KEEPALIVE_DUP_OLD_HDR ||
	    FOE_AI(skb) == HIT_BIND_KEEPALIVE_MC_NEW_HDR)
		return entry->bfib1.state == BIND ? 0 : 1;
	if (FOE_AI(skb) != HIT_UNBIND_RATE_REACH || READ_ONCE(qpause)) return 1;
	atomic64_inc(&qrate);
	if (!qflow(skb, &entry->ipv4_hnapt)) {
		atomic64_inc(&qctmiss);
		return 1;
	}
	atomic64_inc(&qeligible);
	spin_lock_bh(&qbind_lock);
	if (entry->bfib1.state == UNBIND && entry->bfib1.pkt_type == IPV4_HNAPT &&
	    READ_ONCE(qactive) && !READ_ONCE(qpause) && net == READ_ONCE(dst_port[1])) {
		atomic64_inc(&qattempt);
		ret = ppe_tx_rndis_handler(skb);
		dma_wmb();
		if (entry->bfib1.state == BIND) {
			if (atomic64_inc_return(&qbind) == 1)
				pr_info("Q10 PPE: first USB IPv4 BIND\n");
		} else
			atomic64_inc(&qreject);
	} else atomic64_inc(&qstatefail);
	spin_unlock_bh(&qbind_lock);
	return ret;
}

static int qstatus(struct seq_file *s, void *v)
{
	seq_printf(s, "stage=%d errno=%d med_ready=%d usb_ifindex=%d binding_enabled=%d\n",
		   READ_ONCE(qphase), READ_ONCE(qerr), q10_med_ready(), READ_ONCE(qif),
		   READ_ONCE(qactive));
	seq_printf(s, "med_consumed=%lld med_rejected=%lld skipped=%lld usb_tagged=%lld bind_transitions=%lld\n",
		   atomic64_read(&qmd), atomic64_read(&qbad), atomic64_read(&qskip),
		   atomic64_read(&qtx), atomic64_read(&qbind));
	seq_printf(s, "edma_rx=%lld usb_queued=%lld edma_drops=%lld\n",
		   atomic64_read(&qedma), atomic64_read(&qout), atomic64_read(&qdrop));
	seq_printf(s, "lab=5 not_ready=%lld layout=%lld index=%lld empty=%lld busy=%lld nonhost=%lld\n",
		   atomic64_read(&qnotready), atomic64_read(&qlayout), atomic64_read(&qindex),
		   atomic64_read(&qempty), atomic64_read(&qbusy), atomic64_read(&qnonhost));
	seq_printf(s, "bid_mismatch=%lld rate_hits=%lld eligible=%lld\n",
		   atomic64_read(&qbid), atomic64_read(&qrate), atomic64_read(&qeligible));
	seq_printf(s, "paused=%d ct_miss=%lld state_miss=%lld attempted=%lld bind_reject=%lld\n",
		   READ_ONCE(qpause), atomic64_read(&qctmiss), atomic64_read(&qstatefail),
		   atomic64_read(&qattempt), atomic64_read(&qreject));
	seq_printf(s, "bad_meta=%lld bad_foe=%lld bad_output=%lld\n",
		   atomic64_read(&qbadmeta), atomic64_read(&qinvalid), atomic64_read(&qbadout));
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
static bool qprepared, qrequested;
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
	if (READ_ONCE(qphase) == 4 && READ_ONCE(qactive)) {
		WRITE_ONCE(qpause, c == '0');
		goto out;
	}
	if (c == '0') { ret = -EAGAIN; goto out; }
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
	pr_info("Q10 PPE: USB downlink experiment armed, verify EDMA counters\n");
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
static int __init qinit(void)
{
	proc_create_single("q10_ppe_status", 0400, NULL, qstatus);
	proc_create("q10_ppe_enable", 0200, NULL, &qops);
	return platform_driver_register(&qdriver);
}
device_initcall(qinit);
