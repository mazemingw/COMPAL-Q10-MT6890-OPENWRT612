// SPDX-License-Identifier: GPL-2.0-only
/* Measure active cycles on the calling CPU over a short, timed interval.
 * No change to the PLL, divider, voltages or the EL0 access policy.
 * Q10-only build, no perf driver. Leave an in-use PMU alone.
 */
#include "measure.h"
static int get_rate(char *buf,const struct kernel_param *kp)
{
 u32 rate=0;
 int cpu,err=active_khz(&rate);
 if (err==-EBUSY) {
  /* One shared CPU cluster. Do not reconfigure an occupied PMU. */
  for_each_online_cpu(cpu) {
   if (!smp_call_function_single(cpu,measure_other,&rate,1) && rate)
    break;
  }
 }
 return rate?sysfs_emit(buf,"%u\n",rate):err;
}
static const struct kernel_param_ops rate_ops={.get=get_rate};
module_param_cb(active_khz,&rate_ops,NULL,0444);

static int __init rate_init(void) { return 0; }
static void __exit rate_exit(void) {}
module_init(rate_init);
module_exit(rate_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 Cortex-A55 active frequency sample");
