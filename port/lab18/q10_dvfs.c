// SPDX-License-Identifier: GPL-2.0-only
/* Q10 / one shared CPUFreq policy. Kernel commands go to MCUPM only.
 * hw.h is not included in the QEMU test module. */
#include <linux/module.h>
#include <linux/cpufreq.h>
#include <linux/workqueue.h>
#include <linux/reboot.h>
#include <linux/delay.h>
#include <linux/jiffies.h>
#ifdef Q10_SIM
#include "sim.h"
#else
#include "hw.h"
#endif
#include "steps.h"

static struct cpufreq_frequency_table qtable[N_OPPS+1];
static unsigned int ceiling=CHECK_IDX;
static unsigned int boot_max;
#ifdef Q10_VALIDATE
/* Validation build for RAM only. Verify each adjacent operating point
 * before releasing the cluster to the governor. */
static int walk_table(void)
{
 int i,j,ret,t;
 for (i=CHECK_IDX;i<=ceiling;i++){
  t=get_temp_mc();
  if(t<0 || t>=50000) return -EOVERFLOW;
  ret=switch_index(i,ceiling);
  hw_report();
  if(ret)return ret;
  for(j=0;j<8;j++){
   msleep(100);
   t=get_temp_mc();
   if(t<0 || t>=52000)return -EOVERFLOW;
  }
  ret=verify_index(i);
  if(ret)return ret;
 }
 return switch_index(NORMAL_IDX,ceiling);
}
#endif
static int error;
static bool ready,exiting;
static unsigned long next_sync;
static DEFINE_MUTEX(dvfs_lock);
static void monitor(struct work_struct *w);
static DECLARE_DELAYED_WORK(health,monitor);
module_param(ceiling,uint,0444);
module_param_named(confirmed,good,uint,0444);
module_param_named(last_index,last_ok,int,0444);
module_param(error,int,0444);
module_param(ready,bool,0444);

/* A latched failure never triggers a second initialization. Request the
 * minimum once only if temperature has risen, otherwise don't issue
 * further commands after a lost acknowledgement. */
static void latch(int rc)
{
 if (error) return;
 error=rc;
 ready=false;
 if (rc==-EOVERFLOW && last_ok>0) {
  int ret=hw_request(0);
  if(!ret && !verify_index(0)) last_ok=0;
 }
 hw_report();
 pr_err("q10-dvfs: stopped rc=%d, restart to restore boot clocks\n",rc);
}
static int effective_max(int t)
{
 if (t<0 || t>=75000) return -EOVERFLOW;
 if (t>=65000) return NORMAL_IDX;
 if (t>=58000) return min(boot_max,10U);
 return boot_max;
}
static unsigned int allowed;
static int verify_policy(struct cpufreq_policy_data *p)
{
 cpufreq_verify_within_limits(p,rates[0],rates[READ_ONCE(allowed)]);
 return cpufreq_generic_frequency_table_verify(p);
}
static int setup(struct cpufreq_policy *p)
{
 if (last_ok<0 || error) return -EIO;
 cpufreq_generic_init(p,qtable,8000000);
 p->cur=rates[last_ok];
 return 0;
}
static int target(struct cpufreq_policy *p,unsigned int index)
{
 int ret,limit;
 mutex_lock(&dvfs_lock);
 if (error || exiting) { ret=-EIO;goto out; }
 limit=effective_max(get_temp_mc());
 if(limit<0){ret=limit;latch(ret);goto out;}
 if(index>limit || index>READ_ONCE(allowed)){ret=-EAGAIN;goto out;}
 ret=switch_index(index,boot_max);
 if (ret) latch(ret);
out:
 mutex_unlock(&dvfs_lock);
 return ret;
}
static struct cpufreq_driver qdriver={
 .name="q10-mcupm",
 .init=setup,
 .verify=verify_policy,
 .target_index=target,
 .attr=cpufreq_generic_attr,
};
static void monitor(struct work_struct *w)
{
 int limit,t;
 bool update=false;
 mutex_lock(&dvfs_lock);
 if(error || exiting) goto out;
 t=get_temp_mc();
 limit=effective_max(t);
 if(limit<0){latch(limit);goto out;}
 if (limit<allowed || (limit>allowed && t<55000)){
  WRITE_ONCE(allowed,limit);
  update=true;
 }
 if (time_after_eq(jiffies,next_sync)){
  hw_timesync();
  next_sync=jiffies+60*HZ;
 }
 schedule_delayed_work(&health,msecs_to_jiffies(200));
out:
 mutex_unlock(&dvfs_lock);
 if (update) cpufreq_update_policy(0);
}
/* Once the platform accepts DVFS, a reboot resets the firmware state.
 * Stop policy requests on the reboot path. Never reset the PMIC. */
static int on_reboot(struct notifier_block *nb,unsigned long reason,void *arg)
{
 mutex_lock(&dvfs_lock);
 exiting=true;
 ready=false;
 mutex_unlock(&dvfs_lock);
 cancel_delayed_work_sync(&health);
 return NOTIFY_DONE;
}
static struct notifier_block rb={.notifier_call=on_reboot};

static int __init start(void)
{
 struct cpufreq_policy *policy;
 unsigned int i;
 int ret;
 if (ceiling<CHECK_IDX || ceiling>=N_OPPS) return -EINVAL;
 policy=cpufreq_cpu_get(0);
 if (policy){cpufreq_cpu_put(policy);return -EBUSY;}
 ret=hw_open();
 if(ret)goto fail;
 ret=boot_check();
 if(ret)goto fail;
#ifdef Q10_VALIDATE
 ret=walk_table();
 if(ret){latch(ret);goto fail;}
#endif
 boot_max=allowed=ceiling;
 for(i=0;i<=boot_max;i++){
  qtable[i].frequency=rates[i];
  qtable[i].driver_data=i;
 }
 qtable[i].frequency=CPUFREQ_TABLE_END;
 ret=register_reboot_notifier(&rb);
 if(ret)goto fail;
 ret=cpufreq_register_driver(&qdriver);
 if(ret){unregister_reboot_notifier(&rb);goto fail;}
 next_sync=jiffies+60*HZ;
 ready=!error;
 schedule_delayed_work(&health,msecs_to_jiffies(200));
 pr_info("q10-dvfs: CPUFreq registered, %u..%u kHz, confirmed=%u\n",rates[0],rates[boot_max],good);
 return 0;
fail:
 pr_err("q10-dvfs: setup failed rc=%d confirmed=%u\n",ret,good);
 hw_close();
 return ret;
}
module_init(start);
/* No module_exit: MCU remains active until reboot. */
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 MCUPM CPUFreq with active clock verification");
