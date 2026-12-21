#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
out=$PWD/out/lab14-adc
k=$(cat out/lab14/tree)
cmp "$k/.config" out/lab11/config
t=$(mktemp -d "$out/power.XXXXXX")
cp port/product20/{q10_power.c,charge.c,policy.c,batadc.h} "$t"
cp port/lab14-adc/otg.c "$t"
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
main(' i2c_set_clientdata(c,q);',r""" i2c_set_clientdata(c,q);
 dev_info(&c->dev,"Lab14D probe ADC ctrl=%02x stat=%02x mode=%02x gate=%02x src=%02x\\n",rd(q,0x11),rd(q,0x42),rd(q,1),rd(q,13),rd(q,0x50));""")
main(' ret=i2c_smbus_write_byte_data(q->client,0x11,(channel<<4)|1);',r""" usleep_range(2000,3000);
 ret=rd(q,0x11);
 if (ret<0) return ret;
 if (ret&1) {
  dev_warn_ratelimited(&q->client->dev,"Lab14D ADC busy after clear ch=%d ctrl=%02x stat=%02x\\n",channel,ret,rd(q,0x42));
  return -EBUSY;
 }
 ret=i2c_smbus_write_byte_data(q->client,0x11,channel<<4);if(ret<0)return ret;
 ret=rd(q,0x11);if(ret<0)return ret;
 if (ret!=(channel<<4)) return -EIO;
 ret=i2c_smbus_write_byte_data(q->client,0x11,(channel<<4)|1);""")
main(' if(i==6)return -ETIMEDOUT;',r""" if(i==6){
  dev_warn_ratelimited(&q->client->dev,"Lab14D ADC timeout ch=%d ctrl=%02x stat=%02x mode=%02x\\n",channel,ret,rd(q,0x42),rd(q,1));
  return -ETIMEDOUT;
 }
 if ((ret>>4)!=channel) return -EIO;
 usleep_range(1000,1500);""")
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
