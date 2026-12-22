/* RT9467. Serialized by q->lock. Keep the 4.19.205 reference clear,
 * start, 35 ms settle and two-byte result burst. Check for an already
 * stuck channel before starting. No undocumented register access. */
static int adc_attempt(struct q10_power *q,int channel)
{
 struct i2c_client *c=q->client;
 int ret,ctl=-1,i,stat,raw;
 u8 data[2];

 q->adc_step=1;
 ctl=rd(q,0x11);
 if(ctl<0){ret=ctl;goto fail;}
 if(ctl&1){ret=-ETIMEDOUT;goto fail;}
 q->adc_step=2;
 ret=i2c_smbus_write_byte_data(c,0x11,0);
 if(ret<0)goto fail;
 /* Select before starting. Separate conversions avoid confusing a
  * previous TEMP_JC result with a new VBUS measurement. */
 q->adc_step=3;
 ret=i2c_smbus_write_byte_data(c,0x11,channel<<4);
 if(ret<0)goto fail;
 ctl=rd(q,0x11);
 if(ctl!=(channel<<4)){ret=ctl<0?ctl:-EIO;goto fail;}
 usleep_range(1000,1500);
 q->adc_step=4;
 ret=i2c_smbus_write_byte_data(c,0x11,(channel<<4)|1);
 if(ret<0)goto fail;
 /* Do not rely on ADC_STAT alone. Bound the wait even after role loss. */
 q->adc_step=5;
 for(i=0;i<11;i++){
  msleep(35);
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
 q->adc_step=6;
 ret=i2c_smbus_read_i2c_block_data(c,0x44,sizeof(data),data);
 if(ret==sizeof(data)){
  raw=(data[0]<<8)|data[1];
  return raw;
 }
 if(ret>=0)ret=-EIO;
fail:
 q->adc_stage=q->adc_step;q->adc_channel=channel;q->adc_ctrl=ctl;q->adc_errno=ret;
 dev_warn_ratelimited(&c->dev,"Lab38 ADC ch=%d rc=%d ctrl=%x stat=%x\n",channel,ret,ctl,rd(q,0x42));
 return ret;
}

/* Never reissue a charge command. Only sample again on a transient bus
 * failure. adc_attempt refuses to start over an active conversion. */
static int adc(struct q10_power *q,int channel)
{
 int v=adc_attempt(q,channel);
 if(v==-ENXIO || v==-EAGAIN || v==-EREMOTEIO || v==-EIO){
  q->adc_retries++;
  msleep(40);
  v=adc_attempt(q,channel);
 }
 return v;
}
