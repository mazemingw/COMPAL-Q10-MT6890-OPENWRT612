// SPDX-License-Identifier: GPL-2.0-only
/* RT9467 telemetry and guarded DCP negotiation. */
#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/mutex.h>
#include <linux/delay.h>
#include <linux/power_supply.h>
#include <linux/jiffies.h>
#include "batadc.h"
struct q10_power {int verify,rest_uv,wait_ticks,source,limited,batadc,estimate;unsigned long estimate_at;struct delayed_work policy;struct i2c_client *gauge;int low,high,above,below;bool held,direct,prefer,adc_error;bool detecting,requested;u8 saved;struct i2c_client *client;struct mutex lock;unsigned long sampled;int vbat,vbus,ibus,ibat,junction,status,ts_raw,ntc_mc,error;};
static void gauge_sample(struct q10_power *,char *,int *);
static int rd(struct q10_power *q,u8 reg){return i2c_smbus_read_byte_data(q->client,reg);}
static int adc(struct q10_power *q,int channel)
{
 int ret,i,high,low;
 ret=i2c_smbus_write_byte_data(q->client,0x11,0);if(ret<0)return ret;
 ret=i2c_smbus_write_byte_data(q->client,0x11,(channel<<4)|1);if(ret<0)return ret;
 for(i=0;i<6;i++){msleep(35);ret=rd(q,0x11);if(ret<0)return ret;if(!(ret&1))break;}
 if(i==6)return -ETIMEDOUT;
 high=rd(q,0x44);if(high<0)return high;low=rd(q,0x45);if(low<0)return low;
 return high*256+low;
}
/* GLO_023.040 return_adc_to_temp_value, Image 0x82d3c4.
 * Table at 0xe879c8, -25 ... +65 C, TS_BAT ADC scaled by 25.
 * Reject open/short and out-of-table values instead of extrapolating.
 */
static const u16 ts_table[] = {
 6274, 6260, 6245, 6230, 6214, 6198, 6180, 6163, 6144, 6125,
 6105, 6084, 6063, 6041, 6018, 5995, 5970, 5945, 5919, 5893,
 5865, 5837, 5808, 5778, 5747, 5715, 5683, 5649, 5615, 5580,
 5544, 5507, 5470, 5431, 5392, 5351, 5311, 5269, 5226, 5183,
 5139, 5094, 5049, 5002, 4956, 4908, 4860, 4811, 4762, 4711,
 4661, 4610, 4559, 4507, 4455, 4402, 4349, 4296, 4242, 4188,
 4135, 4080, 4026, 3971, 3917, 3862, 3807, 3752, 3698, 3643,
 3589, 3534, 3480, 3425, 3372, 3318, 3264, 3211, 3158, 3105,
 3053, 3001, 2950, 2899, 2848, 2798, 2748, 2699, 2651, 2603,
 2555,
};
static int ntc_mc(int raw)
{
 int i, x=raw*25;
 if(raw<0 || x>ts_table[0] || x<ts_table[ARRAY_SIZE(ts_table)-1])
  return -999999;
 for(i=1;i<ARRAY_SIZE(ts_table);i++)
  if(x>=ts_table[i])
   return (i-25)*1000-(x-ts_table[i])*1000/(ts_table[i-1]-ts_table[i]);
 return -999999;
}
static int refresh(struct q10_power *q)
{
 int raw,aicr,ichg,stat,power,src;
 if(q->sampled && time_before(jiffies,q->sampled+5*HZ))return q->error;
 q->sampled=jiffies;q->error=-EIO;
 stat=rd(q,0x42);power=rd(q,0x50);if(stat<0||power<0)return q->error;
 q->status=(power&0x80)?(((stat>>6)&3)==1?POWER_SUPPLY_STATUS_CHARGING:((stat>>6)&3)==2?POWER_SUPPLY_STATUS_FULL:POWER_SUPPLY_STATUS_NOT_CHARGING):POWER_SUPPLY_STATUS_DISCHARGING;
 raw=adc(q,4);if(raw<0)return q->error=raw;q->vbat=raw*5000;
 q->vbus=q->ibus=q->ibat=0;q->adc_error=false;
 if(power&0x80){
  raw=adc(q,1);if(raw<0)return q->error=raw;q->vbus=raw*25000;
  aicr=rd(q,3);ichg=rd(q,7);if(aicr<0||ichg<0)return q->error;
  aicr=100000+((aicr>>2)&63)*50000;ichg=100000+((ichg>>2)&63)*100000;
  raw=adc(q,8);if(raw<0)return q->error=raw;q->ibus=raw*50000;if(aicr<400000)q->ibus=q->ibus*67/100;
  raw=adc(q,9);if(raw<0)q->adc_error=true;else q->ibat=raw*50000;
  if(ichg<=450000)q->ibat=q->ibat*57/100;else if(ichg<=850000)q->ibat=q->ibat*63/100;
 }
 src=rd(q,0x13);q->source=src<0?-1:(power&0x80)?(src&7):0;
 q->limited=!!(power&0x20);
 q->batadc=batadc_sample();
 /* Separate unfiltered terminal voltage from the display estimate.
  * Never use a filtered value for any HW protection. */
 if(!q->estimate)q->estimate=q->vbat;
 if(!q->estimate_at||time_after_eq(jiffies,q->estimate_at+5*HZ)){
  int delta=q->vbat-q->estimate;
  q->estimate+=clamp(delta,-1200,1200);
  q->estimate_at=jiffies;
 }
 q->ts_raw=adc(q,11);
 if(q->ts_raw>=0){msleep(35);q->ts_raw=adc(q,6);}
 q->ntc_mc=ntc_mc(q->ts_raw);
 raw=adc(q,12);q->junction=raw<0?-10000:(raw*2-40)*10;
 q->error=0;return 0;
}
static enum power_supply_property props[]={POWER_SUPPLY_PROP_STATUS,POWER_SUPPLY_PROP_VOLTAGE_NOW,POWER_SUPPLY_PROP_CURRENT_NOW,POWER_SUPPLY_PROP_POWER_NOW};
static int get(struct power_supply *psy,enum power_supply_property p,union power_supply_propval *v)
{
 struct q10_power *q=power_supply_get_drvdata(psy);int ret;
 mutex_lock(&q->lock);ret=refresh(q);if(ret)goto out;
 switch(p){case POWER_SUPPLY_PROP_STATUS:v->intval=q->status;break;
 case POWER_SUPPLY_PROP_VOLTAGE_NOW:v->intval=q->vbat;break;
 case POWER_SUPPLY_PROP_CURRENT_NOW:if(q->adc_error||q->status==POWER_SUPPLY_STATUS_DISCHARGING){ret=-ENODATA;break;}v->intval=q->ibat;break;
 case POWER_SUPPLY_PROP_POWER_NOW:if(q->adc_error||q->status==POWER_SUPPLY_STATUS_DISCHARGING){ret=-ENODATA;break;}v->intval=div_s64((s64)q->vbat*q->ibat,1000000);break;
 default:ret=-EINVAL;}
out:mutex_unlock(&q->lock);return ret;
}
static const struct power_supply_desc desc={.name="q10-rt9467",.type=POWER_SUPPLY_TYPE_BATTERY,.properties=props,.num_properties=ARRAY_SIZE(props),.get_property=get};
static ssize_t telemetry_show(struct device *dev,struct device_attribute *attr,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);int ret;
 mutex_lock(&q->lock);ret=refresh(q);
 if(!ret)ret=sysfs_emit(buf,"vbat_uv=%d\nvbus_uv=%d\nibus_ua=%d\nibat_ua=%d\ncharger_junction_decic=%d\nstatus=%d\n",q->vbat,q->vbus,q->ibus,q->ibat,q->junction,q->status);
 if(ret>0){
  ret+=sysfs_emit_at(buf,ret,"bypass=%d\npolicy_low_uv=%d\npolicy_high_uv=%d\n",q->held,q->low,q->high);
  ret+=sysfs_emit_at(buf,ret,"adc_error=%d\n",q->adc_error);
  ret+=sysfs_emit_at(buf,ret,"source_type=%d\ninput_limited=%d\npolicy_direct=%d\nverifying=%d\nrest_uv=%d\nestimated_uv=%d\n",q->source,q->limited,q->prefer,!!q->verify,q->rest_uv,q->estimate);
  if(q->batadc>0)ret+=sysfs_emit_at(buf,ret,"batadc_raw=%d\n",q->batadc);
  gauge_sample(q,buf,&ret);
  ret+=sysfs_emit_at(buf,ret,"ts_bat_raw=%d\n",q->ts_raw);
  if(q->ntc_mc>=-25000)ret+=sysfs_emit_at(buf,ret,"ntc_mc=%d\n",q->ntc_mc);
 }
 mutex_unlock(&q->lock);return ret;
}
static DEVICE_ATTR_RO(telemetry);

