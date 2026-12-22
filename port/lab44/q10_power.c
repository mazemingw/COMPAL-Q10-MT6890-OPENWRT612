// SPDX-License-Identifier: GPL-2.0-only
/* RT9467 telemetry and guarded DCP negotiation. */
#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/mutex.h>
#include <linux/delay.h>
#include <linux/power_supply.h>
#include <linux/jiffies.h>
#include <linux/extcon.h>
#include <linux/of.h>
#include <linux/usb/role.h>
#include "batadc.h"
#include "usb-board.h"
static int mode;  /* 0=auto 1=device 2=host */
module_param(mode,int,0444);
static bool fast=true;
module_param(fast,bool,0444);
struct q10_power {
 int cv_mv;bool cv_fault;unsigned long cv_due;
 struct delayed_work supply;
 struct notifier_block cable_nb;
 struct extcon_dev *edev;
 struct usb_role_switch *sw;
 atomic_t edges;
 bool auto_limit,reset_pending,bare_init,bare_written,seen_battery,ready,suspended,booted,manual,paused,legacy_dp,ref_active,ref_fault;
 bool fast_verified,board,limits,armed,owned,source_seen,disabling,stopping;
 int ref_te,cc,id_host,observed,settle,presence,absent_count;
 int recover_detect,usb_role,phase,tries,retries,bc_wait,prep,good,raw,adc_retries;
 int adc_channel,adc_ctrl,adc_errno,adc_stage,adc_step,last_errno,regn;
 int target_in,target_bat,now_in,now_bat,limit_fault,trace_n;
 unsigned int generation,drop_count;
 bool early,role_changing;
 int probe_rc,probe_presence;
 unsigned long probe_done_ms,bare_ms,controller_ms,probe_ms,bc12_ms,request_ms,verified_ms;
 unsigned long trial_end,due,next_sample,stable_after;
 const char *reason,*phase_name,*drop;
 char trace[14][118];
 u8 saved_i[3],old_cv,old_limit;
 int mv1,mv2,soc,charge_mas,last_ma,full_n;
 int eta_min,eta_mode,eta_ma,eta_n,eta_limit,hist_head,hist_count;
 unsigned long eta_since,eta_last,hist_sec[360];
 u8 hist_pct[360],hist_mode[360];
 bool soc_valid;
 unsigned long soc_at;
 int verify,rest_uv,wait_ticks,source,limited,batadc,estimate;unsigned long estimate_at;struct delayed_work policy;struct i2c_client *gauge;int low,high,above,below;bool held,direct,prefer,adc_error;bool detecting,requested;u8 saved;struct i2c_client *client;struct mutex lock;unsigned long sampled;int vbat,vbus,ibus,ibat,junction,status,ts_raw,ntc_mc,error;};
