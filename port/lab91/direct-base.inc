/* SPDX-License-Identifier: GPL-2.0-only */
/* Direct DTs only. Supply setup is serialized with ADC and DPDM under
 * q->lock, or runs at probe before publication. Never enable boost. */
static bool dc_sink(struct q10_power *q)
{
 struct direct_sample s=sample_port(q);
 int fault=rd(q,0x51),pe=rd(q,0x19);
 q->input=s;
 return !q->stopped && !q->cv_fault && s.cc==2 && !s.id &&
        s.pg>=0 && (s.pg&0x90)==0x80 && s.ctrl>=0 && !(s.ctrl&7) &&
        fault>=0 && !(fault&0xf0) && pe>=0 && !(pe&0x80);
}

/* ADC TS_BAT is already a ratio in steps of 0.25%. An ADC failure,
 * an invalid reference or a contradictory sample never implies absence. */
static int dc_sample(struct q10_power *q)
{
 int regn=adc(q,11),ts,ibat,temp,vsys,mv;
 if(regn<=0 || regn>980)return -EIO;
 ts=adc(q,6);
 if(ts<0 || ts>400)return -EIO;
 q->ts_raw=ts;
 q->regn_mv=regn*5;
 ibat=adc(q,9);
 temp=adc(q,12);
 vsys=adc(q,3);
 mv=adc(q,1);
 if(ibat<0 || temp<20 || temp>50 || vsys<=0 || vsys>980 || mv<0)
  return -EIO;
 q->vsys_mv=vsys*5;
 q->sink_mv=mv*25;
 q->sampled=0;
 if(!dc_sink(q))return -EAGAIN;
 if(!((mv>=180 && mv<=220) || (q->lab37 && mv>=324 && mv<=396)))
  return -ERANGE;
 /* IBAT LSB >= 28.5 mA, so the 4.19 <=10 mA test is raw zero.
  * Use TS as an independent veto even on P16. */
 if(ts<=256 || ibat>0)return 1;
 return 0;
}

static int dc_official(struct q10_power *q)
{
 /* Matched RT9467, 023.040 and 5.4.238 no-battery transaction.
  * Close the access window even when the block write failed. */
 static const u8 seq[]={0x49,0x32,0xb6,0x27,0x48,0x18,0x03,0xe2};
 int rc,end;
 if(!dc_sink(q))return -EAGAIN;
 rc=i2c_smbus_write_i2c_block_data(q->client,0x70,sizeof(seq),seq);
 if(!rc)rc=i2c_smbus_write_byte_data(q->client,0x21,0xd8);
 end=i2c_smbus_write_byte_data(q->client,0x70,0);
 if(end)q->window_fault=true;
 if(rc || end)return -EIO;
 q->compensated=true;
 return 0;
}

static int dc_normal_limit(struct q10_power *q)
{
 if(!q->overridden)return 0;
 if(cell_field(q,2,0x0c,4) || cell_field(q,3,0xfe,q->saved_limit))
  return -EIO;
 q->overridden=false;
 return 0;
}

static bool dc_dcp(struct q10_power *q)
{
 int v=rd(q,0x13);
 return v>=0 && (v&7)==4;
}

