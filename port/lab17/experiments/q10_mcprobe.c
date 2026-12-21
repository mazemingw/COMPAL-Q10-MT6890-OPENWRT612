// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include "mcupm.h"
#include "measure.h"
static bool trial;
module_param(trial,bool,0400);
static int measured(void)
{
 u32 rate=0;
 int cpu;
 for_each_online_cpu(cpu) {
  if (!smp_call_function_single(cpu,measure_other,&rate,1) && rate)
   return rate/1000;
 }
 return -ENODATA;
}
static int attempt(struct mcu_state *m,int idx)
{
 int mhz,t;
 writel(idx,m->cmd);
 msleep(200);
 t=mcu_temp(m);
 mhz=measured();
 pr_info("Q10 MCU index=%d readback=%u measured_MHz=%d temp=%d\n",
  idx,readl(m->cmd),mhz,t);
 if(t<0 || t>=65000 || readl(m->cmd)!=idx) return -EIO;
 return abs(mhz-(idx==6?1060:1134))>20?-ERANGE:0;
}
static int __init check_init(void)
{
 struct mcu_state m={};
 int ret=mcu_check(&m);
 pr_info("Q10 MCU validation rc=%d\n",ret);
 if(!ret && trial) {
  int rate=measured();
  pr_info("Q10 MCU baseline MHz=%d\n",rate);
  if(rate<960 || rate>1030) ret=-ERANGE;
  if(!ret) ret=mcu_prepare(&m);
  if(!ret) {
   int t=mcu_temp(&m);
   pr_info("Q10 MCU calibrated target=%u MHz=%d temp=%d\n",readl(m.cmd),measured(),t);
   if(t<0||t>=65000)ret=-ERANGE;
   else if(!(ret=attempt(&m,6))) {
    ret=attempt(&m,7);
    if(attempt(&m,6))ret=-EIO;
   }
  }
  pr_info("Q10 MCU trial rc=%d\n",ret);
 }
 mcu_unmap(&m);
 return ret;
}
static void __exit check_exit(void) {}
module_init(check_init);
module_exit(check_exit);
MODULE_LICENSE("GPL");
