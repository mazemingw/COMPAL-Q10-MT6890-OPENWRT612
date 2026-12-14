// SPDX-License-Identifier: GPL-2.0-only
/* RT9467 telemetry. Only ADC conversion requests are written; charging policy,
 * voltage/current limits, protection, NTC and watchdog settings are preserved.
 * Register scale follows the stock MediaTek RT9467 source and Linux 6.12 driver.
 */
#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/mutex.h>
#include <linux/delay.h>
#include <linux/power_supply.h>
#include <linux/jiffies.h>
struct q10_power {struct i2c_client *client;struct mutex lock;unsigned long sampled;int vbat,vbus,ibus,ibat,junction,status,error;};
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
static int refresh(struct q10_power *q)
{
 int raw,aicr,ichg,stat,power;
 if(q->sampled && time_before(jiffies,q->sampled+5*HZ))return q->error;
 q->sampled=jiffies;q->error=-EIO;
 stat=rd(q,0x42);power=rd(q,0x50);if(stat<0||power<0)return q->error;
 q->status=(power&0x80)?(((stat>>6)&3)==1?POWER_SUPPLY_STATUS_CHARGING:((stat>>6)&3)==2?POWER_SUPPLY_STATUS_FULL:POWER_SUPPLY_STATUS_NOT_CHARGING):POWER_SUPPLY_STATUS_DISCHARGING;
 raw=adc(q,4);if(raw<0)return q->error=raw;q->vbat=raw*5000;
 q->vbus=q->ibus=q->ibat=0;
 if(power&0x80){
  raw=adc(q,1);if(raw>=0)q->vbus=raw*25000;
  aicr=rd(q,3);ichg=rd(q,7);if(aicr<0||ichg<0)return q->error;
  aicr=100000+((aicr>>2)&63)*50000;ichg=100000+((ichg>>2)&63)*100000;
  raw=adc(q,8);if(raw<0)return q->error=raw;q->ibus=raw*50000;if(aicr<400000)q->ibus=q->ibus*67/100;
  raw=adc(q,9);if(raw<0)return q->error=raw;q->ibat=raw*50000;
  if(ichg<=450000)q->ibat=q->ibat*57/100;else if(ichg<=850000)q->ibat=q->ibat*63/100;
 }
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
 case POWER_SUPPLY_PROP_CURRENT_NOW:if(q->status==POWER_SUPPLY_STATUS_DISCHARGING){ret=-ENODATA;break;}v->intval=q->ibat;break;
 case POWER_SUPPLY_PROP_POWER_NOW:if(q->status==POWER_SUPPLY_STATUS_DISCHARGING){ret=-ENODATA;break;}v->intval=div_s64((s64)q->vbat*q->ibat,1000000);break;
 default:ret=-EINVAL;}
out:mutex_unlock(&q->lock);return ret;
}
static const struct power_supply_desc desc={.name="q10-rt9467",.type=POWER_SUPPLY_TYPE_BATTERY,.properties=props,.num_properties=ARRAY_SIZE(props),.get_property=get};
static ssize_t telemetry_show(struct device *dev,struct device_attribute *attr,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);int ret;
 mutex_lock(&q->lock);ret=refresh(q);
 if(!ret)ret=sysfs_emit(buf,"vbat_uv=%d\nvbus_uv=%d\nibus_ua=%d\nibat_ua=%d\ncharger_junction_decic=%d\nstatus=%d\n",q->vbat,q->vbus,q->ibus,q->ibat,q->junction,q->status);
 mutex_unlock(&q->lock);return ret;
}
static DEVICE_ATTR_RO(telemetry);
static struct attribute *attrs[]={&dev_attr_telemetry.attr,NULL};
static const struct attribute_group group={.name="q10_power",.attrs=attrs};
static int probe(struct i2c_client *c)
{
 struct q10_power *q;struct power_supply_config cfg={};int id,ret;
 id=i2c_smbus_read_byte_data(c,0x40);if(id<0)return id;if((id>>4)!=9)return -ENODEV;
 q=devm_kzalloc(&c->dev,sizeof(*q),GFP_KERNEL);if(!q)return -ENOMEM;q->client=c;mutex_init(&q->lock);cfg.drv_data=q;cfg.of_node=c->dev.of_node;
 i2c_set_clientdata(c,q);ret=devm_device_add_group(&c->dev,&group);if(ret)return ret;
 dev_info(&c->dev,"Q10 RT9467 ADC telemetry, charging policy preserved, revision %x\n",id);
 return PTR_ERR_OR_ZERO(devm_power_supply_register(&c->dev,&desc,&cfg));
}
static const struct of_device_id match[]={{.compatible="compal,q10-rt9467-telemetry"},{}};
MODULE_DEVICE_TABLE(of,match);
static struct i2c_driver q10_power_driver={.driver={.name="q10-power",.of_match_table=match},.probe=probe};
module_i2c_driver(q10_power_driver);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 RT9467 ADC telemetry; no charging policy changes");
