/* SPDX-License-Identifier: GPL-2.0-only */
/* Only the Lab37 battery-free DT. Before MTU3 late_initcall this
 * driver is the sole Linux DPDM owner. Never infer a DCP from TS. */
static bool input_live(struct q10_power *q)
{
 struct direct_sample s=sample_port(q);
 int f=rd(q,0x51), pe=rd(q,0x19);
 q->input=s;
 if(!q->lab37 || !q->base_ok || q->stopped || q->cv_fault || q->mode!=DIRECT_AUTO ||
    s.cc!=2 || s.id!=0 || s.pg<0 || (s.pg&0x90)!=0x80 ||
    s.ctrl<0 || (s.ctrl&7) || f<0 || (f&0xf0) || pe<0 || (pe&0x80))
  return false;
 if(q->sw)return usb_role_switch_get_role(q->sw)==USB_ROLE_NONE;
 return q->probing && !q10_mtu3_ready();
}

static int release_dpdm(struct q10_power *q)
{
 q->verified=false;
 if(!q->lab37)return 0;
 if(q->requested){
  if(cell_field(q,0x13,0xe0,0x80))return -EIO;
  q->requested=false;
 }
 if(q->detecting){
  if(cell_field(q,0x12,0x80,q->saved))return -EIO;
  q->detecting=false;
 }
 return 0;
}

static bool power_only(struct q10_power *q)
{
 int ctrl=rd(q,2), st=rd(q,0x42), dp=rd(q,0x13);
 /* With CHG_EN inherited, CHG_STAT=1 alone is not a current sample.
  * Reject full/fault states and require zero measured IBAT separately. */
 return ctrl>=0 && (ctrl&2) && st>=0 && !(st&0x80) &&
        dp>=0 && (dp&7)==4 && input_live(q);
}

static int supply_mv(struct q10_power *q)
{
 int raw=adc(q,1);
 q->sink_mv=raw<0?-1:raw*25;
 return q->sink_mv;
}

/* On failure, don't assign USB data roles until the lines have been
 * released and VBUS has actually returned to the 5 V range. */
static bool sink_exit(struct q10_power *q,const char *why)
{
 q->reason=why;
 q->done=true;
 q->sampled=0;
 if(release_dpdm(q))return true;
 return false;
}

static bool confirm_supply(struct q10_power *q)
{
 int temp=adc(q,12);
 return temp>=20 && temp<=50 && adc(q,9)==0 && power_only(q);
}

/* One attempt per physical connection. No PE, charge enable, AICR,
 * charging current or voltage writes. All waits have a finite budget. */
