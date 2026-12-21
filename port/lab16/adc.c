/* RT9467. Serialized by q->lock. Keep the 4.19.205 reference clear,
 * start, 35 ms settle and two-byte result burst. Check for an already
 * stuck channel before starting. No undocumented register access. */
static int adc(struct q10_power *q,int channel)
{
 struct i2c_client *c=q->client;
 int ret,ctl=-1,i,stat,raw;
 u8 data[2];

 ctl=rd(q,0x11);
 if(ctl<0){ret=ctl;goto fail;}
 if(ctl&1){ret=-ETIMEDOUT;goto fail;}
 ret=i2c_smbus_write_byte_data(c,0x11,0);
 if(ret<0)goto fail;
 /* Select before starting. Separate conversions avoid confusing a
  * previous TEMP_JC result with a new VBUS measurement. */
 ret=i2c_smbus_write_byte_data(c,0x11,channel<<4);
 if(ret<0)goto fail;
 ctl=rd(q,0x11);
 if(ctl!=(channel<<4)){ret=ctl<0?ctl:-EIO;goto fail;}
 usleep_range(1000,1500);
 ret=i2c_smbus_write_byte_data(c,0x11,(channel<<4)|1);
 if(ret<0)goto fail;
 /* Do not rely on ADC_STAT alone. Bound the wait even after role loss. */
 for(i=0;i<11;i++){
  msleep(35);
  if(q->owned && cc_source(q)!=1){ret=-ENODEV;goto fail;}
  ctl=rd(q,0x11);
  if(ctl<0){ret=ctl;goto fail;}
  if((ctl>>4)!=channel){ret=-EIO;goto fail;}
  if(ctl&1)continue;
  stat=rd(q,0x42);
  if(stat<0){ret=stat;goto fail;}
  if(!(stat&1))break;
 }
 if(i==11){ret=-ETIMEDOUT;goto fail;}
 /* Allow result latches to settle after both completion bits clear. */
 usleep_range(2000,3000);
 ret=i2c_smbus_read_i2c_block_data(c,0x44,sizeof(data),data);
 if(ret==sizeof(data)){
  raw=(data[0]<<8)|data[1];
  if(channel==1){
   q->prior_ch=q->last_ch;
   q->prior_raw=q->last_raw;
   q->vbus_polls=i+1;
  }
  q->last_ch=channel;q->last_raw=raw;
  return raw;
 }
 if(ret>=0)ret=-EIO;
fail:
 q->adc_channel=channel;q->adc_ctrl=ctl;q->adc_errno=ret;
 if(q->owned){
  q->latched=true;
  stop_otg(q,ret==-ENODEV?"role-changed":"adc-error");
 }
 dev_warn_ratelimited(&c->dev,"Lab16 ADC ch=%d rc=%d ctrl=%x stat=%x\n",channel,ret,ctl,rd(q,0x42));
 return ret;
}
