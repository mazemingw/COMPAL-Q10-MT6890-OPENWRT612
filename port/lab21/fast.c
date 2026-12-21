/* Lab21. Restore the P20 DCP transaction with a bounded, monitored session. */
static int limit_restore(struct q10_power *q);
static int release_dpdm(struct q10_power *q)
{
 int e=0;
 q->fast_verified=false;
 q->fast_until=0;
 if(limit_restore(q))return -EIO;
 if(q->requested){
  if(q->legacy_dp)e=update(q,0x13,0xe0,0x80);
  if(e<0)return e;
  q->requested=false;q->legacy_dp=false;
 }
 if(q->detecting){
  e=update(q,0x12,0xb0,q->saved);
  if(e>=0)q->detecting=false;
 }
 if(!e && q->board){
  if(q->board_en && checked(q,2,1,1))return -EIO;
  q->board=false;q->board_en=false;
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
/* Status 3 is non-standard SDP. Use only the documented PE2 pulse
 * request on this path. The known DCP transaction is kept separate. */
static bool source_ok(int dp)
{
 return dp>=0 && ((dp&7)==3 || (dp&7)==4);
}
static bool board_ok(struct q10_power *q)
{
 int ctrl=rd(q,2);
 return ctrl>=0 && !q->error && !q->adc_error && !q->low && !q->held &&
        !q->verify && !q->gauge && q->ibat==0 && q->status!=POWER_SUPPLY_STATUS_FULL &&
        q->junction>=0 && q->junction<=600 &&
        (!q->board || (!(ctrl&1) && q->status!=POWER_SUPPLY_STATUS_CHARGING));
}
static bool valid_supply(struct q10_power *q)
{
 return q->board ? board_ok(q) : fast_battery(q);
}
static bool fast_input(struct q10_power *q)
{
 return !q->stopping && !q->disabling && !q->owned && !q->ref_fault && ref_sink(q);
}
#include "limits.c"
static void fast_monitor(struct q10_power *q)
{
 int dp;
 if(!q->fast_until || !time_before(jiffies,q->fast_until) ||
    !fast_input(q) || q->held || q->verify)goto drop;
 if(!q->requested)return;
 dp=rd(q,0x13);
 if(!source_ok(dp) || (q->legacy_dp && (dp&7)!=4))goto drop;
 if(time_before(jiffies,q->fast_check))return;
 q->sampled=0;
 if(refresh(q)<0 || !fast_input(q) || !valid_supply(q) ||
    q->vbus<4500000 || q->vbus>9900000)goto drop;
 if(q->vbus>=8100000)q->fast_verified=true;
 else if(q->fast_verified || !time_before(jiffies,q->fast_ramp))goto drop;
 if(q->limits && limit_tick(q))goto drop;
 q->fast_check=jiffies+(q->trial_end?HZ:2*HZ);
 return;
drop:
 release_dpdm(q);
}
static ssize_t negotiate_store(struct device *dev,struct device_attribute *a,const char *buf,size_t count)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int ret,dp,reg,otg;
 bool bare=sysfs_streq(buf,"board-detect");
 bool detect=bare || sysfs_streq(buf,"detect");
 mutex_lock(&q->lock);
 q->sampled=0;
 if(sysfs_streq(buf,"release")){ret=release_dpdm(q);goto out;}
 ret=-EAGAIN;
 if(!fast_input(q))goto out;
 if(sysfs_streq(buf,"keep")){
  if(!q->requested || !q->fast_verified ||
     !time_before(jiffies,q->fast_until))goto out;
  fast_monitor(q);
  if(!q->requested || !q->fast_verified)goto out;
  if(!q->board && !q->limits){
   q->sampled=0;
   if(refresh(q)<0 || limit_begin(q)<0){release_dpdm(q);goto out;}
  }
  q->fast_until=jiffies+10*HZ;
  ret=0;goto out;
 }
 /* Revalidate an already-high wall supply after a lost software lease.
  * No PE pulses, no writes to DPDM and no change to limits until keep. */
 if(sysfs_streq(buf,"adopt")){
  if(q->requested || q->detecting || q->board || q->ref_active ||
     refresh(q)<0 || !fast_input(q) || !fast_battery(q) ||
     !source_ok(rd(q,19)) || q->vbus<8100000 || q->vbus>9900000)goto out;
  if(checked(q,2,0x10,0x10))goto out;
  q->requested=true;q->fast_verified=false;q->fast_until=jiffies+12*HZ;
  q->fast_ramp=jiffies+3*HZ;q->fast_check=jiffies+HZ;
  ret=0;goto out;
 }
 if(detect && (q->detecting || q->requested || q->board))goto out;
 if(bare){
  if(refresh(q)<0 || !board_ok(q) || (q->ref_active && q->ref_te!=0))goto out;
  if(q->vbus<4500000 || q->vbus>5500000)goto out;
 }
 if(q->ref_active){
  if(!detect || refresh(q)<0 || (!bare && !fast_battery(q)))goto out;
  if(ref_restore(q)<0){q->ref_fault=true;ret=-EIO;goto out;}
  q->sampled=0;
 }
 ret=refresh(q);
 if(ret<0)goto out;
 dp=rd(q,0x13);reg=rd(q,0x12);otg=rd(q,1);
 if(dp<0||reg<0||otg<0){ret=-EIO;goto out;}
 ret=-EAGAIN;
 if((otg&7) || !fast_input(q) || !(bare?board_ok(q):valid_supply(q)) ||
    q->vbus<4500000 || q->vbus>5500000)goto out;
 if(detect){
  if(q->detecting||q->requested)goto out;
  if((dp&7)==2 || (dp&7)==5)goto out;
  if(bare){
   int c=rd(q,2);
   if(c<0)goto out;
   q->board_en=!!(c&1); q->board=true;
   if(checked(q,2,1,0)){release_dpdm(q);ret=-EIO;goto out;}
  }
  q->saved=reg;q->detecting=true;
  q->fast_earliest=jiffies+2*HZ;
  q->fast_until=jiffies+10*HZ;
  ret=update(q,0x12,0x80,0);
  if(!ret)ret=update(q,0x12,0xb0,0xb0);
  if(ret<0)release_dpdm(q);
 }else if(sysfs_streq(buf,"request9")){
  if(time_before(jiffies,q->fast_earliest)||!time_before(jiffies,q->fast_until)||!q->detecting||q->requested||!source_ok(dp)||!(reg&0x80))goto out;
  /* Reinstating the original ILIM mode may restore TE=0. A battery
   * confirmed twice must keep charge termination during a 9 V session. */
  if(!q->board && checked(q,2,0x10,0x10)){ret=-EIO;goto out;}
  ret=rd(q,0x19);
  if(ret<0)goto out;
  if(ret&0x80){ret=-EBUSY;goto out;}
  if(!fast_input(q) || !valid_supply(q) || rd(q,0x13)!=dp){ret=-EAGAIN;goto out;}
  q->fast_until=jiffies+13*HZ;
  q->fast_ramp=jiffies+6*HZ;
  q->fast_check=jiffies+HZ;
  q->fast_verified=false;
  ret=i2c_smbus_write_byte_data(q->client,0x19,0xc7);
  if(!ret){
   q->requested=true;
   q->legacy_dp=!q->board && !q->armed && (dp&7)==4;
   if(q->legacy_dp)ret=update(q,0x13,0xe0,0x20);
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
