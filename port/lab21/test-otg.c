/* Userspace fault-injection harness for the same otg.c used by the kernel. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <stdint.h>
typedef uint8_t u8;
struct device { void *q; };
struct i2c_client { struct device dev; void *adapter; const char *name; };
struct work_struct {int v;};
struct delayed_work {struct work_struct work;};
struct device_attribute {int unused;};
struct q10_power {
 struct delayed_work otg,supply;
 bool ref_fault;
 int verify,ibus;
 u8 saved;
 int ref_te,ref_seen,ibat,vbus,status,gauge;
 unsigned long ref_next,fast_earliest,fast_until,fast_ramp,fast_check;
 bool fast_verified,board,board_en,legacy_dp;int low;
 bool limits;
 u8 saved_i[3];
 int target_in,target_bat,now_in,now_bat;
 unsigned long trial_end;
 u8 ref_old[5];
 bool armed,owned,source_seen,disabling,stopping,ref_active;
 const char *reason;
 u8 old_cv,old_limit;
 struct i2c_client *client;
 int sampled,adc_error,error,vbat,ntc_mc,junction,detecting,requested,held,lock;
};
#define HZ 1000
#define time_before(a,b) ((a)<(b))
#define time_after_eq(a,b) ((a)>=(b))
#define msleep(x) (jiffies+=(x))
#define max(a,b) ((a)>(b)?(a):(b))
#define container_of(p,t,f) ((t*)((char*)(p)-offsetof(t,f)))
#define to_delayed_work(w) ((struct delayed_work*)(w))
#define device_is_bound(d) 1
#define put_device(d) ((void)0)
#define dev_get_drvdata(d) ((d)->q)
#define sysfs_emit(buf,...) sprintf(buf,__VA_ARGS__)
#define dev_info_ratelimited(...) ((void)0)
#define dev_info(d,...) printf(__VA_ARGS__)
#define dev_warn(d,...) printf(__VA_ARGS__)
#define sysfs_emit_at(b,n,...) sprintf((b)+(n),__VA_ARGS__)
#define sysfs_streq(a,b) (!strcmp(a,b))
#define DEVICE_ATTR_RW(x) int __attribute__((unused)) attr_##x
#define mutex_lock(p) assert(!(*(p))++)
#define mutex_unlock(p) assert(--(*(p))==0)
#define mod_delayed_work(...) ((void)0)
#define schedule_delayed_work(...) ((void)0)
#define cancel_delayed_work_sync(...) ((void)0)
#define bus_find_device_by_name(a,b,c) (&fake_cc.dev)
#define i2c_verify_client(d) (&fake_cc)
#define i2c_smbus_read_byte_data(a,b) (role<0?-EIO:role<<6)
static struct i2c_client fake_cc={.name="q10-sgm7220"},charger;
static int role,reg[256],bad_write,enables,lose_role,writes;
static unsigned long jiffies;
static struct q10_power q;
static int rd(struct q10_power *q,int r){return reg[r];}
static int update(struct q10_power *q,int r,int mask,int v){
 if (bad_write==r) return -EIO;
 reg[r]=(reg[r]&~mask)|(v&mask);
 writes++;
 if (r==1 && (v&1)) {
  assert(role==1 && (v&3)==1 && q->owned && q->armed && reg[10]==0x5a && reg[5]==0x67);
  enables++; if(lose_role)role=2;
 }
 return 0;
}
static int refresh(struct q10_power *q){return q->error;}
#define scnprintf snprintf
#define ktime_get_boottime_seconds() (jiffies/HZ)
static int ref_restore(struct q10_power *q);
#define POWER_SUPPLY_STATUS_FULL 4
#define POWER_SUPPLY_STATUS_CHARGING 1
#define i2c_smbus_write_byte_data(c,r,v) update(&q[0],r,255,v)
#define dev_warn_ratelimited dev_warn
#define DEVICE_ATTR_WO(x) int __attribute__((unused)) attr_##x
#include "otg.c"
#include "reference.c"
static void tick(void){otg_work(&q.otg.work);}
static void init(void){
 memset(&q,0,sizeof q); memset(reg,0,sizeof reg);
 lose_role=writes=0;reg[1]=0x10;
 q.client=&charger;charger.dev.q=&q;
 q.vbat=3960000;q.ntc_mc=26000;q.junction=300;
 reg[0x65]=0xff;reg[13]=2;reg[5]=0x53;reg[10]=0x58;
 jiffies=1;enables=bad_write=0;role=1;
 assert(otg_store(&charger.dev,NULL,"host",4)==4);
}
static void on(void){
 init();tick();assert(reg[0x65]==0xff && enables==1 && reg[1]==0x11 && reg[5]==0x67 && reg[10]==0x5a && q.owned);
}
static void off(void){assert(reg[0x65]==0xff && !q.owned && !(reg[1]&1) && reg[5]==0x53 && reg[10]==0x58);}
int main(void){
 char text[1024];

 for(int test=0;test<17;test++){
  init();q.armed=false;role=2;reg[0x50]=128;reg[19]=3;reg[2]=7;reg[3]=35;reg[7]=77;
  q.vbus=9100000;q.ibat=500000;q.ibus=550000;q.status=1;
  assert(trial_store(&charger.dev,NULL,"3000 5000",9)<0);
  if(test==1)reg[19]=2;
  if(test==2)q.vbus=5000000;
  if(test==3)q.ibat=0;
  int rc=negotiate_store(&charger.dev,NULL,"adopt",5);
  if(test>=1 && test<=3){assert(rc<0&&!q.limits);continue;}
  assert(rc==5&&!reg[25]&&!q.limits);
  jiffies+=2100;ref_tick(&q);
  if(test==4)bad_write=3;
  rc=negotiate_store(&charger.dev,NULL,"keep",4);
  if(test==4){assert(rc<0);bad_write=0;ref_tick(&q);assert(!q.limits);continue;}
  assert(rc==4 && q.limits && q.now_in==750 && q.now_bat==2000 && (reg[3]&3)==3);
  for(int i=0;i<3;i++){
   jiffies+=2200;ref_tick(&q);assert(negotiate_store(&charger.dev,NULL,"keep",4)==4);
  }
  assert(q.now_in==1500 && (reg[2]&12)==8 && reg[3]==115);
  assert(trial_store(&charger.dev,NULL,"3050 5000",9)<0);
  assert(trial_store(&charger.dev,NULL,"3000 5100",9)<0);
  assert(trial_store(&charger.dev,NULL,"3000 4950",9)<0);
  if(test==5)q.ntc_mc=39500;
  if(test==6)q.low=3600000;
  rc=trial_store(&charger.dev,NULL,"3000 5000",9);
  if(test==5 || test==6){assert(rc<0&&!q.trial_end);continue;}
  assert(rc==9 && q.now_in==1750 && q.now_bat==2200);
  assert(trial_store(&charger.dev,NULL,"3000 5000",9)<0);
  for(int i=0;i<18;i++){
   jiffies+=2100;ref_tick(&q);
   assert(negotiate_store(&charger.dev,NULL,"keep",4)==4);
  }
  assert(q.now_in==3000 && q.now_bat==5000 && reg[7]==197 && reg[3]==235 && reg[13]==2);
  if(test==7)q.junction=660;
  if(test==8)q.ntc_mc=39000;
  if(test==9)q.vbus=8350000;
  if(test==10)assert(trial_store(&charger.dev,NULL,"stop",4)==4);
  if(test==11)role=1;
  if(test==12)reg[0x50]|=64;
  if(test==13)q.adc_error=1;
  if(test==14)q.ibus=3250000;
  if(test==15)jiffies+=11000;
  if(test==16)reg[7]=77;
  if(!test)while(q.trial_end && time_before(jiffies,q.trial_end)){
   jiffies+=2100;ref_tick(&q);assert(negotiate_store(&charger.dev,NULL,"keep",4)==4);
  }
  jiffies+=2100;ref_tick(&q);
  assert(!q.trial_end && reg[7]==77);
  if(test>=11)assert(!q.limits && !q.requested);
  else assert(q.limits && q.now_in==1500 && q.now_bat==2000);
  ref_exit(&q);assert(!q.limits && reg[3]==35 && (reg[2]&12)==4);
 }
 puts("PASS 17 current scenarios: 9V adoption, 0.75-3A IAICR, 2-5A ICHG, rollback, ILIM, expiry and faults");
 for(int i=0;i<12;i++){
  init();q.armed=false;role=2;q.vbus=5000000;reg[0x50]=128;reg[0x13]=4;reg[2]=0x0f;
  reg[3]=0x31;reg[12]=2;reg[18]=0x80;q.ibat=i?50000:0;
  if(i==2)reg[0x13]=2;
  if(i==3)reg[0x13]=5;
  if(i==4)q.vbus=9000000;
  if(i==5)q.adc_error=1;
  if(i==6)q.junction=800;
  if(i==7)role=1;
  if(i==8)reg[0x51]=16;
  if(i==9)q.held=1;
  if(i==10)bad_write=13;
  if(i==11){
   reg[0x13]=0;
   assert(recheck_store(&charger.dev,NULL,"detect",6)==-EAGAIN);
   assert(reg[18]==128);
  }
  ref_work(&q.supply.work);ref_work(&q.supply.work);
  if(i<2||i==9){
   assert(q.ref_active && reg[2]==(i?19:3) && reg[3]==0x30 && reg[13]==6 && reg[12]==130 && reg[18]==0);
   jiffies+=3100;q.ibat=50000;ref_tick(&q);assert(reg[2]==19);
   role=0;ref_tick(&q);
  }
  bad_write=0;ref_exit(&q);assert(!q.ref_active && reg[2]==15 && reg[3]==49 && reg[13]==2 && reg[12]==2 && reg[18]==128);
 }
 for(int i=0;i<14;i++){
  init();q.armed=false;role=2;q.vbus=5000000;reg[0x50]=128;reg[0x13]=4;reg[2]=15;
  reg[3]=49;reg[12]=2;reg[18]=128;q.ibat=500000;q.status=1;
  ref_tick(&q);ref_tick(&q);assert(q.ref_active);
  switch(i){
   case 1:q.ibat=0;break;case 2:q.held=1;break;case 3:q.status=4;break;
   case 4:q.adc_error=1;break;case 5:q.ntc_mc=45000;break;
   case 6:role=1;break;case 7:q.owned=true;break;
  }
  int rc=negotiate_store(&charger.dev,NULL,"detect",6);
  if(i>=1 && i<=7){assert(rc<0 && !reg[25]);continue;}
  assert(rc==6 && !q.ref_active && reg[3]==49 && reg[13]==2 && q.detecting);
  assert(negotiate_store(&charger.dev,NULL,"request9",8)<0);
  jiffies+=3000;
  if(i==8)q.ibat=0;
  if(i==9)reg[19]=2;
  rc=negotiate_store(&charger.dev,NULL,"request9",8);
  if(i==8||i==9){assert(rc<0&&!reg[25]);continue;}
  assert(rc==8 && reg[25]==0xc7 && (reg[2]&16) && q.requested && !q.fast_verified);
  jiffies+=2100;q.vbus=i==10?5000000:9000000;ref_tick(&q);
  if(i==10){jiffies+=5000;ref_tick(&q);assert(!q.requested);continue;}
  assert(q.fast_verified && !q.ref_active && negotiate_store(&charger.dev,NULL,"keep",4)==4);
  if(i==11)q.ibat=0;else if(i==12)q.ntc_mc=43000;else if(i==13)role=0;else jiffies+=12000;
  jiffies+=2200;ref_tick(&q);
  assert(!q.fast_verified && !q.requested && !q.detecting);
 }
 for(int i=0;i<11;i++){
  init(); role=2;q.vbus=5000000;reg[0x50]=128;reg[0x13]=3;reg[2]=15;
  reg[3]=49;reg[12]=2;reg[18]=128;q.ibat=0;q.status=3;
  if(i==1)q.gauge=1;
  if(i==2)q.ibat=50000;
  if(i==3)q.status=4;
  if(i==4)q.low=3710000;
  if(i==5)q.junction=710;
  if(i==6)reg[0x13]=2;
  if(i==7)reg[0x13]=5;
  if(i==8)role=1;
  if(i==9)q.owned=true;
  if(i==10){q.status=1;q.ibat=1200000;}
  int rc=negotiate_store(&charger.dev,NULL,i==10?"detect":"board-detect",6);
  if(i>0 && i<10){assert(rc<0 && !q.board && !reg[25]);continue;}
  assert(rc==6 && (i==10 || (q.board && !(reg[2]&1))));
  jiffies+=3000;
  assert(negotiate_store(&charger.dev,NULL,"request9",8)==8);
  assert(reg[25]==0xc7 && reg[0x13]==3 && !q.legacy_dp);
  jiffies+=2000;q.vbus=9000000;ref_tick(&q);assert(q.fast_verified);
  role=1;ref_tick(&q);assert(!q.fast_verified && !q.board && !q.requested && (reg[2]&1));
 }
 puts("PASS PE2 nonstandard, host sink, board isolation, release and rejection");
 puts("PASS battery/DCP confirmation, 5V/9V exclusion, drop, heat, lease, timeout");
 puts("PASS reference charger, TE, dedicated input, faults, recheck and rollback");
 on();otg_show(&charger.dev,NULL,text);assert(strstr(text,"state=on"));
 role=0;tick();off();role=1;tick();assert(enables==2);role=2;tick();off();
 for(int i=-1;i<=3;i++){if(i==1)continue;init();role=i;tick();off();assert(!enables);}
 init();reg[0x50]=128;tick();off();assert(!enables);
 init();q.requested=true;tick();off();assert(!enables);
 init();lose_role=1;tick();off();
 on();int original=writes;
 q.adc_error=1;q.error=-ETIMEDOUT;q.vbat=3600000;
 for(int i=0;i<45000;i++){
  jiffies+=80;tick();
  if(i%25==0)assert(otg_store(&charger.dev,NULL,"host",4)==4);
 }
 assert(q.owned && writes==original && enables==1);
 role=-1;tick();role=1;tick();assert(q.owned && writes==original);
 reg[1]=0x10;tick();otg_show(&charger.dev,NULL,text);
 assert(strstr(text,"state=boost-off") && !strstr(text,"output_uv="));
 assert(writes==original && enables==1);
 role=0;tick();off();role=1;tick();assert(enables==2);
 assert(otg_store(&charger.dev,NULL,"off",3)==3);off();
 on();bad_write=1;role=0;tick();assert(q.owned && q.disabling);bad_write=0;tick();off();
 on();end_otg(&q);off();assert(otg_store(&charger.dev,NULL,"host",4)==-ESHUTDOWN);
 for(int i=0;i<3;i++){
  init();bad_write=i==0?1:i==1?5:10;tick();bad_write=0;tick();tick();assert(!enables);off();
 }
 puts("PASS SGM7220 roles, software OTG, 0x5a, no ADC/lease, no re-arm, rollback");
 return 0;
}
