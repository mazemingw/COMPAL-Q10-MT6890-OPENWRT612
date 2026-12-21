// SPDX-License-Identifier: GPL-2.0-only
/* Q10 I2C4 clock, from SDK clk-mt6890-impe.c: +0xe00 bit4, no_setclr,
 * 1=gated, 0=running; parent i2c_ck. No charger register is modified.
 */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/of.h>
#include <linux/clk.h>
#include <linux/clk-provider.h>
static void __iomem *base;
static struct clk_hw *hw;
static struct clk *clock;
static DEFINE_SPINLOCK(lock);
static u32 original;
static int __init q10_impe_init(void)
{
 int ret;
 if(!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))return -ENODEV;
 base=ioremap(0x11c46000,0x1000);if(!base)return -ENOMEM;
 original=readl(base+0xe00);
 hw=clk_hw_register_gate(NULL,"q10_impe_i2c4","i2c_ck",0,base+0xe00,4,CLK_GATE_SET_TO_DISABLE,&lock);
 if(IS_ERR(hw)){ret=PTR_ERR(hw);goto unmap;}
 clock=clk_hw_get_clk(hw,NULL);if(IS_ERR(clock)){ret=PTR_ERR(clock);goto unregister;}
 ret=clk_prepare_enable(clock);if(ret){clk_put(clock);goto unregister;}
 pr_info("Q10 IMPE I2C4 clock: %08x -> %08x, rate=%lu\n",original,readl(base+0xe00),clk_get_rate(clock));
 return 0;
unregister:clk_hw_unregister_gate(hw);
unmap:iounmap(base);return ret;
}
static void __exit q10_impe_exit(void)
{
 u32 gate_value;
 clk_disable_unprepare(clock);clk_put(clock);clk_hw_unregister_gate(hw);
 gate_value=readl(base+0xe00);writel((gate_value&~BIT(4))|(original&BIT(4)),base+0xe00);iounmap(base);
}
subsys_initcall(q10_impe_init);module_exit(q10_impe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 SDK IMPE I2C4 gate, preserves charger policy");
