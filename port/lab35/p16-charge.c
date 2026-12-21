/* BM1R1A.GLO_023.040 rt9497_chgdet_work_callback and
 * rt9467_set_pe_qc_charger_func. Limit changes to negotiation; no full
 * CHG_CTRL2 write, no changes to CV, current, NTC, JEITA, watchdog or OVP. */
static int update(struct q10_power *q,u8 reg,u8 mask,u8 val)
{
 int old=rd(q,reg);
 if(old<0)return old;
 return i2c_smbus_write_byte_data(q->client,reg,(old&~mask)|(val&mask));
}
static int release_dpdm(struct q10_power *q)
{
 int e=0;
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
static ssize_t negotiate_store(struct device *dev,struct device_attribute *a,const char *buf,size_t count)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int ret,dp,reg,otg;
 mutex_lock(&q->lock);
 q->sampled=0;
 if(sysfs_streq(buf,"defer")){ret=0;goto out;}
 if(sysfs_streq(buf,"release")){ret=release_dpdm(q);goto out;}
 if(q->stopped || !p16_sink(q)){ret=-EAGAIN;goto out;}
 ret=refresh(q);
 if(ret<0)goto out;
 dp=rd(q,0x13);reg=rd(q,0x12);otg=rd(q,1);
 if(dp<0||reg<0||otg<0){ret=-EIO;goto out;}
 ret=-EAGAIN;
 if((otg&1)||q->status!=POWER_SUPPLY_STATUS_CHARGING||
    q->vbus<4500000||q->vbus>5500000||q->vbat<3300000||q->vbat>4250000||
    q->ntc_mc<10000||q->ntc_mc>40000||q->junction<0||q->junction>700)goto out;
 if(sysfs_streq(buf,"detect")){
  if(q->detecting||q->requested)goto out;
  q->saved=reg;q->detecting=true;
  ret=update(q,0x12,0x80,0);
  if(!ret)ret=update(q,0x12,0xb0,0xb0);
  if(ret<0)release_dpdm(q);
 }else if(sysfs_streq(buf,"request9")){
  if(!q->detecting||q->requested||(dp&7)!=4||!(reg&0x80))goto out;
  ret=rd(q,0x19);
  if(ret<0)goto out;
  if(ret&0x80){ret=-EBUSY;goto out;}
  ret=i2c_smbus_write_byte_data(q->client,0x19,0xc7);
  if(!ret){
   q->requested=true;
   ret=update(q,0x13,0xe0,0x20);
   if(ret<0)release_dpdm(q);
  }
 }else ret=-EINVAL;
out:
 q->sampled=0;
 mutex_unlock(&q->lock);
 if(ret<0)return ret;
 return count;
}
static DEVICE_ATTR_WO(negotiate);
static ssize_t source_show(struct device *dev,struct device_attribute *a,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int dp,pg;
 mutex_lock(&q->lock);dp=rd(q,0x13);pg=rd(q,0x50);mutex_unlock(&q->lock);
 if(dp<0||pg<0)return -EIO;
 return sysfs_emit(buf,"%d\n",(pg&0x80)?(dp&7):0);
}
static DEVICE_ATTR_RO(source);
