// SPDX-License-Identifier: GPL-2.0
/* One read-only SSR1 snapshot on Lab1 stage 1. No writes, interrupts, or hooks. */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/of.h>
#include <linux/of_address.h>
extern phys_addr_t gMedmcuHnatInfoHostPhyBase, gMedmcuPitNatPhyBase;
extern unsigned long long gMedmcuHnatInfoHostSize;
extern unsigned int is_scp_ready(unsigned int id);
static int __init q10_snapshot(void)
{
	struct device_node *dp, *ppe;
	struct resource r;
	void __iomem *reg;
	u32 lo, hi, cnt, rd, wr, busy, pit;
	int ret;
	if (!of_machine_is_compatible("mediatek,mt6890") ||
	    !of_property_read_bool(of_root, "compal,med-lab") ||
	    !is_scp_ready(0) || !gMedmcuHnatInfoHostPhyBase ||
	    gMedmcuHnatInfoHostSize != 0xb4a0) return -ENODEV;
	ppe = of_find_compatible_node(NULL, NULL, "compal,mt6890-ppe-lab");
	if (!ppe) return -ENODEV;
	ret = of_property_read_bool(ppe, "compal,usb-downlink");
	of_node_put(ppe);
	if (ret) return -ENODEV;
	dp = of_find_compatible_node(NULL, NULL, "mediatek,dpmaif");
	if (!dp) return -ENODEV;
	ret = of_address_to_resource(dp, 5, &r);
	of_node_put(dp);
	if (ret || r.start != 0x15b38000 || resource_size(&r) != 0x1000) return -EINVAL;
	reg = ioremap(r.start, resource_size(&r));
	if (!reg) return -ENOMEM;
	lo = readl(reg + 0x80);
	hi = readl(reg + 0x84);
	cnt = readl(reg + 0x88);
	rd = readl(reg + 0x94) & 0x3ffff;
	wr = readl(reg + 0x90) & 0x3ffff;
	busy = readl(reg + 0xb4) >> 31;
	pit = readl(reg + 0xd0) & 0x3ffff;
	iounmap(reg);
	pr_info("q10-ring-ro: expected=%llx actual=%08x:%08x size_raw=%08x pit_base=%llx\n",
		(u64)gMedmcuHnatInfoHostPhyBase, hi, lo, cnt, (u64)gMedmcuPitNatPhyBase);
	cnt &= 0x3ffff;
	pr_info("q10-ring-ro: slots=%u max=5780 rd=%u wr=%u busy=%u pit_wr=%u addr_ok=%d count_ok=%d index_ok=%d empty=%d\n",
		cnt,rd,wr,busy,pit,lo == gMedmcuHnatInfoHostPhyBase && !(hi & 255),
		cnt > 0 && cnt <= 5780, rd < cnt && wr < cnt, rd == wr);
	return 0;
}
static void __exit q10_snapshot_exit(void) {}
module_init(q10_snapshot);
module_exit(q10_snapshot_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 Lab1 stage 1 read-only SSR1 check");