static void start_supply(struct q10_power *q)
{
 int r,dp,mv,i,good=0;
 unsigned long until=jiffies+5*HZ;
 if(!q->lab37)return;
 q->done=true;
 q->reason="input-check";
 mv=supply_mv(q);
 if(mv<4500 || (mv>5500 && mv<8100) || mv>9900 || !input_live(q))
  goto failed;
 if(mv<=5500){
  r=rd(q,0x12);
  if(r<0)goto failed;
  q->saved=r&0x80;
  q->detecting=true;
  /* As in restart_detection(), explicitly drive neutral even if the
   * field already reads neutral. Then give BC1.2 2 s to settle. */
  dp=rd(q,0x13);
  if(dp<0 || !input_live(q) ||
     i2c_smbus_write_byte_data(q->client,0x13,(dp&0x1f)|0x80)<0 ||
     cell_field(q,0x12,0x80,0))goto failed;
  msleep(20);
  if(!input_live(q) || cell_field(q,0x12,0x80,0x80))goto failed;
  q->reason="bc12";
  for(i=0;i<22;i++){
   msleep(100);
   dp=rd(q,0x13);
   if(dp<0 || !input_live(q) || time_after_eq(jiffies,until))goto failed;
   dp&=7;
   if(dp==2 || dp==5)goto failed;
   if(dp==4 && i>=19)break;
  }
  if(i==22){
   /* One fresh classification after MTU3 registration for unsettled
    * early results. Never request voltage on an ambiguous source. */
   if(q->probing && !q->sw && (dp==0 || dp==1 || dp==3)){
    if(!sink_exit(q,"bc12-deferred"))q->done=false;
    return;
   }
   goto failed;
  }
 }
 q->reason="not-dcp";
 dp=rd(q,0x13);
 if(dp<0 || (dp&7)!=4 || !confirm_supply(q))goto failed;
 mv=supply_mv(q);
 if(!power_only(q) || time_after_eq(jiffies,until))goto failed;
 if(mv>=4500 && mv<=5500){
  q->requested=true;
  if(cell_field(q,0x13,0xe0,0x20))goto failed;
  dev_info(&q->client->dev,"L91 direct request9 mv=%d probe=%d\n",mv,q->probing);
 }else if(mv>=8100 && mv<=9900){
  /* Adopt only a live, latched request. Never pulse a high rail. */
  if((dp&0xe0)!=0x20)goto failed;
  q->requested=true;
 }else goto failed;
 q->reason="verify-vbus";
 for(i=0;i<12 && time_before(jiffies,until);i++){
  msleep(120);
  mv=supply_mv(q);
  if(mv<4300 || mv>9900 || !power_only(q))goto failed;
  good=mv>=8100?good+1:0;
  if(good==2){
   if(!confirm_supply(q))goto failed;
   q->verified=true;
   q->reason="verified-9v";
   q->sampled=0;
   dev_info(&q->client->dev,"L91 direct verified mv=%d probe=%d\n",mv,q->probing);
   return;
  }
 }
failed:
 sink_exit(q,q->reason);
 dev_info_ratelimited(&q->client->dev,"L91 direct fallback reason=%s mv=%d source=%d\n",
                     q->reason,q->sink_mv,rd(q,0x13));
}

/* Synchronous inside I2C probe, before power_supply registration, /init,
 * UCI or modem. No dependency on a late USB role switch to start. */
static void probe_supply_only(struct q10_power *q)
{
 int i;
 if(!q->lab37)return;
 q->probing=true;
 dev_info(&q->client->dev,"L91 direct probe lab37=%d\n",q->lab37);
 for(i=0;i<8;i++){
  if(input_live(q)){start_supply(q);break;}
  if(q->input.cc==1 || q->input.id==1 || q10_mtu3_ready())break;
  msleep(40);
 }
 q->probing=false;
 dev_info(&q->client->dev,"L91 direct probe end cc=%d id=%d reason=%s mv=%d\n",
          q->input.cc,q->input.id,q->reason,q->sink_mv);
}

/* Return true while DPDM is reserved, or data cannot be admitted. */
static bool own_supply(struct q10_power *q)
{
 struct direct_sample s;
 int mv;
 if(!q->lab37)return false;
 s=sample_port(q);
 q->input=s;
 if(s.cc==0 || (s.pg>=0 && !(s.pg&0x80))){
  if(sink_exit(q,"detached"))return true;
  q->done=false;
  return false;
 }
 if(!q->base_ok && (q->requested || q->detecting || q->verified))
  return sink_exit(q,"base-lost");
 if(q->verified){
  mv=supply_mv(q);
  if(mv>=8100 && mv<=9900 && confirm_supply(q))return true;
  if(sink_exit(q,"lost-9v"))return true;
 }
 if((q->requested || q->detecting) && release_dpdm(q))return true;
 if(!q->done && input_live(q)){
  start_supply(q);
  if(q->verified || q->requested || q->detecting)return true;
 }
 if(s.cc==2 && s.id==0 && q->mode==DIRECT_AUTO){
  int dp=rd(q,0x13);
  if(dp>=0 && (dp&7)==4)return true;
 }
 if(s.cc==2 && s.id==0 && (q->mode==DIRECT_AUTO || q->mode==DIRECT_DEVICE)){
  if(s.pg<0 || (s.pg&0x90)!=0x80 ||
     s.ctrl<0 || (s.ctrl&7)){
   q->reason="input-range";
   return true;
  }
 }
 return false;
}
