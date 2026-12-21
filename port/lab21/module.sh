#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab21
k=$(cat "$out/tree")
cmp "$k/.config" "$out/config"
t=$(mktemp -d "$out/power.XXXXXX")
cp port/product20/{q10_power.c,charge.c,policy.c,batadc.h} "$t"
cp port/lab21/{otg.c,adc.c,reference.c,fast.c,limits.c} "$t"
cd "$t"
echo '6ef69e9533cdf80cc6cef3c83aba5abadc05676e0b84a87ae9f4597a65e2e8c0  q10_power.c'|sha256sum -c -
python3 - <<'PY'
from pathlib import Path
def edit(f,a,b):
 p=Path(f);s=p.read_text();assert s.count(a)==1,a;p.write_text(s.replace(a,b))
def main(a,b):edit('q10_power.c',a,b)
main('struct q10_power {','''struct q10_power {
 struct delayed_work otg,supply;
 bool ref_active,ref_fault;
 int ref_te,ref_seen;
 unsigned long ref_next,fast_earliest,fast_until,fast_ramp,fast_check;
 bool fast_verified,board,board_en,legacy_dp;
 bool limits;
 u8 saved_i[3];
 int target_in,target_bat,now_in,now_bat;
 unsigned long trial_end;
 u8 ref_old[5];
 bool armed,owned,source_seen,disabling,stopping;
 const char *reason;
 int adc_channel,adc_ctrl,adc_errno;
 u8 old_cv,old_limit;
 ''')
src=Path('q10_power.c').read_text()
main(src[src.index("static int adc("):src.index("/* GLO_")],"""static int ref_restore(struct q10_power *q);
static int cc_source(struct q10_power *q);
#include "adc.c"
""")
main('q->ts_raw=adc(q,11);','q->ts_raw=adc(q,11);if(q->ts_raw<0)return q->error=q->ts_raw;')
main('raw=adc(q,12);','if(q->ts_raw<0)return q->error=q->ts_raw;\n raw=adc(q,12);if(raw<0)return q->error=raw;')
main('q->status=(power&0x80)?','q->status=(!q->owned && (power&0x80))?')
main('if(power&0x80){','if(!q->owned && (power&0x80)){')
main('src<0?-1:(power&0x80)?','src<0?-1:(!q->owned && (power&0x80))?')
main('#include "policy.c"', '#include "otg.c"\n#include "policy.c"')
main('&dev_attr_window.attr,','&dev_attr_otg.attr,&dev_attr_window.attr,')
main('INIT_DELAYED_WORK(&q->policy,policy_work);','INIT_DELAYED_WORK(&q->otg,otg_work);\n INIT_DELAYED_WORK(&q->policy,policy_work);')
main('cancel_delayed_work_sync(&q->policy);','end_otg(q);\n cancel_delayed_work_sync(&q->policy);')
main('static struct i2c_driver q10_power_driver=', '''static int q10_suspend(struct device *dev)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int ret;
 mutex_lock(&q->lock);q->armed=false;stop_otg(q,"disabled");ret=q->owned?-EBUSY:0;mutex_unlock(&q->lock);
 return ret;
}
static DEFINE_SIMPLE_DEV_PM_OPS(power_pm,q10_suspend,NULL);
static struct i2c_driver q10_power_driver=''')
main('.driver={.name="q10-power",','.driver={.pm=pm_sleep_ptr(&power_pm),.name="q10-power",')
edit('policy.c','cancel_delayed_work_sync(&q->policy);\n set_hold','end_otg(q);\n cancel_delayed_work_sync(&q->policy);\n set_hold')
# No parallel PE/QC sessions in the reference image.
c=Path('charge.c')
s=c.read_text()
c.write_text(s[s.index('static int update('):s.index('static int release_dpdm(')]+s[s.index('static ssize_t source_show'):])
main('&dev_attr_negotiate.attr,','&dev_attr_trial.attr,&dev_attr_recheck.attr,&dev_attr_negotiate.attr,')
main(' release_dpdm(q);','')
main('#include "policy.c"','#include "reference.c"\n#include "policy.c"')
main(' find_gauge(q);', ''' /* Recover experimental setpoints left by an interrupted boot. */
 ret=rd(q,7);
 if(ret<0)return ret;
 if((ret>>2)>19 && checked(q,7,0xfc,0x4c))return -EIO;
 ret=rd(q,2);
 if(ret<0)return ret;
 if((ret&0x0c)==8 && (checked(q,3,0xfe,0x22) || checked(q,2,0x0c,4)))return -EIO;
 find_gauge(q);''')
