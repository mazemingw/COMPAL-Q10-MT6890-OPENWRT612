/* SPDX-License-Identifier: GPL-2.0-only */
/* MT6890 Q10, firmware RV33_A. No voltage, clock, GPIO, THERM or IRQ-mask
 * writes. Only the AP->MCUPM ABI. All accesses serialized by one caller. */
#include <linux/io.h>
#include <linux/iopoll.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/nvmem-consumer.h>
#include <linux/delay.h>
#include <linux/thermal.h>
#include <linux/sched/clock.h>
#include <asm/arch_timer.h>
#include "measure.h"
#define DVFS_BASE 0x11bc00
#define DVFS_CMD 0x37c
#define MBOX_BASE 0xc55fb00
#define MBOX_REG 0xc562000
#define PLT_SIZE 0x100100
#define EEM_FUSE 0x4b4
#define EEM_SIZE 0x518
#define PLT_INIT 0x504c5401
#define LOG_INIT 0x504c5402
#define USED_MBOX (BIT(0)|BIT(1)|BIT(4)|BIT(7))
struct mcu_state {
 void __iomem *repo,*mbox,*irq,*shm;
 u32 phys,trim[10],fuses[12];
 u8 version;
 struct thermal_zone_device *temp,*soc;
};
static struct mcu_state mcu;
static int matches_lk(struct device *dev,const void *p)
{
 return !strcmp(dev_name(dev),"q10-lk-devinfo0");
}
static void hw_close(void)
{
 if (mcu.shm) iounmap(mcu.shm);
 if (mcu.irq) iounmap(mcu.irq);
 if (mcu.mbox) iounmap(mcu.mbox);
 if (mcu.repo) iounmap(mcu.repo);
 memset(&mcu,0,sizeof(mcu));
}
static int get_temp_mc(void)
{
 int t,hot;
 if (IS_ERR_OR_NULL(mcu.temp) || IS_ERR_OR_NULL(mcu.soc) ||
     thermal_zone_get_temp(mcu.soc,&hot) ||
     thermal_zone_get_temp(mcu.temp,&t) ||
     t<0 || t>130000 || hot<0 || hot>130000) return -ENODATA;
 return max(t,hot);
}
static int get_rate_khz(void)
{
 int cpu;
 u32 khz=0;
 if (!active_khz(&khz)) return khz;
 for_each_online_cpu(cpu)
  if (!smp_call_function_single(cpu,measure_other,&khz,1) && khz) return khz;
 return -EAGAIN;
}
static int hw_open(void)
{
 struct device_node *node;
 struct reserved_mem *r;
 struct nvmem_device *f;
 void __iomem *p;
 u32 addr,magic;
 int i,count=0,rc;
 if (!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand") ||
     num_possible_cpus()!=4 || num_online_cpus()!=4) return -ENODEV;
 node=of_find_compatible_node(NULL,NULL,"mediatek,mcupm");
 if (node) {of_node_put(node);return -EBUSY;}
 node=of_find_compatible_node(NULL,NULL,"mediatek,reserve-memory-mcupm_share");
 if (!node) return -ENODEV;
 r=of_reserved_mem_lookup(node);
 of_node_put(node);
 if (!r || r->size!=0x210000 || !r->base || r->base>0xff000000) return -EINVAL;
 mcu.phys=r->base;
 node=of_find_node_by_path("/reserved-memory/mblock-8-PICACHU");
 if (!node) return -ENOENT;
 r=of_reserved_mem_lookup(node);
 of_node_put(node);
 if (!r || r->size!=0x80000) return -ENOENT;
 p=ioremap(0x11278f20,4);
 if (!p) return -ENOMEM;
 addr=readl(p);
 iounmap(p);
 if (addr!=r->base) return -ERANGE;
 p=ioremap(r->base+0x60000,0x30);
 if (!p) return -ENOMEM;
 magic=readl(p);
 for(i=0;i<10;i++) mcu.trim[i]=readl(p+4+i*4);
 iounmap(p);
 if ((magic>>24)!=0xa5) return -ENODATA;
 f=nvmem_device_find(NULL,matches_lk);
 if (IS_ERR_OR_NULL(f)) return f?PTR_ERR(f):-ENODEV;
 rc=nvmem_device_read(f,50*4,sizeof(mcu.fuses),mcu.fuses);
 nvmem_device_put(f);
 if (rc!=sizeof(mcu.fuses)) return -ENODATA;
 for (i=0;i<12;i++) if (mcu.fuses[i] && mcu.fuses[i]!=~0U) count++;
 if (!count) return -ENODATA;
 mcu.temp=thermal_zone_get_zone_by_name("cpu_little0");
 mcu.soc=thermal_zone_get_zone_by_name("soc_max");
 rc=get_temp_mc();
 if (rc<0 || rc>=50000) return -ERANGE;
 mcu.repo=ioremap(DVFS_BASE,0x1400);
 mcu.irq=ioremap(MBOX_REG,0x20);
 mcu.mbox=ioremap(MBOX_BASE,8*0xa0);
 mcu.shm=ioremap_wc(mcu.phys,PLT_SIZE+0x1000);
 if (!mcu.repo || !mcu.irq || !mcu.mbox || !mcu.shm) return -ENOMEM;
 pr_info("q10-dvfs: verified PICACHU and %d calibration words, hottest=%d target=%u tx=%x rx=%x\n",
   count,rc,readl(mcu.repo+DVFS_CMD),readl(mcu.irq),readl(mcu.irq+16));
 if (readl(mcu.repo+DVFS_CMD) ||
     ((readl(mcu.irq)|readl(mcu.irq+16))&USED_MBOX)) return -EBUSY;
 return 0;
}
static int hw_ipi(int ch,const u32 *msg,int words)
{
 void __iomem *p=mcu.mbox+ch*0xa0;
 u32 bit=BIT(ch),v,ack;
 int i,ret;
 if ((readl(mcu.irq)|readl(mcu.irq+16))&bit) return -EBUSY;
 for(i=0;i<words;i++) writel(msg[i],p+i*4);
 wmb();
 writel(bit,mcu.irq+4);
 ret=readl_poll_timeout(mcu.irq+16,v,v&bit,25,200000);
 if (ret) {
  pr_err("q10-dvfs: IPI %d timeout tx=%x rx=%x\n",ch,readl(mcu.irq),v);
  return ret;
 }
 writel(bit,mcu.irq+24);
 ack=readl(p+80);
 pr_info("q10-dvfs: IPI %d reply=%08x tx=%x rx=%x\n",ch,ack,readl(mcu.irq),readl(mcu.irq+16));
 if ((ch==0 && !ack) || (ch!=0 && (s32)ack<0)) return -EREMOTEIO;
 ret=readl_poll_timeout(mcu.irq,v,!(v&bit),25,10000);
 if (ret) return ret;
 return readl_poll_timeout(mcu.irq+16,v,!(v&bit),25,10000);
}
static void hw_timesync(void)
{
 void __iomem *slot=mcu.mbox+4*0xa0+12*4;
 u64 tick=arch_timer_read_counter(),ns=sched_clock();
 u32 tag=((++mcu.version)&7)<<28;
 writel((upper_32_bits(tick)&0xfffffff)|tag,slot);
 wmb();
 writel(lower_32_bits(tick),slot+4);
 wmb();
 writel(lower_32_bits(ns),slot+12);
 wmb();
 writel((upper_32_bits(ns)&0xfffffff)|tag,slot+8);
 wmb();
}
static int hw_platform(void)
{
 /* Layout used by mcupm_plt_init and mcupm_logger_init. Logging disabled. */
 const u32 head[]={PLT_INIT,16,PLT_SIZE,16,LOG_INIT,24,0,24,32,0x100000,0,0};
 const u32 msg[]={PLT_INIT,mcu.phys,PLT_SIZE};
 int i,rc;
 for(i=0;i<ARRAY_SIZE(head);i++) writel(head[i],mcu.shm+4*i);
 writel(PLT_INIT,mcu.shm+PLT_SIZE-4);
 wmb();
 for(i=0;i<ARRAY_SIZE(head);i++)
  if (readl(mcu.shm+4*i)!=head[i]) return -EIO;
 rc=hw_ipi(0,msg,ARRAY_SIZE(msg));
 if (!rc) hw_timesync();
 return rc;
}
static int hw_prepare(void)
{
 const u32 init[4]={0};
 /* The Q10 RV33_A handler compares word 2 to sizeof(eemsn_log)=0x518;
  * the AP's smaller 0x34 header is not the complete shared structure. */
 const u32 ee[4]={0,mcu.phys+PLT_SIZE,EEM_SIZE,0};
 void __iomem *log=mcu.shm+PLT_SIZE;
 int i,rc;
 BUILD_BUG_ON(EEM_FUSE+sizeof(mcu.fuses)>EEM_SIZE);
 for(i=0;i<10;i++) writel(mcu.trim[i],log+i*4);
 for(i=0;i<12;i++) writel(mcu.fuses[i],log+EEM_FUSE+i*4);
 wmb();
 for(i=0;i<12;i++)
  if (mcu.fuses[i]!=readl(log+EEM_FUSE+i*4)) return -EIO;
 rc=hw_ipi(1,init,ARRAY_SIZE(init));
 if (rc) return rc;
 rc=hw_ipi(7,ee,ARRAY_SIZE(ee));
 if (rc) return rc;
 msleep(30);
 return 0;
}
static int hw_request(unsigned int index)
{
 writel(index,mcu.repo+DVFS_CMD);
 return readl(mcu.repo+DVFS_CMD)==index?0:-EIO;
}
static void hw_report(void)
{
 pr_info("q10-dvfs: request=%u stage=%x status=%x limit=%x slot=%x freq=%u kHz max_temp=%d\n",
  readl(mcu.repo+DVFS_CMD),readl(mcu.repo+0x2c4),
  readl(mcu.repo+0x354),readl(mcu.repo+0x1208),
  readl(mcu.repo+0x1214),get_rate_khz(),get_temp_mc());
}
