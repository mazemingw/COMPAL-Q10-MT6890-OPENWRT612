/* Q10 P20 Lab44. Run only with the port lock. Source=3 is never
 * automatically promoted to a DCP. A manual PE-only retry is separate. */
static bool source_ok(int dp)
{
 return dp>=0 && ((dp&7)==3 || (dp&7)==4);
}
static bool fast_input(struct q10_power *q)
{
 int m=rd(q,1),pg=rd(q,0x50),f=rd(q,0x51);
 return !q->stopping && !q->suspended && !q->owned && !q->disabling &&
  q->sw && !q->usb_role && usb_role_switch_get_role(q->sw)==USB_ROLE_NONE &&
  !q->id_host && get_id(q)==0 && cc_source(q)==2 && m>=0 && !(m&7) &&
  pg>=0 && (pg&0x90)==0x80 && f>=0 && !(f&0xf0);
}
/* Keep the same interlocks for requests, current changes and monitoring.
 * Use one decision for both authorization and the first failed condition. */
static const char *battery_block(struct q10_power *q)
{
 if(q->presence!=1)return "battery-presence";
 if(q->error || q->adc_error)return "adc-error";
 if(q->held || q->verify)return "charge-policy";
 if(q->status!=POWER_SUPPLY_STATUS_CHARGING)return "not-charging";
 if(q->ibat<=10000)return "low-ibat";
 if(q->vbat<3300000 || q->vbat>4250000)return "battery-voltage";
 if(q->ntc_mc<10000 || q->ntc_mc>40000)return "battery-temp";
 if(q->junction<0 || q->junction>700)return "junction-temp";
 return NULL;
}
static bool fast_battery(struct q10_power *q)
{
 return !battery_block(q);
}
static void throttle(struct q10_power *q,const char *reason,int err);
#include "limits.c"

static int safe_limit(struct q10_power *q)
{
 int e=0;
 q->trial_end=0;
 q->auto_limit=false;
 if(!q->limits)return 0;
 e|=checked(q,7,0xfc,min_t(int,q->saved_i[2]&0xfc,0x4c));
 e|=checked(q,3,0xfe,0x22);
 e|=checked(q,2,0x0c,8);
 if(!e){
  q->target_in=q->now_in=500;
  q->target_bat=q->now_bat=min(2000,charge_ma(q->saved_i[2]));
 }
 return e;
}

static void throttle(struct q10_power *q,const char *reason,int err)
{
 if(!q->paused){
  q->recover_detect=0;q->bc_wait=0;q->drop=reason;q->last_errno=err;q->drop_count++;
  log_step(q,reason,err);
 }
 if(!q->paused || q->limit_fault)q->limit_fault=safe_limit(q);
 q->fast_verified=false;
 q->paused=true;
 q->good=0;
 phase(q,RECOVER,1000);
}

static int release_dpdm(struct q10_power *q)
{
 int err=0;
 q->fast_verified=false;
 q->trial_end=0;
 if(q->limits && limit_restore(q))err=-EIO;
 if(q->legacy_dp && update(q,0x13,0xe0,0x80))err=-EIO;
 if(q->detecting && checked(q,0x12,0x80,0x80))err=-EIO;
 if(err)return err;
 q->requested=q->legacy_dp=q->detecting=q->paused=false;
 q->board=q->auto_limit=q->ref_active=false;
 return 0;
}

/* Always perform BC1.2 with an acknowledged, quiescent controller. */
static int restart_detection(struct q10_power *q)
{
 int rc;
 if(!fast_input(q))return -EAGAIN;
 q->detecting=true;
 rc=update(q,0x13,0xe0,0x80);
 if(!rc)rc=checked(q,0x12,0x80,0);
 if(rc)return rc;
 msleep(20);
 rc=checked(q,0x12,0x80,0x80);
 if(!rc){q->bc_wait=0;phase(q,CLASSIFY,2000);}
 return rc;
}