static int dc_margin(struct q10_power *q)
{
 int cc,old,dp,stat,chg;
 if(q->lab37)return 0;
 dp=rd(q,0x13);
 cc=cc_reg(q,8);
 stat=rd(q,0x50);
 chg=rd(q,0x42);
 /* A DCP alone is not a 3A rating. Require the Type-C high-current
  * advertisement. Keep ILIM, OCP and CV protection. Never raise VBUS. */
 if(!q->ready || q->mode!=DIRECT_AUTO || !q->sw ||
    usb_role_switch_get_role(q->sw)!=USB_ROLE_NONE ||
    cc<0 || (cc&0x3e)!=0x30 || dp<0 || (dp&7)!=4 ||
    stat<0 || (stat&0x40) || chg<0 || (chg&0xc0)==0xc0 ||
    q->sink_mv<4750 || q->sink_mv>5500 || !dc_sink(q))
  return dc_normal_limit(q);
 if(!q->overridden){
  old=rd(q,3);
  if(old<0)return -EIO;
  q->saved_limit=old&0xfe;
  q->overridden=true;
 }
 /* 4.19 fixed high input selection, capped at the 3 A CC contract
  * via IAICR rather than unconditionally selecting the 3.25 A code. */
 if(cell_field(q,3,0xfe,(58<<2)|2) || cc_reg(q,8)!=cc ||
    !dc_sink(q) || cell_field(q,2,0x0c,8)){
  dc_normal_limit(q);
  return -EIO;
 }
 return 0;
}

static void dc_drop(struct q10_power *q,int rc)
{
 q->base_ok=false;
 q->presence=rc==1?1:-1;
 q->base_rc=rc;
 if(dc_normal_limit(q))q->base_rc=-EIO;
 if(q->te_changed){
  if(!cell_field(q,2,0x10,q->old_te))q->te_changed=false;
  else q->base_rc=-EIO;
 }
 if(rc==1){
  q->compensated=q->started=false;
  /* A direct board cannot be used as a battery charger. */
  if(cell_field(q,2,1,0))q->base_rc=-EIO;
 }
}

/* Direct boards inherit a live rail from LK. Do not reset a running
 * converter or rewrite undocumented silicon tuning. Verify its functional
 * entry conditions and converge on the reference no-cell state. */
static void dc_update(struct q10_power *q)
{
 int rc,ctrl;
 bool was=q->base_ok;
 if(q->window_fault){
  if(i2c_smbus_write_byte_data(q->client,0x70,0))goto failed;
  q->window_fault=false;
 }
 if(!dc_sink(q)){
  if(q->input.cc==0 || (q->input.pg>=0 && !(q->input.pg&0x80)))
   q->compensated=q->started=false;
  dc_drop(q,-EAGAIN);
  return;
 }
 if(cell_guard(q))goto failed;
 rc=dc_sample(q);
 if(rc)goto reject;
 ctrl=rd(q,2);
 if(ctrl<0 || !(ctrl&2))goto failed;
 if(!was){
  msleep(q->lab37?35:150);
  rc=dc_sample(q);
  if(rc)goto reject;
 }
 if(q->lab37){
  if(q->started && (ctrl&0x1f)!=0x17){
   q->compensated=false;
   q->started=false;
   goto failed;
  }
  if(!q->compensated && dc_official(q))goto failed;
  if(!q->started){
   if(!dc_sink(q) || cell_field(q,2,1,0))goto failed;
   /* Preserve the charge-voltage cap. No battery PE or JEITA override. */
   if(cell_guard(q) || !dc_sink(q) || cell_field(q,2,0x1f,0x17))
    goto failed;
   q->started=true;
   rc=dc_sample(q);
   if(rc)goto reject;
  }
 }else{
  if(!q->te_changed){
   q->old_te=ctrl&0x10;
   q->te_changed=true;
  }
  if(cell_field(q,2,0x10,0) || dc_margin(q))goto failed;
 }
 q->ctrl2=rd(q,2);
 if(q->ctrl2<0 || (q->lab37 ? (q->ctrl2&0x1f)!=0x17 : !!(q->ctrl2&0x10)))
  goto failed;
 q->presence=0;
 q->base_rc=0;
 q->base_ok=true;
 if(!was)dev_info_ratelimited(&q->client->dev,
  "L91 direct base profile=%s ts=%d ctrl2=%02x vsys_mv=%d vbus_mv=%d\n",
  q->lab37?"official54":"margin419",q->ts_raw,q->ctrl2,q->vsys_mv,q->sink_mv);
 return;
failed:
 rc=-EIO;
reject:
 dc_drop(q,rc);
}
