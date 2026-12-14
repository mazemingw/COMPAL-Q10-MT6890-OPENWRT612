// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/clk.h>
#include <linux/sysfs.h>
static ssize_t pll_hz_show(struct device *dev,struct device_attribute *a,char *b)
{return sysfs_emit(b,"%lu\n",clk_get_rate(dev_get_drvdata(dev)));}
static DEVICE_ATTR_RO(pll_hz);
static int q10_clock_probe(struct platform_device *p)
{
 struct clk *c=devm_clk_get(&p->dev,NULL);if(IS_ERR(c))return PTR_ERR(c);
 platform_set_drvdata(p,c);return device_create_file(&p->dev,&dev_attr_pll_hz);
}
static void q10_clock_remove(struct platform_device *p){device_remove_file(&p->dev,&dev_attr_pll_hz);}
static const struct of_device_id ids[]={{.compatible="compal,q10-cpu-clock"},{}};
MODULE_DEVICE_TABLE(of,ids);
static struct platform_driver drv={.probe=q10_clock_probe,.remove=q10_clock_remove,.driver={.name="q10-cpu-clock",.of_match_table=ids}};
module_platform_driver(drv);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Read-only Q10 CPU PLL clock reporting; no frequency/voltage changes");
