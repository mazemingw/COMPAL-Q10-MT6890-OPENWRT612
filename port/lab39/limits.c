/* All calls hold q->lock. IAICR is a ceiling, never a request to draw the
 * full adapter rating. Preserve the board ILIM pin, OCP, 50E CV cap and safety timer. */
static int limit_restore(struct q10_power *q)
{
 int e=0;
 if(!q->limits)return 0;
 q->trial_end=0;
 /* Always attempt both reductions, including after a partial I2C write. */
 e|=checked(q,7,0xfc,q->saved_i[2]);
 e|=checked(q,3,0xfe,(8<<2)|2);
 if(!e)e=checked(q,2,0x0c,q->saved_i[0]);
 if(!e)e=checked(q,3,0xfe,q->saved_i[1]);
 if(e)return -EIO;
 q->limits=false;q->sampled=0;
 return 0;
}
static int charge_ma(int c7)
{
 int ma=((c7>>2)+1)*100;
 return ma>5000?5000:ma;
}
static int limit_write(struct q10_power *q,int in,int bat)
{
 int code=((in-100)/50<<2)|2,ichg=(bat/100-1)<<2;
 if(bat<100 || bat>5000 || in<500 || in>3000 ||
    in%50 || bat%100)return -EINVAL;
 if(bat<q->now_bat && checked(q,7,0xfc,ichg))return -EIO;
 if(checked(q,3,0xfe,code) || checked(q,2,0x0c,8))return -EIO;
 if(bat>=q->now_bat && checked(q,7,0xfc,ichg))return -EIO;
 q->now_in=in;q->now_bat=bat;q->sampled=0;
 return 0;
}
static int limit_default(struct q10_power *q)
{
 q->trial_end=0;
 q->target_in=1500;q->target_bat=charge_ma(q->saved_i[2]);
 return limit_write(q, q->now_in>1500?1500:q->now_in,
                    q->now_bat>q->target_bat?q->target_bat:q->now_bat);
}
static int limit_begin(struct q10_power *q)
{
 int c2=rd(q,2),c3=rd(q,3),c7=rd(q,7);
 if(c2<0 || c3<0 || c7<0 || (c2&0x13)!=0x13 || !fast_input(q) ||
    !source_ok(rd(q,19)) || !fast_battery(q) || q->board ||
    q->vbus<8100000 || q->vbus>9900000)return -EAGAIN;
 q->saved_i[0]=c2;q->saved_i[1]=c3;q->saved_i[2]=c7;
 if(charge_ma(c7)>2100)q->saved_i[2]=0x50;
 q->now_in=750;q->now_bat=charge_ma(c7);
 q->limits=true;
 if(q->raw==4 && !q->paused && (c2&0x0c)==4){
  /* Keep CHG_TYP for a confirmed DCP. Manual experiments are the
   * only reason to switch a normal DCP into programmed IAICR. */
  q->auto_limit=true;q->target_in=0;q->now_in=0;
  q->target_bat=q->now_bat;
  return 0;
 }
 return limit_default(q);
}
static bool experiment_ok(struct q10_power *q)
{
 return !q->low && q->vbat>=3500000 && q->vbat<4150000 &&
        q->vbus>=8500000 && q->vbus<=9500000 && q->ntc_mc>=15000 &&
        q->ntc_mc<38000 && q->junction>=0 && q->junction<650;
}
static int limit_tick(struct q10_power *q)
{
 int p=rd(q,0x50),c2=rd(q,2),c3=rd(q,3),c7=rd(q,7);
 int in=q->now_in,bat=q->now_bat;
 if(q->auto_limit)
  return p<0 || c2<0 || c3<0 || c7<0 || (p&0x40) || (c2&0x1f)!=0x17 ? -EIO : 0;
 if(p<0 || c2<0 || c3<0 || c7<0 || (c2&0x1f)!=0x1b ||
    !(c3&2) || ((c3>>2)*50+100)!=in || charge_ma(c7)!=bat ||
    (p&0x40) || q->ibus>(in+200)*1000 || q->ibat>(bat+200)*1000)
  return -EIO;
 if(q->trial_end && (time_after_eq(jiffies,q->trial_end) || !experiment_ok(q)))
  return limit_default(q);
 if(in<q->target_in)in+=250;
 if(in>q->target_in)in=q->target_in;
 if(bat<q->target_bat)bat+=200;
 if(bat>q->target_bat)bat=q->target_bat;
 if(in==q->now_in && bat==q->now_bat)return 0;
 if(!fast_input(q) || !source_ok(rd(q,19)))return -EAGAIN;
 return limit_write(q,in,bat);
}
static ssize_t trial_store(struct device *dev,struct device_attribute *a,const char *buf,size_t count)
{
 struct q10_power *q=dev_get_drvdata(dev);
 unsigned int in=0,bat=0;
 int ret=-EAGAIN;
 bool cancel=sysfs_streq(buf,"stop");
 char tail;
 if(!cancel && (sscanf(buf,"%4u %4u %c",&in,&bat,&tail)!=2 ||
   in<500 || in>3000 || in%50 || bat<1000 || bat>5000 || bat%100))return -EINVAL;
 mutex_lock(&q->lock);
 if(!q->limits || !q->requested || q->board || q->paused || q->phase!=TRACK)goto out;
 if(cancel){if(q->auto_limit){ret=0;goto out;}ret=limit_default(q);if(ret)goto abort_trial;goto out;}
 if(q->trial_end || !q->fast_verified || q->paused || q->phase!=TRACK || q->presence!=1)goto out;
 q->sampled=0;
 if(refresh(q)<0 || !fast_input(q) || !source_ok(rd(q,19)) ||
    !fast_battery(q))goto abort_trial;
 if(!experiment_ok(q))goto out;
 if(q->auto_limit){
  q->auto_limit=false;
  q->now_in=clamp(q->ibus/50000*50,500,1500);
  if(limit_write(q,min(q->now_in,(int)in),min(q->now_bat,(int)bat)))goto abort_trial;
 }
 q->target_in=in;q->target_bat=bat;
 q->trial_end=jiffies+120*HZ;
 ret=limit_tick(q);
 if(!ret)goto out;
abort_trial:
 throttle(q,"trial-io",ret);
out:
 mutex_unlock(&q->lock);
 return ret<0?ret:count;
}
static DEVICE_ATTR_WO(trial);
