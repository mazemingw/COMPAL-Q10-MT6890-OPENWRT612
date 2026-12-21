// SPDX-License-Identifier: GPL-2.0-only
/* Lab17 temporary validation build only. No cpufreq registration, no
 * persistent state. A power cycle/reboot is required after this test. */
#include <linux/module.h>
#include "hw.h"
#include "steps.h"
static bool confirm_trial;
module_param(confirm_trial,bool,0400);
static int __init probe_start(void)
{
 int rc=hw_open();
 if(!rc && confirm_trial) rc=boot_check();
 pr_info("q10-dvfs: trial=%d result=%d confirmed=%u last_ok=%d\n",
         confirm_trial,rc,good,last_ok);
 hw_close();
 return rc;
}
static void __exit probe_exit(void) {}
module_init(probe_start);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
