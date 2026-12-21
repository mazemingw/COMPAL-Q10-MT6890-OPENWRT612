/* Lab18. Restore the P20 DCP transaction with a bounded, monitored session. */
static int release_dpdm(struct q10_power *q)
{
 int e=0;
 q->fast_verified=false;
 q->fast_until=0;
 if(q->requested){
  e=update(q,0x13,0xe0,0x80);
  if(e<0)return e;
  q->requested=false;
 }
 if(q->detecting){
  e=update(q,0x12,0xb0,q->saved);
  if(e>=0)q->detecting=false;
 }
 return e;
}
/* Only a fresh positive charge current and valid NTC count as evidence.
 * A cached gauge, TE, a floating BAT pin or USB input power alone do not. */
static bool fast_battery(struct q10_power *q)
{
 return !q->error && !q->adc_error && !q->held && !q->verify &&
        q->status==POWER_SUPPLY_STATUS_CHARGING && q->ibat>10000 &&
        q->vbat>=3300000 && q->vbat<=4250000 &&
        q->ntc_mc>=10000 && q->ntc_mc<=40000 &&
        q->junction>=0 && q->junction<=700;
}
static bool fast_input(struct q10_power *q)
{
 return !q->stopping && !q->armed && !q->owned && !q->ref_fault && ref_sink(q);
}
static void fast_monitor(struct q10_power *q)
{
 int dp;
 if(!q->fast_until || !time_before(jiffies,q->fast_until) ||
    !fast_input(q) || q->held || q->verify)goto drop;
 if(!q->requested)return;
 dp=rd(q,0x13);
 if(dp<0 || (dp&7)!=4)goto drop;
 if(time_before(jiffies,q->fast_check))return;
 q->sampled=0;
 if(refresh(q)<0 || !fast_input(q) || !fast_battery(q) ||
    q->vbus<4500000 || q->vbus>9900000)goto drop;
 if(q->vbus>=8100000)q->fast_verified=true;
 else if(q->fast_verified || !time_before(jiffies,q->fast_ramp))goto drop;
 q->fast_check=jiffies+2*HZ;
 return;
drop:
 release_dpdm(q);
}
static ssize_t negotiate_store(struct device *dev,struct device_attribute *a,const char *buf,size_t count)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int ret,dp,reg,otg;
 mutex_lock(&q->lock);
 q->sampled=0;
 if(sysfs_streq(buf,"release")){ret=release_dpdm(q);goto out;}
 ret=-EAGAIN;
 if(!fast_input(q))goto out;
 if(sysfs_streq(buf,"keep")){
  if(!q->requested || !q->detecting || !q->fast_verified ||
     !time_before(jiffies,q->fast_until))goto out;
  fast_monitor(q);
  if(!q->requested || !q->fast_verified)goto out;
  q->fast_until=jiffies+10*HZ;
  ret=0;goto out;
 }
 if(q->ref_active){
  if(!sysfs_streq(buf,"detect") || refresh(q)<0 || !fast_battery(q))goto out;
  if(ref_restore(q)<0){q->ref_fault=true;ret=-EIO;goto out;}
  q->sampled=0;
 }
 ret=refresh(q);
 if(ret<0)goto out;
 dp=rd(q,0x13);reg=rd(q,0x12);otg=rd(q,1);
 if(dp<0||reg<0||otg<0){ret=-EIO;goto out;}
 ret=-EAGAIN;
 if((otg&7) || !fast_input(q) || !fast_battery(q) ||
    q->vbus<4500000 || q->vbus>5500000)goto out;
 if(sysfs_streq(buf,"detect")){
  if(q->detecting||q->requested)goto out;
  if((dp&7)==2 || (dp&7)==5)goto out;
  q->saved=reg;q->detecting=true;
  q->fast_earliest=jiffies+2*HZ;
  q->fast_until=jiffies+10*HZ;
  ret=update(q,0x12,0x80,0);
  if(!ret)ret=update(q,0x12,0xb0,0xb0);
  if(ret<0)release_dpdm(q);
 }else if(sysfs_streq(buf,"request9")){
  if(time_before(jiffies,q->fast_earliest)||!time_before(jiffies,q->fast_until)||!q->detecting||q->requested||(dp&7)!=4||!(reg&0x80))goto out;
  /* Reinstating the original ILIM mode may restore TE=0. A battery
   * confirmed twice must keep charge termination during a 9 V session. */
  if(checked(q,2,0x10,0x10)){ret=-EIO;goto out;}
  ret=rd(q,0x19);
  if(ret<0)goto out;
  if(ret&0x80){ret=-EBUSY;goto out;}
  q->fast_until=jiffies+13*HZ;
  q->fast_ramp=jiffies+6*HZ;
  q->fast_check=jiffies+HZ;
  q->fast_verified=false;
  ret=i2c_smbus_write_byte_data(q->client,0x19,0xc7);
  if(!ret){
   q->requested=true;
   ret=update(q,0x13,0xe0,0x20);
  }
  if(ret<0)release_dpdm(q);
 }else ret=-EINVAL;
out:
 q->sampled=0;
 mutex_unlock(&q->lock);
 if(ret<0)return ret;
 return count;
}
static DEVICE_ATTR_WO(negotiate);
