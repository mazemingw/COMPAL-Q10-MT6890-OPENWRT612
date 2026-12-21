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
 int verify;
 u8 saved;
 int ref_te,ref_seen,ibat,vbus,status,gauge;
 unsigned long ref_next,fast_earliest,fast_until,fast_ramp,fast_check;
 bool fast_verified;
 u8 ref_old[5];
 unsigned long until,recheck;
 bool armed,owned,latched,stopping,ref_active;
 const char *reason;
 struct gpio_desc *drvbus;
 int fault_pin,early,old_mask;
 char trip[820];unsigned int trip_count;
 int fault_adc,fault_ctl,fault_stat,fault_reg,fault_irq;
 int out_uv,adc_channel,adc_ctrl,adc_errno,last_ch,last_raw,prior_ch,prior_raw,vbus_polls,lbp_mv;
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
static int role,in_raw,out_raw,reg[256],bad_write,calls,change_at,enables;
static unsigned long jiffies;
static struct q10_power q;
struct gpio_desc {int level;};
static struct gpio_desc pin;
static int stuck_low, lose_role;
static int gpiod_get_value_cansleep(struct gpio_desc *p){return p->level;}
static void gpiod_set_value_cansleep(struct gpio_desc *p,int level){
 assert(p==&pin);
 if(level){
  assert(role==1 && !in_raw && (reg[1]&7)==3 && q.owned && q.armed);
  assert((reg[10]&15)==9 && (reg[5]&0xfc)==100);
  enables++;
 }
 p->level=stuck_low?0:level;
}
static int rd(struct q10_power *q,int r){return reg[r];}
static int update(struct q10_power *q,int r,int mask,int v){
 if (bad_write==r) return -EIO;
 reg[r]=(reg[r]&~mask)|(v&mask);
 if (r==1 && (v&1)) {assert(role==1 && !in_raw && !pin.level && (v&3)==3);if(lose_role)role=2;}
 return 0;
}
static int adc(struct q10_power *q,int ch){
 assert(ch==1);
 if (++calls==change_at) role=2;
 return pin.level?out_raw:in_raw;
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
 q.drvbus=&pin;pin.level=lose_role=stuck_low=0;reg[1]=0x10;
 q.client=&charger;charger.dev.q=&q;
 q.vbat=3960000;q.ntc_mc=26000;q.junction=300;
 reg[0x65]=0xff;reg[13]=2;reg[5]=0x53;reg[10]=0x58;
 jiffies=1;calls=enables=bad_write=change_at=in_raw=0;role=1;out_raw=202;
 assert(otg_store(&charger.dev,NULL,"host",4)==4);
}
static void on(void){
 init();tick();assert(reg[0x65]==0x1f && enables==1 && pin.level && reg[1]==0x13 && reg[5]==0x67 && reg[10]==0x99 && q.lbp_mv==3200 && q.out_uv==5050000);
}
static void off(void){assert(reg[0x65]==0xff && !pin.level && !q.owned && !(reg[1]&1) && reg[5]==0x53 && reg[10]==0x58);}
int main(void){
 char text[1024];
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
   case 6:role=1;break;case 7:q.armed=true;break;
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
 puts("PASS battery/DCP confirmation, 5V/9V exclusion, drop, heat, lease, timeout");
 puts("PASS reference charger, TE, dedicated input, faults, recheck and rollback");
 on();otg_show(&charger.dev,NULL,text);assert(strstr(text,"state=on"));
 role=0;tick();off();role=1;tick();assert(enables==2);role=2;tick();off();
 for(int i=-1;i<=3;i++){if(i==1)continue;init();role=i;tick();off();assert(!enables);}
 for(int i=0;i<14;i++){
  init();switch(i){
   case 0:q.vbat=3500000;break;case 1:q.ntc_mc=41000;break;case 2:q.junction=710;break;
   case 3:reg[0x50]=128;break;case 4:in_raw=200;break;case 5:reg[13]=0;break;
   case 6:q.detecting=1;break;case 7:q.requested=1;break;case 8:q.held=1;break;
   case 9:change_at=2;break;case 10:q.error=-1;break;case 11:reg[1]=2;break;
   case 12:reg[0x51]=128;break;case 13:in_raw=-1;break;
  }
  tick();off();assert(!enables);
 }
 for(int i=0;i<9;i++){
  on();jiffies+=1200;
  switch(i){
   case 0:reg[0x55]=0x80;break;case 1:out_raw=180;break;case 2:out_raw=225;break;
   case 3:q.vbat=3400000;break;case 4:role=-1;break;case 5:reg[1]=0;break;
   case 6:q.ntc_mc=50000;break;case 7:reg[0x50]=16;break;case 8:out_raw=-1;break;
  }
  tick();off();assert(q.latched);role=1;tick();assert(enables==1);
 }
 on();jiffies+=9000;tick();off();
 on();bad_write=1;role=0;tick();assert(q.owned && q.latched);bad_write=0;tick();off();
 on();end_otg(&q);off();assert(otg_store(&charger.dev,NULL,"host",4)==-ESHUTDOWN);
 on();reg[1]=0x10;tick();off();assert(!strcmp(q.reason,"boost-off") && q.fault_irq==0 && q.fault_adc==-9999);
 for(int i=0;i<3;i++){
  on();jiffies+=1200;out_raw=i==0?-110:i==1?189:211;tick();off();
  assert(!strcmp(q.reason,i==0?"adc-error":i==1?"vbus-low":"vbus-high"));
  assert(q.fault_adc==out_raw);
  otg_show(&charger.dev,NULL,text);assert(strstr(text,"output_uv=0\nlatched=1\n"));
 }
 on();reg[0x55]=128;tick();off();assert(!strcmp(q.reason,"boost-overload"));
 on();jiffies+=1200;out_raw=209;tick();assert(q.owned && q.out_uv==5225000);
 jiffies+=1200;out_raw=210;tick();off();assert(!strcmp(q.reason,"vbus-high"));
 role=0;tick();role=1;out_raw=202;tick();otg_show(&charger.dev,NULL,text);
 assert(q.owned && !q.latched && strstr(text,"trip_reason=vbus-high\n") && strstr(text,"trip_sample_uv=5250000\n") && strstr(text,"trip_prev_uv=5225000\n"));
 jiffies+=1200;out_raw=-110;tick();off();otg_show(&charger.dev,NULL,text);
 assert(strstr(text,"trip_count=2\n") && strstr(text,"trip_adc_raw=-110\n") && strstr(text,"trip_sample_uv=-1\n"));
 init();q.vbat=3699999;tick();off();assert(!strcmp(q.reason,"battery-low-start"));
 init();q.vbat=3700000;tick();assert(q.owned);
 jiffies+=1200;q.vbat=3500000;tick();assert(q.owned);
 jiffies+=1200;q.vbat--;tick();off();assert(!strcmp(q.reason,"battery-low-run"));
 init();reg[10]=0xd8;tick();assert(reg[10]==0xd9);role=0;tick();assert(reg[10]==0xd8);
 init();in_raw=-110;tick();off();assert(!strcmp(q.reason,"adc-error"));
 on();reg[0x55]=0x20;tick();off();assert(!strcmp(q.reason,"boost-bat-uv"));
 otg_show(&charger.dev,NULL,text);assert(strstr(text,"trip_early_ctrl=19\n") && strstr(text,"trip_irq=32\n"));
 init();reg[0x65]=0xf3;tick();assert(reg[0x65]==0x13);role=0;tick();assert(reg[0x65]==0xf3 && !q.owned && !pin.level);
 on();reg[0x55]=0x40;tick();off();assert(!strcmp(q.reason,"boost-mid-ov"));
 init();q.drvbus=NULL;tick();off();assert(!enables && !strcmp(q.reason,"gpio-missing"));
 init();pin.level=1;tick();assert(!enables && !strcmp(q.reason,"gpio-not-low"));
 init();stuck_low=1;tick();off();assert(q.latched && !strcmp(q.reason,"gpio-not-high"));
 init();lose_role=1;tick();off();assert(!enables && reg[1]==0x10);
 on();reg[1]=0x11;tick();off();assert(!strcmp(q.reason,"pin-mode-lost"));
 otg_show(&charger.dev,NULL,text);assert(strstr(text,"trip_gpio41=1\ntrip_ctrl=17\n") && strstr(text,"\ngpio41=0\n"));
 on();pin.level=0;tick();off();assert(!strcmp(q.reason,"gpio-not-high"));
 on();role=0;bad_write=1;tick();assert(!pin.level && q.owned);bad_write=0;tick();off();
 on();otg_store(&charger.dev,NULL,"off",3);off();assert(reg[1]==0x10);
 on();jiffies+=1200;out_raw=33;q.prior_ch=12;q.prior_raw=33;tick();off();
 otg_show(&charger.dev,NULL,text);
 assert(strstr(text,"trip_prior_ch=12\ntrip_prior_raw=33\n")&&strstr(text,"trip_sample_uv=825000\n")&&q.latched);
 puts("PASS GPIO41 present/low/high, interlock, pin-mode loss, shutdown, diagnostics");
 puts("PASS 5050mV, 700mA OLP, 5250mV trip, stricter LBP, persisted fault, ADC error and IRQ decoding");
 puts("PASS OTG host, roles, unpowered gate, 14 start vetoes, 9 runtime trips, latch, lease, retry and shutdown");
}
