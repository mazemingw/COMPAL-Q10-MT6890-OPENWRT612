// SPDX-License-Identifier: GPL-2.0-only
/* Fixed, read-only always-on status registers for the Q10 modem handshake. */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/of.h>
static const struct { unsigned long base; u32 offset; const char *name; } regs[] = {
	{0x10006000,0x300,"SPM_MD1_PWR"}, {0x10006000,0x398,"SPM_BUCK_ISO"},
	{0x10006000,0x16c,"SPM_STATUS"}, {0x10006000,0x170,"SPM_STATUS2"},
	{0x10001000,0xf0c,"MD_SRCCLKENA"}, {0x10001000,0x228,"MD_BP0"},
	{0x10001000,0xb90,"MD_BP1"}, {0x10001000,0xbb0,"MD_BP2"},
	{0x10001000,0x94,"INFRA_CG3"},
	{0x10012000,0x000,"DVFS_CONTROL"}, {0x10012000,0x00c,"DVFS_SW_REQ"},
	{0x10012000,0xd44,"DVFS_LEVEL"}, {0x10012000,0xd70,"DVFS_FORCE"},
};
static int snapshot_get(char *buffer, const struct kernel_param *kp)
{
	unsigned int i; int used=0; void __iomem *base;
	if (!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand")) return -ENODEV;
	for (i=0;i<ARRAY_SIZE(regs);i++) {
		base=ioremap(regs[i].base,0x1000);
		if (!base) return -ENOMEM;
		used+=scnprintf(buffer+used,PAGE_SIZE-used,"%s=%08x\n",regs[i].name,readl(base+regs[i].offset));
		iounmap(base);
	}
	return used;
}
static const struct kernel_param_ops snapshot_ops={.get=snapshot_get};
module_param_cb(snapshot,&snapshot_ops,NULL,0444);
static int __init q10_md_diag_init(void)
{
	return of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand") ? 0 : -ENODEV;
}
static void __exit q10_md_diag_exit(void) { }
module_init(q10_md_diag_init);module_exit(q10_md_diag_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 fixed read-only modem power and DVFS snapshot");
