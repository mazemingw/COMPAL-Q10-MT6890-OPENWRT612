/* SPDX-License-Identifier: GPL-2.0-only */
/* MT6890 Lab6. Same read-only offsets as the two Lab5 v2 board samples.
 * Only the explicit diagnostics reader requests this additional snapshot. */
#include <linux/of_address.h>
static bool q6match(struct device_node *n, int i, u64 base)
{
	struct resource r;
	return n && !of_address_to_resource(n, i, &r) &&
		r.start == base && resource_size(&r) >= SZ_4K;
}
static int q6sample(struct seq_file *s, void *arg)
{
	struct device_node *dp;
	void __iomem *d, *ss;
	bool valid;
	if (!capable(CAP_SYS_ADMIN)) return -EPERM;
	if (READ_ONCE(qphase) < 2 || !q10_med_ready() || !qring_valid())
		return 0;
	dp = of_find_compatible_node(NULL, NULL, "mediatek,dpmaif");
	valid = q6match(dp, 1, 0x1022d000) && q6match(dp, 5, 0x15b38000);
	of_node_put(dp);
	if (!valid || readl(med_base+0x88) != 5780 ||
	    readl(med_base+0x80) != 0x1d258fe0 || readl(fe_base+0x4004) != 12150)
		return 0;
	d = ioremap(0x1022d000, SZ_4K);
	ss = ioremap(0x15b28000, SZ_4K);
	if (d && ss && q10_med_ready() && qring_valid()) {
		seq_printf(s, "ssr0_wr=%u ssr0_rd=%u ssr0_tx_wr=%u ssr0_tx_rd=%u ssr1_wr=%u ssr1_rd=%u\n",
			readl(ss+0x10)&0x3ffff, readl(ss+0x14)&0x3ffff,
			readl(ss+0x90)&0x3ffff, readl(ss+0x94)&0x3ffff,
			readl(med_base+0x10)&0x3ffff, readl(med_base+0x14)&0x3ffff);
		seq_printf(s, "bat_wr=%u bat_rd=%u pit2=%u pit3=%u ul2=%u ul23=%u\n",
			readl(d+0xcdc)&0x3ffff, readl(d+0xcd8)&0x3ffff,
			readl(d+0xcec), readl(d+0xc60), readl(d+0xd78), readl(d+0xd88));
	}
	if (ss) iounmap(ss);
	if (d) iounmap(d);
	return 0;
}

