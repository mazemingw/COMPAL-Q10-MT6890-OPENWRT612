// SPDX-License-Identifier: GPL-2.0-only
/* MT6330 SDK VUSB enable/monitor. No voltage or charger register changes. */
#include <linux/module.h>
#include <linux/of.h>
#include <linux/spmi.h>
#include <linux/delay.h>
static bool enable;
module_param(enable,bool,0444);
static int __init q10_vusb_init(void)
{
 struct device_node *np;struct spmi_device *s;u8 id[2],con,mon;int ret;
 if(!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))return -ENODEV;
 np=of_find_compatible_node(NULL,NULL,"compal,q10-mt6330-rf");if(!np)return -ENODEV;
 s=spmi_find_device_by_of_node(np);of_node_put(np);if(!s)return -EPROBE_DEFER;
 ret=spmi_ext_register_readl(s,0xa,id,2);if(ret)goto out;
 if(id[0]!=0x30||id[1]!=0x30){ret=-ENODEV;goto out;}
 ret=spmi_ext_register_readl(s,0x1c97,&con,1);if(ret)goto out;
 ret=spmi_ext_register_readl(s,0x1c9a,&mon,1);if(ret)goto out;
 pr_info("Q10 VUSB: CON0=%02x MON=%02x (B_EN=%u B_STB=%u L_EN=%u L_STB=%u)\n",con,mon,mon&1,(mon>>1)&1,(mon>>3)&1,(mon>>4)&1);
 if(enable&&!(con&1)){
  con|=1;ret=spmi_ext_register_writel(s,0x1c97,&con,1);if(ret)goto out;
  usleep_range(1000,1500);ret=spmi_ext_register_readl(s,0x1c9a,&mon,1);
  pr_info("Q10 VUSB enabled, MON=%02x\n",mon);
 }
out:put_device(&s->dev);return ret;
}
static void __exit q10_vusb_exit(void){}
module_init(q10_vusb_init);module_exit(q10_vusb_exit);
MODULE_LICENSE("GPL");
