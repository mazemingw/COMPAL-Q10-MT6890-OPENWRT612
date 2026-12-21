#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab16
k=$(cat "$out/tree")
cmp "$k/.config" out/lab11/config
t=$(mktemp -d "$out/power.XXXXXX")
cp port/product20/{q10_power.c,charge.c,policy.c,batadc.h} "$t"
cp port/lab16/{otg.c,adc.c,reference.c,fast.c} "$t"
cd "$t"
echo '6ef69e9533cdf80cc6cef3c83aba5abadc05676e0b84a87ae9f4597a65e2e8c0  q10_power.c'|sha256sum -c -
python3 - <<'PY'
from pathlib import Path
def edit(f,a,b):
 p=Path(f);s=p.read_text();assert s.count(a)==1,a;p.write_text(s.replace(a,b))
def main(a,b):edit('q10_power.c',a,b)
main('#include <linux/i2c.h>', '#include <linux/i2c.h>\n#include <linux/gpio/consumer.h>')
main(' i2c_set_clientdata(c,q);', """ i2c_set_clientdata(c,q);
 q->drvbus=devm_gpiod_get_optional(&c->dev,"usb-drvbus",GPIOD_OUT_LOW);
 if (IS_ERR(q->drvbus)) {
  ret=PTR_ERR(q->drvbus);
  if (ret==-EPROBE_DEFER) return ret;
  dev_warn(&c->dev,"USB host power unavailable (%d)\\n",ret);
  q->drvbus=NULL;
 }""")
main('struct q10_power {','''struct q10_power {
 struct delayed_work otg,supply;
 bool ref_active,ref_fault;
 int ref_te,ref_seen;
 unsigned long ref_next,fast_earliest,fast_until,fast_ramp,fast_check;
 bool fast_verified;
 u8 ref_old[5];
 unsigned long until,recheck;
 bool armed,owned,latched,stopping;
 const char *reason;
 struct gpio_desc *drvbus;
 int fault_pin,early,old_mask;
 char trip[820];unsigned int trip_count;
 int fault_adc,fault_ctl,fault_stat,fault_reg,fault_irq;
 int out_uv,adc_channel,adc_ctrl,adc_errno,last_ch,last_raw,prior_ch,prior_raw,vbus_polls,lbp_mv;
 u8 old_cv,old_limit;
 ''')
src=Path('q10_power.c').read_text()
main(src[src.index("static int adc("):src.index("/* GLO_")],"""static int ref_restore(struct q10_power *q);
static int cc_source(struct q10_power *q);
static void stop_otg(struct q10_power *q,const char *reason);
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
main('&dev_attr_negotiate.attr,','&dev_attr_recheck.attr,&dev_attr_negotiate.attr,')
main(' release_dpdm(q);','')
main('#include "policy.c"','#include "reference.c"\n#include "policy.c"')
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
  gauge_sample(q,buf,&ret);""")

PY
echo 'obj-m := q10_power.o' > Makefile
make -s -C "$k" M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp q10_power.ko "$out/"
modinfo q10_power.ko|grep -E 'depends|vermagic'
test -z "$(modinfo -F depends q10_power.ko)"
echo "$t" > "$out/power"
mkdir host
cp /home/ma/q10-kernel612/out/p20r5/compile.*/mtu3/{*.h,mtu3_*.c,Makefile} host/
sed -i 's/Q10 R5: USB host data role, external VBUS required/Q10 Lab16: USB host, VBUS managed by q10_power/' host/mtu3_plat.c
make -s -C "$k" M="$t/host" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
aarch64-linux-gnu-strip --strip-debug -o "$out/mtu3-host.ko" host/mtu3.ko
strings "$out/mtu3-host.ko"|grep 'Q10 Lab16: USB host'
test -z "$(modinfo -F depends host/mtu3.ko)"
