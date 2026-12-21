#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab14
k=$(cat "$out/tree")
cmp "$k/.config" out/lab11/config
t=$(mktemp -d "$out/power.XXXXXX")
cp port/product20/{q10_power.c,charge.c,policy.c,batadc.h} "$t"
cp port/lab14/otg.c "$t"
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
 struct delayed_work otg;
 unsigned long until,recheck;
 bool armed,owned,latched,stopping;
 const char *reason;
 struct gpio_desc *drvbus;
 int fault_pin,early,old_mask;
 char trip[540];unsigned int trip_count;
 int fault_adc,fault_ctl,fault_stat,fault_reg,fault_irq;
 int out_uv;
 u8 old_cv,old_limit;
 ''')
main('static int adc(', 'static int cc_source(struct q10_power *q);\nstatic void stop_otg(struct q10_power *q,const char *reason);\nstatic int adc(')
main('msleep(35);ret=rd(q,0x11);',"""msleep(35);
  if(q->owned && cc_source(q)!=1){
   q->latched=true;
   stop_otg(q,"role-changed");
   return -ENODEV;
  }
  ret=rd(q,0x11);""")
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
edit('charge.c','ret=refresh(q);','if(q->owned){ret=-EBUSY;goto out;}\n ret=refresh(q);')
PY
echo 'obj-m := q10_power.o' > Makefile
make -s -C "$k" M="$t" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
cp q10_power.ko "$out/"
modinfo q10_power.ko|grep -E 'depends|vermagic'
test -z "$(modinfo -F depends q10_power.ko)"
echo "$t" > "$out/power"
mkdir host
cp /home/ma/q10-kernel612/out/p20r5/compile.*/mtu3/{*.h,mtu3_*.c,Makefile} host/
sed -i 's/Q10 R5: USB host data role, external VBUS required/Q10 Lab14: USB host, VBUS managed by q10_power/' host/mtu3_plat.c
make -s -C "$k" M="$t/host" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- modules
aarch64-linux-gnu-strip --strip-debug -o "$out/mtu3-host.ko" host/mtu3.ko
strings "$out/mtu3-host.ko"|grep 'Q10 Lab14: USB host'
test -z "$(modinfo -F depends host/mtu3.ko)"
