// SPDX-License-Identifier: GPL-2.0-only
/* Read only: addresses/bits from the vendor MT6890 ATF mt_spm_reg.h. */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/of.h>
#include <linux/errno.h>

static int __init q10_usb_guard_init(void)
{
	void __iomem *spm;
	u32 usb, phy, sta, sta2;
	if (!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))
		return -ENODEV;
	spm = ioremap(0x10006000, 0x1000);
	if (!spm) return -ENOMEM;
	usb = readl(spm + 0x340);
	phy = readl(spm + 0x31c);
	sta = readl(spm + 0x16c);
	sta2 = readl(spm + 0x170);
	iounmap(spm);
	pr_info("Q10 USB power guard: SSUSB=%08x PHY=%08x STATUS=%08x/%08x; read only\n",
		usb, phy, sta, sta2);
	/* ON + ON_2ND + RST_B, with isolation and clock-disable both clear. */
	if ((usb & 0x1f) != 0x0d || (phy & 0x1f) != 0x0d) {
		pr_err("Q10 USB: power-domain bring-up is required; refusing MTU3 access\n");
		return -EHOSTDOWN;
	}
	return 0;
}
static void __exit q10_usb_guard_exit(void) { }
module_init(q10_usb_guard_init);
module_exit(q10_usb_guard_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 read-only USB power-state guard, no register writes");
