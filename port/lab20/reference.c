/* 4.19.205 boot-verified.img: probe 8d43cc, check_battery 8d3814.
 * Use only documented fields on a stable 5 V dedicated input. No chip-wide
 * reset on a running board. q->lock serializes window, ADC, sink and OTG. */
static bool ref_sink(struct q10_power *q)
{
 int role=cc_source(q),m=rd(q,1),p=rd(q,0x50),f=rd(q,0x51);
 return !q->owned && role==2 && m>=0 && !(m&7) &&
        p>=0 && (p&0x90)==0x80 && f>=0 && !(f&0xf0);
}

static int ref_restore(struct q10_power *q)
{
 int e=0;
 if(!q->ref_active)return 0;
 /* Restore the input pin and previous ceiling before other state. */
 e|=checked(q,3,1,q->ref_old[1]);
 e|=checked(q,2,0x1c,q->ref_old[0]);
 e|=checked(q,13,4,q->ref_old[3]);
 e|=checked(q,12,0xe0,q->ref_old[2]);
 e|=checked(q,18,0x80,q->ref_old[4]);
 if(e)return -EIO;
 q->ref_active=false;q->ref_te=-1;q->sampled=0;
 return 0;
}

static bool ref_battery(struct q10_power *q)
{
 /* The reference uses IBAT in microamps, not the input or gauge current.
  * Never classify full charge, a user pause, or a failed reading as absence. */
 return q->ibat>10000 || q->status==POWER_SUPPLY_STATUS_FULL ||
        q->held || q->adc_error || q->gauge;
}

#include "fast.c"

static int ref_begin(struct q10_power *q)
{
 const u8 regs[]={2,3,12,13,18};
 int i,v;
 v=rd(q,0x13);
 if(!ref_sink(q) || v<0 || (v&7)!=4 || q->detecting || q->requested)return -EAGAIN;
 for(i=0;i<5;i++){
  v=rd(q,regs[i]);if(v<0)return v;
  q->ref_old[i]=v;
 }
 q->ref_active=true;
 if(checked(q,2,0x0c,0))goto fail;
 msleep(150);
 if(!ref_sink(q))goto fail;
 v=rd(q,0x13);
 if(v<0 || (v&7)!=4)goto fail;
 if(checked(q,3,1,0) || checked(q,13,4,4))goto fail;
 q->sampled=0;
 if(refresh(q)<0 || !ref_sink(q) || q->adc_error ||
    q->junction<0 || q->junction>700 || q->vbus<4500000 || q->vbus>5500000)goto fail;
 q->ref_te=ref_battery(q);
 if(checked(q,2,0x10,q->ref_te?0x10:0) ||
    checked(q,12,0xe0,4<<5) || checked(q,18,0x80,0))goto fail;
 q->ref_next=jiffies+3*HZ;
 dev_info(&q->client->dev,"Lab20 reference sink, IINLMTSEL=0 ILIM_EN=0 OCP=1 TE=%d WT_FC=4 BC12=0\n",q->ref_te);
 return 0;
fail:
 ref_restore(q);
 return -EIO;
}

static void ref_tick(struct q10_power *q)
{
 int dp;
 if(q->owned || q->stopping)return;
 if(q->detecting || q->requested || q->board){
  q->ref_seen=0;
  fast_monitor(q);
  return;
 }
 if(!ref_sink(q)){
  q->ref_seen=0;
  if(!ref_restore(q) && cc_source(q)!=2)q->ref_fault=false;
  return;
 }
 if(q->ref_fault){ref_restore(q);return;}
 if(!q->ref_active){
  dp=rd(q,0x13);
  if(dp<0 || (dp&7)!=4){q->ref_seen=0;return;}
  if(++q->ref_seen<2)return;
  q->sampled=0;
  if(refresh(q)<0 || q->adc_error || q->junction<0 || q->junction>700)goto fail;
  if(q->vbus>5500000){q->ref_seen=0;return;}
  if(q->vbus<4500000 || ref_begin(q)<0)goto fail;
  return;
 }
 if(time_before(jiffies,q->ref_next))return;
 q->sampled=0;
 if(refresh(q)<0 || q->adc_error || q->junction<0 || q->junction>700 ||
    q->vbus<4500000 || q->vbus>5500000 || !ref_sink(q))goto fail;
 if(!q->ref_te && ref_battery(q)){
  if(checked(q,2,0x10,0x10))goto fail;
  q->ref_te=1;
 }
 /* Check more often than LED work while waiting for battery current. */
 q->ref_next=jiffies+(q->ref_te?5:1)*HZ;
 return;
fail:
 q->ref_fault=true;
 ref_restore(q);
 dev_warn_ratelimited(&q->client->dev,"Lab20 reference charger aborted, check input and telemetry\n");
}

static void ref_work(struct work_struct *work)
{
 struct q10_power *q=container_of(to_delayed_work(work),struct q10_power,supply);
 mutex_lock(&q->lock);
 ref_tick(q);
 if(!q->stopping)schedule_delayed_work(&q->supply,msecs_to_jiffies(q->ref_active?150:400));
 mutex_unlock(&q->lock);
}

static void ref_exit(struct q10_power *q)
{
 cancel_delayed_work_sync(&q->supply);
 mutex_lock(&q->lock);
 if(release_dpdm(q))dev_warn(&q->client->dev,"Lab20 DCP release failed\n");
 if(ref_restore(q))dev_warn(&q->client->dev,"Lab20 failed restoring input profile\n");
 mutex_unlock(&q->lock);
}

/* One finite BC1.2 measurement. Never assert a PE pattern or drive D+/D-
 * to request a higher voltage. The worker owns subsequent charge policy. */
static ssize_t recheck_store(struct device *dev,struct device_attribute *attr,const char *buf,size_t len)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int i,dp,old,ret=-EAGAIN;
 if(!sysfs_streq(buf,"detect"))return -EINVAL;
 mutex_lock(&q->lock);
 if(q->detecting || q->requested || q->ref_active || q->ref_fault || q->stopping || !ref_sink(q))goto out;
 dp=rd(q,0x13);old=rd(q,0x12);
 if(dp<0 || old<0 || ((dp&7)!=0 && (dp&7)!=3))goto out;
 if(checked(q,0x12,0x80,0) || checked(q,0x12,0xb0,0xb0)){ret=-EIO;goto restore;}
 for(i=0;i<16;i++){
  msleep(100);
  if(!ref_sink(q))goto restore;
 }
 dp=rd(q,0x13);
 if(dp>=0 && (dp&7)==4){
  q->sampled=0;
  if(refresh(q)<0 || q->adc_error || q->junction<0 || q->junction>700 ||
     q->vbus<4500000 || q->vbus>5500000)goto restore;
  ret=ref_begin(q);
  if(!ret){
   q->ref_old[4]=old;
   if(checked(q,0x12,0xb0,old&0x30)){
    q->ref_fault=true;ref_restore(q);ret=-EIO;
   }else goto out;
  }
 }
restore:
 if(checked(q,0x12,0xb0,old)){q->ref_fault=true;ret=-EIO;}
out:
 mutex_unlock(&q->lock);
 return ret<0?ret:len;
}
static DEVICE_ATTR_WO(recheck);
