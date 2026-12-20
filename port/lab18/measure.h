// SPDX-License-Identifier: GPL-2.0-only
/* Measure active cycles on the calling CPU over a short, timed interval.
 * No change to the PLL, divider, voltages or the EL0 access policy.
 * Q10-only build, no perf driver. Leave an in-use PMU alone.
 */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/math64.h>
#include <linux/preempt.h>
#include <asm/sysreg.h>
#include <asm/barrier.h>
#include <asm/cputype.h>

#ifdef CONFIG_PERF_EVENTS
#error Use perf with PERF_EVENTS enabled
#endif
#define CYCLE BIT(31)
static int active_khz(u32 *khz)
{
 unsigned long flags;
 u64 dfr,pmcr,filter,ts,te,clock,n,old,cycles;
 u32 midr,first;
 int rc=-ENODEV;
 preempt_disable();
 midr=read_sysreg(midr_el1);
 dfr=(read_sysreg(id_aa64dfr0_el1)>>8)&15;
 if ((midr&0xff00fff0)!=0x4100d050 || !dfr || dfr==15) goto out;
 local_irq_save(flags);
 rc=-EBUSY;
 pmcr=read_sysreg(pmcr_el0);
 if ((pmcr&1) || read_sysreg(pmcntenset_el0) ||
     (read_sysreg(pmintenset_el1)&CYCLE) || (read_sysreg(pmovsclr_el0)&CYCLE))
  goto restore;
 filter=read_sysreg(pmccfiltr_el0);
 clock=read_sysreg(cntfrq_el0);
 if (clock<1000000 || clock>200000000) goto restore;
 old=read_sysreg(pmccntr_el0);
 write_sysreg(BIT(27),pmccfiltr_el0); /* count VHE kernels too */
 write_sysreg(0,pmccntr_el0);
 write_sysreg(CYCLE,pmcntenset_el0);
 write_sysreg((pmcr&~0xeUL)|1UL,pmcr_el0);
 isb();
 /* At most about 65 us on Q10. Compare against the architectural
  * timer, not jiffies, BogoMIPS, or a requested OPP. */
 n=clock/16000;
 ts=read_sysreg(cntvct_el0);
 isb();
 first=(u32)read_sysreg(pmccntr_el0);
 do { isb(); te=read_sysreg(cntvct_el0); } while (te-ts<n);
 isb();
 cycles=(u32)(read_sysreg(pmccntr_el0)-first);
 write_sysreg(pmcr&~6UL,pmcr_el0);
 isb();
 write_sysreg(CYCLE,pmcntenclr_el0);
 write_sysreg(old,pmccntr_el0);
 write_sysreg(filter,pmccfiltr_el0);
 isb();
 
 rc=-EAGAIN;
 if (te-ts<=2*n && cycles>0 && cycles<500000) {
  u64 rate=div64_u64(cycles*clock,(te-ts)*1000);
  if (rate>100000 && rate<3000000) { *khz=rate; rc=0; }
 }
restore:
 local_irq_restore(flags);
out:
 preempt_enable();
 return rc;
}
static void measure_other(void *data)
{
 active_khz(data);
}