static int request_fast(struct q10_power *q)
{
 int rc,dp,c2,pe;
 if(!fast_input(q) || q->error || q->adc_error || q->junction<0 ||
    q->junction>700 || q->vbus<4500000 || q->vbus>5500000)return -EAGAIN;
 dp=rd(q,0x13);
 if(!source_ok(dp) || (dp&7)!=q->raw || (q->raw==3 && !q->manual))
  return -EAGAIN;
 q->board=q->presence==0 && q->bare_init;
 if(q->board){
  if(q->raw!=4 || q->junction>600)return -EAGAIN;
 }else if(!fast_battery(q))return -EAGAIN;
 c2=rd(q,2);pe=rd(q,0x19);
 if(c2<0 || pe<0 || (pe&0x80) || (c2&3)!=3)return -EAGAIN;
 if(checked(q,2,0x1c,0x14) || !fast_input(q))return -EIO;
 q->requested=true;
 q->tries++;
 /* Reference skips PE pulses without a battery. Both DCP paths use
  * the vendor DPDM signalling field. Never infer success from writes. */
 if(!q->board){
  rc=i2c_smbus_write_byte_data(q->client,0x19,0xc7);
  if(rc)return rc;
 }
 if(q->raw==4){
  q->legacy_dp=true;
  rc=update(q,0x13,0xe0,0x20);
  if(rc)return rc;
 }
 if(!q->request_ms)q->request_ms=boot_ms();
 q->good=0;q->bc_wait=0;
 phase(q,VERIFY,1000);
 return 0;
}

static const char *session_block(struct q10_power *q)
{
 int dp=rd(q,0x13);
 if(!fast_input(q))return "input-state";
 if(dp<0)return "bc12-read";
 if((dp&7)!=q->raw || !source_ok(dp))return "bc12-changed";
 if(q->adc_error || q->error)return "adc-error";
 if(q->vbus<8100000)return "vbus-low";
 if(q->vbus>9900000)return "vbus-high";
 if(q->board){
  if(q->presence!=0 || !q->bare_init)return "board-state";
  return (q->junction<0 || q->junction>600)?"junction-temp":NULL;
 }
 return battery_block(q);
}

static void monitor_fast(struct q10_power *q)
{
 int rc;
 const char *blocked;
 if(q->limit_fault){
  q->limit_fault=safe_limit(q);
  if(q->limit_fault){phase(q,RECOVER,500);return;}
 }
 if(q->phase==VERIFY && q->vbus>=4500000 && q->vbus<8100000 && ++q->bc_wait<6){
  phase(q,VERIFY,1000);
  return;
 }
 /* Lost classification on the same cable: restore BC1.2 once,
  * keep the conservative cap and do not re-pulse a high rail. */
 if(q->phase==RECOVER && (q->raw==4 || (q->raw==3 && q->manual)) && q->vbus>=8100000 && q->vbus<=9900000 &&
    q->recover_detect==0 && fast_input(q)){
  int dp=rd(q,0x13),ctrl=rd(q,0x12);
  if(dp>=0 && ctrl>=0 && ((dp&7)==6 || !(ctrl&0x80))){
   q->recover_detect++;
   rc=checked(q,0x12,0x80,0);
   msleep(20);
   if(checked(q,0x12,0x80,0x80))rc=-EIO;
   log_step(q,"bc12-recover",rc);
   q->good=0;phase(q,RECOVER,2000);return;
  }
 }
 blocked=session_block(q);
 if(blocked){
  if(q->phase==RECOVER){
   if(q->vbus<8100000 || ++q->bc_wait>=8){
    if(release_dpdm(q)){q->limit_fault=-EIO;phase(q,RECOVER,500);return;}
    phase(q,q->tries<3 && q->vbus<=5500000?PREPARE:WAIT,5000);
   }else{q->good=0;phase(q,RECOVER,1000);}
  }else throttle(q,blocked,-EAGAIN);
  return;
 }
 if(q->phase!=TRACK){
  if(++q->good<2){phase(q,q->phase,1000);return;}
  if(!q->board){
   if(!q->limits)rc=limit_begin(q);
   else rc=limit_default(q);
   if(rc){throttle(q,"limits-start",rc);return;}
  }
  q->paused=false;q->fast_verified=true;phase(q,TRACK,1000);
  return;
 }
 if(q->limits && (rc=limit_tick(q))<0){throttle(q,"limit-guard",rc);return;}
 phase(q,TRACK,q->trial_end?1000:2000);
}