main(' find_gauge(q);',' INIT_DELAYED_WORK(&q->supply,ref_work);\n q->ref_te=-1;\n find_gauge(q);')
main(' return PTR_ERR_OR_ZERO(devm_power_supply_register(&c->dev,&desc,&cfg));',""" ret=PTR_ERR_OR_ZERO(devm_power_supply_register(&c->dev,&desc,&cfg));
 if(!ret)schedule_delayed_work(&q->supply,0);
 return ret;""")
main('end_otg(q);','end_otg(q);ref_exit(q);')
edit('policy.c','end_otg(q);','end_otg(q);ref_exit(q);')
main('ret=q->owned?-EBUSY:0;', 'ret=q->owned?-EBUSY:(release_dpdm(q) || ref_restore(q) ? -EIO : 0);')
main('  gauge_sample(q,buf,&ret);',r"""  {
   int c2=rd(q,2),c3=rd(q,3),c12=rd(q,12),c13=rd(q,13),c18=rd(q,18),pg=rd(q,0x50),f=rd(q,0x51);
   ret+=sysfs_emit_at(buf,ret,"ref_active=%d\nref_fault=%d\nref_te=%d\n",q->ref_active,q->ref_fault,q->ref_te);
   if(c2>=0 && c3>=0 && c12>=0 && c13>=0 && c18>=0 && pg>=0 && f>=0)
    ret+=sysfs_emit_at(buf,ret,"iin_sel=%d\nilim_en=%d\nocp_high=%d\nte_en=%d\nwt_fc=%d\nbc12_en=%d\nmivr_active=%d\nsys_uv=%d\n",
     (c2>>2)&3,c3&1,(c13>>2)&1,(c2>>4)&1,c12>>5,c18>>7,(pg>>6)&1,(f>>4)&1);
  }
  ret+=sysfs_emit_at(buf,ret,"fast_verified=%d\nfast_pending=%d\nbattery_charging_confirmed=%d\n",q->fast_verified && q->requested && q->vbus>=8100000 && q->vbus<=9900000 && !q->held && !q->adc_error && q->status==POWER_SUPPLY_STATUS_CHARGING && q->ibat>10000,q->requested || q->detecting,!q->adc_error && q->status==POWER_SUPPLY_STATUS_CHARGING && !q->held && q->ibat>10000);
  ret+=sysfs_emit_at(buf,ret,"board_mode=%d\nboard_verified=%d\n",q->board,q->board && q->requested && q->fast_verified && !q->adc_error && q->vbus>=8100000 && q->vbus<=9900000);
  {
   int aicr=rd(q,3),ichg=rd(q,7);
   unsigned long remaining=q->trial_end && time_before(jiffies,q->trial_end)?(q->trial_end-jiffies+HZ-1)/HZ:0;
   if(aicr>=0 && ichg>=0)
    ret+=sysfs_emit_at(buf,ret,"iaicr_ma=%d\nichg_ma=%d\naicr_en=%d\n",(aicr>>2)*50+100,(ichg>>2)>=49?5000:((ichg>>2)+1)*100,!!(aicr&2));
   ret+=sysfs_emit_at(buf,ret,"limits_active=%d\ntarget_in_ma=%d\ntarget_bat_ma=%d\ntrial_s=%lu\n",q->limits,q->limits?q->target_in:0,q->limits?q->target_bat:0,remaining);
  }
  gauge_sample(q,buf,&ret);""")

PY
echo 'obj-m := q10_power.o' > Makefile
make -s -C "$k" M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp q10_power.ko "$out/"
modinfo q10_power.ko|grep -E 'depends|vermagic'
test -z "$(modinfo -F depends q10_power.ko)"
echo "$t" > "$out/power"