#include "charge.c"
#include "policy.c"
static struct attribute *attrs[]={&dev_attr_window.attr,&dev_attr_negotiate.attr,&dev_attr_source.attr,&dev_attr_telemetry.attr,NULL};
static const struct attribute_group group={.name="q10_power",.attrs=attrs};
static int probe(struct i2c_client *c)
{
 struct q10_power *q;struct power_supply_config cfg={};int id,ret;
 id=i2c_smbus_read_byte_data(c,0x40);if(id<0)return id;if((id>>4)!=9)return -ENODEV;
 q=devm_kzalloc(&c->dev,sizeof(*q),GFP_KERNEL);if(!q)return -ENOMEM;q->client=c;mutex_init(&q->lock);cfg.drv_data=q;cfg.of_node=c->dev.of_node;
 i2c_set_clientdata(c,q);
 INIT_DELAYED_WORK(&q->policy,policy_work);
 find_gauge(q);
 ret=devm_add_action_or_reset(&c->dev,exit_policy,q);if(ret)return ret;
 ret=devm_device_add_group(&c->dev,&group);if(ret)return ret;
 dev_info(&c->dev,"Q10 RT9467 ADC telemetry, DCP detection available, revision %x\n",id);
 return PTR_ERR_OR_ZERO(devm_power_supply_register(&c->dev,&desc,&cfg));
}
static const struct of_device_id match[]={{.compatible="compal,q10-rt9467-telemetry"},{}};
MODULE_DEVICE_TABLE(of,match);
static void power_shutdown(struct i2c_client *c)
{
 struct q10_power *q=i2c_get_clientdata(c);
 cancel_delayed_work_sync(&q->policy);
 mutex_lock(&q->lock);
 release_dpdm(q);
 set_hold(q,false);
 mutex_unlock(&q->lock);
}
static struct i2c_driver q10_power_driver={.shutdown=power_shutdown,.driver={.name="q10-power",.of_match_table=match},.probe=probe};
module_i2c_driver(q10_power_driver);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 RT9467 ADC telemetry; DCP negotiation");