static void gauge_sample(struct q10_power *,char *,int *);
static int rd(struct q10_power *q,u8 reg){return i2c_smbus_read_byte_data(q->client,reg);}
#include "cell50e.h"
static void port_event(struct power_supply *psy);
static int port_host(struct q10_power *q);
static void ref_exit(struct q10_power *q);
static int cc_source(struct q10_power *q);
#include "adc.c"
#include "soc50e.h"
#include "eta.h"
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
 q->status=(!q->owned && (power&0x80))?(((stat>>6)&3)==1?POWER_SUPPLY_STATUS_CHARGING:((stat>>6)&3)==2?POWER_SUPPLY_STATUS_FULL:POWER_SUPPLY_STATUS_NOT_CHARGING):POWER_SUPPLY_STATUS_DISCHARGING;
 raw=adc(q,4);if(raw<0)return q->error=raw;q->vbat=raw*5000;
 q->vbus=q->ibus=q->ibat=0;q->adc_error=false;
 if(!q->owned && (power&0x80)){
  raw=adc(q,1);if(raw<0)return q->error=raw;q->vbus=raw*25000;
  aicr=rd(q,3);ichg=rd(q,7);if(aicr<0||ichg<0)return q->error;
  aicr=100000+((aicr>>2)&63)*50000;ichg=100000+((ichg>>2)&63)*100000;
  raw=adc(q,8);if(raw<0)return q->error=raw;q->ibus=raw*50000;if(aicr<400000)q->ibus=q->ibus*67/100;
  raw=adc(q,9);if(raw<0)q->adc_error=true;else q->ibat=raw*50000;
  if(ichg<=450000)q->ibat=q->ibat*57/100;else if(ichg<=850000)q->ibat=q->ibat*63/100;
 }
 src=rd(q,0x13);q->source=src<0?-1:(!q->owned && (power&0x80))?(src&7):0;
 q->limited=!!(power&0x20);
 q->batadc=batadc_sample();
 q->regn=q->ts_raw=adc(q,11);if(q->ts_raw<0)return q->error=q->ts_raw;
 if(q->ts_raw>=0){msleep(35);q->ts_raw=adc(q,6);}
 q->ntc_mc=ntc_mc(q->ts_raw);
 if(q->ts_raw<0)return q->error=q->ts_raw;
 raw=adc(q,12);if(raw<0)return q->error=raw;q->junction=raw<0?-10000:(raw*2-40)*10;
 cell_sample(q,jiffies);
 cell_trend(q,ktime_get_boottime_seconds());
 q->error=0;return 0;
}
static enum power_supply_property props[]={POWER_SUPPLY_PROP_STATUS,POWER_SUPPLY_PROP_VOLTAGE_NOW,POWER_SUPPLY_PROP_CURRENT_NOW,POWER_SUPPLY_PROP_POWER_NOW};
static int get(struct power_supply *psy,enum power_supply_property p,union power_supply_propval *v)
{
 struct q10_power *q=power_supply_get_drvdata(psy);int ret;
 if(READ_ONCE(q->role_changing) || !mutex_trylock(&q->lock))return -EAGAIN;
 ret=refresh(q);if(ret)goto out;
 switch(p){case POWER_SUPPLY_PROP_STATUS:v->intval=q->status;break;
 case POWER_SUPPLY_PROP_VOLTAGE_NOW:v->intval=q->vbat;break;
 case POWER_SUPPLY_PROP_CURRENT_NOW:if(q->adc_error||q->status==POWER_SUPPLY_STATUS_DISCHARGING){ret=-ENODATA;break;}v->intval=q->ibat;break;
 case POWER_SUPPLY_PROP_POWER_NOW:if(q->adc_error||q->status==POWER_SUPPLY_STATUS_DISCHARGING){ret=-ENODATA;break;}v->intval=div_s64((s64)q->vbat*q->ibat,1000000);break;
 default:ret=-EINVAL;}
out:mutex_unlock(&q->lock);return ret;
}
static const struct power_supply_desc desc={.external_power_changed=port_event,.name="q10-rt9467",.type=POWER_SUPPLY_TYPE_BATTERY,.properties=props,.num_properties=ARRAY_SIZE(props),.get_property=get};
static ssize_t telemetry_show(struct device *dev,struct device_attribute *attr,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);int ret;
 if(READ_ONCE(q->role_changing) || !mutex_trylock(&q->lock))return -EAGAIN;
 ret=refresh(q);
 if(!ret)ret=sysfs_emit(buf,"vbat_uv=%d\nvbus_uv=%d\nibus_ua=%d\nibat_ua=%d\ncharger_junction_decic=%d\nstatus=%d\n",q->vbat,q->vbus,q->ibus,q->ibat,q->junction,q->status);
 if(ret>0){
  ret+=sysfs_emit_at(buf,ret,"bypass=%d\npolicy_low_uv=%d\npolicy_high_uv=%d\n",q->held,q->low,q->high);
  ret+=sysfs_emit_at(buf,ret,"adc_error=%d\n",q->adc_error);
  ret+=sysfs_emit_at(buf,ret,"source_type=%d\ninput_limited=%d\npolicy_direct=%d\nverifying=%d\nrest_uv=%d\nestimated_uv=%d\n",q->source,q->limited,q->prefer,!!q->verify,q->rest_uv,q->estimate);
  ret+=sysfs_emit_at(buf,ret,"cell_50e=1\ncv_mv=%d\ncv_fault=%d\n",q->cv_mv,q->cv_fault);
  if(q->soc_valid && q->presence!=0 && q->ts_raw>0 && q->ts_raw<=256)
   ret+=sysfs_emit_at(buf,ret,"soc_50e=%d\n",q->soc);
  if(q->soc_valid && q->presence!=0 && q->ts_raw>0 && q->ts_raw<=256)
   ret+=sysfs_emit_at(buf,ret,"eta_mode=%d\neta_min=%d\neta_limit=%d\n",q->eta_mode,q->eta_min,q->eta_limit);
  if(q->batadc>0)ret+=sysfs_emit_at(buf,ret,"batadc_raw=%d\n",q->batadc);
  {
   int c2=rd(q,2),c3=rd(q,3),c12=rd(q,12),c13=rd(q,13),c18=rd(q,18),pg=rd(q,0x50),f=rd(q,0x51);
   ret+=sysfs_emit_at(buf,ret,"ref_active=%d\nref_fault=%d\nref_te=%d\n",q->ref_active,q->ref_fault,q->ref_te);
   if(c2>=0 && c3>=0 && c12>=0 && c13>=0 && c18>=0 && pg>=0 && f>=0)
    ret+=sysfs_emit_at(buf,ret,"iin_sel=%d\nilim_en=%d\nocp_high=%d\nte_en=%d\nwt_fc=%d\nbc12_en=%d\nmivr_active=%d\nsys_uv=%d\n",
     (c2>>2)&3,c3&1,(c13>>2)&1,(c2>>4)&1,c12>>5,c18>>7,(pg>>6)&1,(f>>4)&1);
  }
  ret+=sysfs_emit_at(buf,ret,"fast_verified=%d\nfast_pending=%d\nbattery_charging_confirmed=%d\n",q->fast_verified && q->requested && q->vbus>=8100000 && q->vbus<=9900000 && !q->held && !q->adc_error && q->status==POWER_SUPPLY_STATUS_CHARGING && q->ibat>10000,q->requested || q->detecting,!q->adc_error && q->status==POWER_SUPPLY_STATUS_CHARGING && !q->held && q->ibat>10000);
  ret+=sysfs_emit_at(buf,ret,"board_mode=%d\nboard_verified=%d\n",q->presence==0,q->presence==0 && q->requested && q->fast_verified && !q->adc_error && q->vbus>=8100000 && q->vbus<=9900000);
  {
   int aicr=rd(q,3),ichg=rd(q,7);
   unsigned long remaining=q->trial_end && time_before(jiffies,q->trial_end)?(q->trial_end-jiffies+HZ-1)/HZ:0;
   if(aicr>=0 && ichg>=0)
    ret+=sysfs_emit_at(buf,ret,"iaicr_ma=%d\nichg_ma=%d\naicr_en=%d\n",(aicr>>2)*50+100,(ichg>>2)>=49?5000:((ichg>>2)+1)*100,!!(aicr&2));
   ret+=sysfs_emit_at(buf,ret,"limits_active=%d\ntarget_in_ma=%d\ntarget_bat_ma=%d\ntrial_s=%lu\n",q->limits,q->limits?q->target_in:0,q->limits?q->target_bat:0,remaining);
  }
  gauge_sample(q,buf,&ret);
  ret+=sysfs_emit_at(buf,ret,"ts_bat_raw=%d\n",q->ts_raw);
  if(q->ntc_mc>=-25000)ret+=sysfs_emit_at(buf,ret,"ntc_mc=%d\n",q->ntc_mc);
 }
 mutex_unlock(&q->lock);return ret;
}
static DEVICE_ATTR_RO(telemetry);

