/* Only touch RT9467 CHG_EN. The battery can supplement a weak input.
 * Restore only a bit that this driver disabled. Never force a cold start. */
static int set_hold(struct q10_power *q, bool hold)
{
 int v=rd(q,2), ret;
 if(v<0)return v;
 if(hold&&!q->held&&!(v&1))return -EAGAIN;
 if(!hold&&!q->held)return 0;
 if(!hold && cell_guard(q))return -EIO;
 if(!!(v&1)==hold){
  ret=update(q,2,1,hold?0:1);
  if(ret<0)return ret;
  q->held=hold;
  v=rd(q,2);
  if(v<0||!!(v&1)==hold)return -EIO;
 }
 q->held=hold;
 q->sampled=0;
 return 0;
}
static void policy_work(struct work_struct *work)
{
 struct q10_power *q=container_of(to_delayed_work(work),struct q10_power,policy);
 int otg;
 mutex_lock(&q->lock);
 if(q->stopping || q->suspended)goto out;
 if(q->presence==0)goto reset;
 if(!q->low){
  /* Maintain history with LuCI closed, without waking negotiation or
   * interfering with a pending role transition. */
  if(q->presence==1 && !q->role_changing && !q->detecting &&
     !atomic_read(&q->edges))refresh(q);
  set_hold(q,false);
  goto out;
 }
 otg=rd(q,1);
 if(otg<0||refresh(q)<0)goto reset;
 if((otg&1)||q->vbus<4300000){
  q->verify=q->wait_ticks=q->rest_uv=0;
  q->direct=q->prefer;
  if(!(otg&1))set_hold(q,false);
  goto reset;
 }
 if(q->held && q->vbat>q->low)set_hold(q,true);
 if(q->ntc_mc<10000||q->ntc_mc>40000||q->junction<0||q->junction>700||
    q->vbus>9900000||q->vbat<3000000||q->vbat>4350000)goto reset;
 if(q->held){
  if(q->verify){
   if(--q->verify)goto reset;
   q->rest_uv=q->vbat;
   /* Confirm with charging paused. Do not resume when full or outside
    * the normal range. Space repeat checks by at least three minutes. */
   if(q->rest_uv+15000<q->high && q->status!=POWER_SUPPLY_STATUS_FULL){
    if(!set_hold(q,false)){q->direct=false;q->wait_ticks=30;}
   }
   goto reset;
  }
  if(q->vbat<=q->low){
   if(++q->below>=3){set_hold(q,false);q->direct=false;goto reset;}
  }else q->below=0;
 }else if(q->wait_ticks>0){
  q->wait_ticks--;q->above=0;
 }else if(q->vbat>=q->high || (q->direct&&q->vbat>q->low+50000)){
  if(++q->above>=3){
   bool initial=q->direct;
   if(!set_hold(q,true)&&!initial)q->verify=3;
   goto reset;
  }
 }else{
  q->direct=false;
  q->above=0;
 }
 goto out;
reset:
 q->above=q->below=0;
out:
 if(!q->stopping)schedule_delayed_work(&q->policy,6*HZ);
 mutex_unlock(&q->lock);
}
static ssize_t window_store(struct device *dev,struct device_attribute *attr,const char *buf,size_t len)
{
 struct q10_power *q=dev_get_drvdata(dev);
 unsigned int lo,hi,direct;
 char extra;
 int ret=0;
 if(sscanf(buf,"%u %u %u %c",&lo,&hi,&direct,&extra)!=3||direct>1)return -EINVAL;
 if((lo||hi||direct)&&(lo<3710||lo>CELL_CV_MV||hi>CELL_CV_MV||lo+50>hi))return -EINVAL;
 mutex_lock(&q->lock);
 q->verify=q->wait_ticks=q->rest_uv=0;
 q->low=lo*1000;q->high=hi*1000;q->prefer=q->direct=direct;
 q->above=q->below=0;
 if(!lo || (!direct && q->held && q->vbat>3000000 && q->vbat<q->high && q->ntc_mc>=10000 && q->ntc_mc<=40000))ret=set_hold(q,false);
 mod_delayed_work(system_wq,&q->policy,0);
 mutex_unlock(&q->lock);
 if(ret<0)return ret;
 return len;
}
static DEVICE_ATTR_WO(window);

/* Q10 I2C4 optional BQ27426. One read-only check, no unseal, reset or gauge writes. */
static void find_gauge(struct q10_power *q)
{
 struct i2c_client *g=i2c_new_dummy_device(q->client->adapter,0x55);
 int mv;
 if(IS_ERR(g))return;
 mv=i2c_smbus_read_word_data(g,0x04);
 if(mv<2800||mv>4500){
  i2c_unregister_device(g);
  dev_info(&q->client->dev,"No valid BQ27426 voltage at 0x55\n");
  return;
 }
 q->gauge=g;
}
static void gauge_sample(struct q10_power *q,char *buf,int *len)
{
 int mv,ma,soc;
 if(!q->gauge)return;
 mv=i2c_smbus_read_word_data(q->gauge,0x04);
 if(mv<2800||mv>4500||abs(mv-q->vbat/1000)>200)return;
 ma=i2c_smbus_read_word_data(q->gauge,0x10);
 soc=i2c_smbus_read_word_data(q->gauge,0x1c);
 if(ma<0||abs((int)(s16)ma)>8000||soc<0||soc>100)return;
 *len+=sysfs_emit_at(buf,*len,"gauge_ua=%d\ngauge_soc=%d\n",(s16)ma*1000,soc);
}
static void exit_policy(void *arg)
{
 struct q10_power *q=arg;
 ref_exit(q);
 cancel_delayed_work_sync(&q->policy);
 set_hold(q,false);
 if(q->gauge)i2c_unregister_device(q->gauge);
}
