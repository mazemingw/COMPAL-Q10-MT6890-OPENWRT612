/* SPDX-License-Identifier: GPL-2.0-only */
/* MT6890 Q10 only. ABI from 4.19.205 mtk_cpufreq_probe/target,
 * mt6880/mcupm_ipi_table.h and mcupm_driver.c (CONFIG_MTK_MET_MEM_ALLOC).
 * This mailbox is dedicated to MCUPM, unrelated to the modem MEDMCU. */
#include <linux/io.h>
#include <linux/iopoll.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/nvmem-consumer.h>
#include <linux/delay.h>
#include <linux/thermal.h>
#define DVFS_BASE 0x11bc00
#define DVFS_CMD 0x37c
#define SLOT_WORDS 20
#define MBOX_BASE 0xc55fb00
#define MBOX_REG 0xc562000
#define EEM_OFF 0x100100
#define EEM_FUSE 0x4b4
struct mcu_state {
 void __iomem *cmd,*mbox,*irq,*eem;
 u32 phys,trim[10],fuses[12];
 struct thermal_zone_device *temp;
};
static int matches_lk(struct device *dev,const void *p)
{
 return !strcmp(dev_name(dev),"q10-lk-devinfo0");
}
static void mcu_unmap(struct mcu_state *s)
{
 if (s->eem) iounmap(s->eem);
 if (s->irq) iounmap(s->irq);
 if (s->mbox) iounmap(s->mbox);
 if (s->cmd) iounmap(s->cmd);
 memset(s,0,sizeof(*s));
}
static int mcu_temp(struct mcu_state *s)
{
 int t;
 if (IS_ERR_OR_NULL(s->temp) || thermal_zone_get_temp(s->temp,&t) ||
     t<0 || t>130000) return -ENODATA;
 return t;
}
static int mcu_check(struct mcu_state *s)
{
 struct device_node *node;
 struct reserved_mem *r;
 struct nvmem_device *f;
 void __iomem *p;
 u32 addr,magic;
 int i,count=0,rc;
 if (!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand") ||
     num_possible_cpus()!=4) return -ENODEV;
 node=of_find_compatible_node(NULL,NULL,"mediatek,mcupm");
 if (node) {of_node_put(node);return -EBUSY;}
 node=of_find_compatible_node(NULL,NULL,"mediatek,reserve-memory-mcupm_share");
 if (!node) return -ENODEV;
 r=of_reserved_mem_lookup(node);
 of_node_put(node);
 if (!r || r->size!=0x210000 || !r->base || r->base>0xff000000) return -EINVAL;
 s->phys=r->base+EEM_OFF;
 node=of_find_node_by_path("/reserved-memory/mblock-8-PICACHU");
 if (!node) return -ENOENT;
 r=of_reserved_mem_lookup(node);
 of_node_put(node);
 if (!r || r->size!=0x80000) return -ENOENT;
 p=ioremap(0x11278f20,4);
 if (!p) return -ENOMEM;
 addr=readl(p);
 iounmap(p);
 if (addr!=r->base) {
  pr_warn("Q10 MCU calibration region mismatch\n");
  return -ERANGE;
 }
 p=ioremap(r->base+0x60000,0x30);
 if (!p) return -ENOMEM;
 magic=readl(p);
 for(i=0;i<10;i++) s->trim[i]=readl(p+4+i*4);
 iounmap(p);
 pr_info("Q10 MCU PICACHU header=%02x status=%u\n",magic>>24,magic&1);
 if ((magic>>24)!=0xa5) return -ENODATA;
 f=nvmem_device_find(NULL,matches_lk);
 if (IS_ERR_OR_NULL(f)) return f?PTR_ERR(f):-ENODEV;
 rc=nvmem_device_read(f,50*4,sizeof(s->fuses),s->fuses);
 nvmem_device_put(f);
 if (rc!=sizeof(s->fuses)) return -ENODATA;
 for (i=0;i<12;i++) if (s->fuses[i] && s->fuses[i]!=~0U) count++;
 if (!count) return -ENODATA;
 s->temp=thermal_zone_get_zone_by_name("cpu_little0");
 rc=mcu_temp(s);
 if (rc<0 || rc>=65000) return -ERANGE;
 s->cmd=ioremap(DVFS_BASE+DVFS_CMD,4);
 s->irq=ioremap(MBOX_REG,0x20);
 s->mbox=ioremap(MBOX_BASE,8*0xa0);
 s->eem=ioremap_wc(s->phys,0x1000);
 if (!s->cmd || !s->irq || !s->mbox || !s->eem) return -ENOMEM;
 pr_info("Q10 MCU preflight temp=%d fuses=%d target=%u tx=%x rx=%x\n",
   rc,count,readl(s->cmd),readl(s->irq),readl(s->irq+16));
 if (readl(s->cmd) || ((readl(s->irq)|readl(s->irq+16))&(BIT(1)|BIT(7)))) return -EBUSY;
 return 0;
}

/* Fixed-size IPI only. Receive slot begins 20 words into each mailbox.
 * No clock or regulator register writes: voltages belong to MCUPM. */
static int mcu_ipi(struct mcu_state *s,int channel,const u32 msg[4])
{
 void __iomem *p=s->mbox+channel*0xa0;
 u32 bit=BIT(channel),v,ack;
 int i,ret;
 if ((readl(s->irq)|readl(s->irq+16))&bit) return -EBUSY;
 for(i=0;i<4;i++) writel(msg[i],p+i*4);
 wmb();
 writel(bit,s->irq+4);
 ret=readl_poll_timeout(s->irq+16,v,v&bit,25,2000000);
 if (ret) {
  pr_err("Q10 MCU IPI %d timeout tx=%x rx=%x\n",channel,readl(s->irq),v);
  return ret;
 }
 writel(bit,s->irq+24);
 ack=readl(p+4*SLOT_WORDS);
 pr_info("Q10 MCU IPI %d reply=%08x tx=%x rx=%x\n",channel,ack,readl(s->irq),readl(s->irq+16));
 if ((s32)ack<0) return -EREMOTEIO;
 return readl_poll_timeout(s->irq,v,!(v&bit),25,10000);
}
static int mcu_prepare(struct mcu_state *s)
{
 const u32 init[4]={0};
 const u32 ee[4]={0,s->phys,0x34,0};
 int i,rc;
 rc=mcu_ipi(s,1,init);
 if (rc) return rc;
 for(i=0;i<10;i++) writel(s->trim[i],s->eem+i*4);
 wmb();
 rc=mcu_ipi(s,7,ee);
 if (rc) return rc;
 for(i=0;i<12;i++) writel(s->fuses[i],s->eem+EEM_FUSE+i*4);
 wmb();
 for(i=0;i<12;i++)
  if (s->fuses[i]!=readl(s->eem+EEM_FUSE+i*4)) return -EIO;
 msleep(40);
 return 0;
}
