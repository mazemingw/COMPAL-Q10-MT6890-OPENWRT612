// SPDX-License-Identifier: GPL-2.0-only
/* MODEM2 only: PMIC reads on LK-initialized AP SWINF2; no PMIC writes.
 * PMIF ACC receives only the fixed EXT_LONG_READ command and VLD_CLR its ACK.
 * Refuse use when the kernel has an SPMI owner or when LK did not initialize it.
 */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/iopoll.h>
#include <linux/of.h>
#include "q10-rf-lp-table.h"
static char snapshot[4096];
static int pmic_read(void __iomem *base,u16 address,u8 *value)
{
 u32 state; int ret;
 ret=readl_poll_timeout(base+0x8a8,state,((state>>1)&7)==0,10,10000);
 if(ret)return ret;
 /* type=3, write=0, SID=4, one byte; address cannot set command bits. */
 writel(0xc4000000U | address,base+0x880);
 ret=readl_poll_timeout(base+0x8a8,state,((state>>1)&7)==6,10,10000);
 if(ret)return ret;
 *value=readl(base+0x894)&0xff;
 writel(1,base+0x8a4);
 return 0;
}
static int get_snapshot(char *buffer,const struct kernel_param *kp)
{ return scnprintf(buffer,PAGE_SIZE,"%s",snapshot); }
static const struct kernel_param_ops snapshot_ops={.get=get_snapshot};
module_param_cb(snapshot,&snapshot_ops,NULL,0444);
static int __init pmif_ro_init(void)
{
 void __iomem *base; int ret,i,used=0;u8 low,high,value;
 if(IS_ENABLED(CONFIG_SPMI))return -EBUSY;
 if(!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))return -ENODEV;
 base=ioremap(0x10026000,0x8f0);if(!base)return -ENOMEM;
 if(!(readl(base)&1)){ret=-ENODEV;goto done;}
 ret=pmic_read(base,Q10_MT6330_SWCID0,&low);if(ret)goto done;
 ret=pmic_read(base,Q10_MT6330_SWCID1,&high);if(ret)goto done;
 if(low!=0x30||high!=0x30){ret=-ENODEV;goto done;}
 used+=scnprintf(snapshot+used,sizeof(snapshot)-used,"PMIC=3030, reads only, AP SWINF2\n");
 for(i=0;i<(int)ARRAY_SIZE(q10_rf_fields);i++) {
  ret=pmic_read(base,q10_rf_fields[i].address,&value);if(ret)goto done;
  used+=scnprintf(snapshot+used,sizeof(snapshot)-used,"%04x=%02x mask=%02x wanted=%02x %s\n",q10_rf_fields[i].address,value,q10_rf_fields[i].mask,q10_rf_fields[i].value,q10_rf_fields[i].name);
 }
done:iounmap(base);return ret;
}
static void __exit pmif_ro_exit(void) { }
module_init(pmif_ro_init);module_exit(pmif_ro_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 LK PMIF read-only fixed RF control snapshot; MODEM2 only");