/* One bounded read for the power page. Age is relative to boot time, so
 * setting the wall clock or suspending cannot stretch historical samples. */
static ssize_t history_show(struct device *dev,struct device_attribute *attr,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 unsigned long now=ktime_get_boottime_seconds();
 int i,n=0;
 if(!mutex_trylock(&q->lock))return -EAGAIN;
 for(i=q->hist_count;i>0;i--){
  int k=(q->hist_head+360-i)%360;
  unsigned long age=(now-q->hist_sec[k])/60;
  if(age<360)n+=sysfs_emit_at(buf,n,"%lu,%u,%u\n",age,q->hist_pct[k],q->hist_mode[k]);
 }
 mutex_unlock(&q->lock);
 return n;
}
static DEVICE_ATTR_RO(history);

#include "charge.c"
#include "otg.c"
#include "reference.c"
#include "policy.c"
static struct attribute *attrs[]={&dev_attr_port.attr,&dev_attr_otg.attr,&dev_attr_window.attr,&dev_attr_trial.attr,&dev_attr_negotiate.attr,&dev_attr_source.attr,&dev_attr_telemetry.attr,&dev_attr_history.attr,NULL};
static const struct attribute_group group={.name="q10_power",.attrs=attrs};
static int probe(struct i2c_client *c)
{
 struct q10_power *q;struct power_supply_config cfg={};int id,ret;
 id=i2c_smbus_read_byte_data(c,0x40);if(id<0)return id;if((id>>4)!=9)return -ENODEV;
 q=devm_kzalloc(&c->dev,sizeof(*q),GFP_KERNEL);if(!q)return -ENOMEM;q->client=c;mutex_init(&q->lock);cfg.drv_data=q;cfg.of_node=c->dev.of_node;
 if(cell_guard(q))return -EIO;
 q->probe_ms=ktime_to_ms(ktime_get_boottime());
 dev_info(&c->dev,"Lab44 RT9467 probe start ms=%lu\n",q->probe_ms);
 q->next_sample=jiffies;
 q->edev=extcon_get_edev_by_phandle(&c->dev,0);
 if(IS_ERR(q->edev))
  return dev_err_probe(&c->dev,PTR_ERR(q->edev),"IDDIG provider unavailable\n");
 i2c_set_clientdata(c,q);

 INIT_DELAYED_WORK(&q->policy,policy_work);
 /* Recover experimental setpoints left by an interrupted boot. */
 ret=rd(q,7);
 if(ret<0)return ret;
 if((ret>>2)>19 && checked(q,7,0xfc,0x4c))return -EIO;
 ret=rd(q,2);
 if(ret<0)return ret;
 if((ret&0x0c)==8 && (checked(q,3,0xfe,0x22) || checked(q,2,0x0c,4)))return -EIO;
 INIT_DELAYED_WORK(&q->supply,ref_work);
 q->presence=q->ref_te=q->observed=q->raw=-1;
 q->phase_name="startup";q->drop="none";q->reason="disabled";
 q->cable_nb.notifier_call=cable_event;
 atomic_set(&q->edges,0);
 find_gauge(q);
 /* Synchronous identification and bare-board setup before publishing
  * the supply. Input changes and unavailable readings defer to ref_work. */
 q->probe_rc=probe_supply(q);
 q->probe_presence=q->presence;
 q->probe_done_ms=boot_ms();
 q->early=true;
 dev_info(&c->dev,"Lab44 probe supply ms=%lu rc=%d presence=%d bare=%d ts=%d cc=%d id_host=%d\n",
          q->probe_done_ms,q->probe_rc,q->presence,q->bare_init,q->ts_raw,q->cc,q->id_host);
 q->stable_after=jiffies;
 q->booted=true;
 ret=devm_add_action_or_reset(&c->dev,exit_policy,q);if(ret)return ret;
 if(q->edev){
  ret=devm_extcon_register_notifier_all(&c->dev,q->edev,&q->cable_nb);
  if(ret)dev_warn(&c->dev,"extcon notifier %d, using state refresh\n",ret);
 }
 ret=devm_device_add_group(&c->dev,&group);if(ret)return ret;
 dev_info(&c->dev,"Lab44 built-in RT9467 probe=%lums revision=%x\n",q->probe_ms,id);
 ret=PTR_ERR_OR_ZERO(devm_power_supply_register(&c->dev,&desc,&cfg));
 if(!ret){
  mod_delayed_work(system_wq,&q->supply,0);
  mod_delayed_work(system_wq,&q->policy,6*HZ);
 }
 return ret;
}
static const struct of_device_id match[]={{.compatible="compal,q10-rt9467-telemetry"},{}};
MODULE_DEVICE_TABLE(of,match);
static void power_shutdown(struct i2c_client *c)
{
 struct q10_power *q=i2c_get_clientdata(c);
 ref_exit(q);
 cancel_delayed_work_sync(&q->policy);
 mutex_lock(&q->lock);

 set_hold(q,false);
 mutex_unlock(&q->lock);
}
static int q10_suspend(struct device *dev)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int ret;
 mutex_lock(&q->lock);
 ret=port_reset(q,"suspend");
 q->suspended=!ret;
 mutex_unlock(&q->lock);
 return ret;
}
static int q10_resume(struct device *dev)
{
 struct q10_power *q=dev_get_drvdata(dev);
 mutex_lock(&q->lock);
 cell_guard(q);
 q->suspended=false;
 q->observed=-1;
 mod_delayed_work(system_wq,&q->supply,0);
 mutex_unlock(&q->lock);
 return 0;
}
static DEFINE_SIMPLE_DEV_PM_OPS(power_pm,q10_suspend,q10_resume);
static struct i2c_driver q10_power_driver={.shutdown=power_shutdown,.driver={.pm=pm_sleep_ptr(&power_pm),.name="q10-power",.of_match_table=match},.probe=probe};
module_i2c_driver(q10_power_driver);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 RT9467 ADC telemetry; DCP negotiation");
