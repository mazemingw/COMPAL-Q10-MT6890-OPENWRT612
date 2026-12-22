/* Host-only test. Include the shipping worker; mock USB, I2C, clock and ADC. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <sys/types.h>
#include <stdlib.h>
typedef uint8_t u8;
typedef int atomic_t;
struct work_struct {int v;};
struct delayed_work {struct work_struct work;};
struct extcon_dev {int host;};
struct notifier_block {int x;};
struct usb_role_switch {int role;};
struct power_supply {void *q;};
struct device { void *q; };
struct i2c_client { struct device dev; void *adapter; const char *name; };
struct mutex { int count; };
struct device_attribute {int unused;};
enum {USB_ROLE_NONE,USB_ROLE_HOST,USB_ROLE_DEVICE,POWER_SUPPLY_STATUS_CHARGING};
#define power_supply_get_drvdata(d) ((d)->q)
#define atomic_xchg(p,v) __atomic_exchange_n(p,v,__ATOMIC_SEQ_CST)
#define atomic_inc(p) (++*(p))
#define READ_ONCE(a) (a)
#define WRITE_ONCE(a,b) ((a)=(b))
#define NOTIFY_OK 1
#define HZ 1000
#define msecs_to_jiffies(x) (x)
#define time_before(a,b) ((a)<(b))
#define time_after_eq(a,b) ((a)>=(b))
#define msleep(x) (jiffies+=(x))
#define max(a,b) ((a)>(b)?(a):(b))
#define min(a,b) ((a)<(b)?(a):(b))
#define min_t(t,a,b) min(a,b)
#define clamp(a,b,c) max(b,min(a,c))
#define container_of(p,t,f) ((t*)((char*)(p)-offsetof(t,f)))
#define to_delayed_work(w) ((struct delayed_work*)(w))
#define device_is_bound(d) 1
#define put_device(d) ((void)0)
#define dev_get_drvdata(d) ((d)->q)
#define sysfs_emit(buf,...) sprintf(buf,__VA_ARGS__)
#define dev_info_ratelimited(...) ((void)0)
#define sysfs_emit_at(b,n,...) sprintf((b)+(n),__VA_ARGS__)
#define sysfs_streq(a,b) (!strcmp(a,b))
#define DEVICE_ATTR_RO(x) int attr_##x
#define DEVICE_ATTR_WO(x) int attr_##x
#define mutex_trylock(p) ((p)->count?0:++(p)->count)
#define mutex_lock(p) assert(!((p)->count)++)
#define mutex_unlock(p) assert(--((p)->count)==0)
#define mod_delayed_work(...) ((void)0)
#define schedule_delayed_work(...) ((void)0)
#define cancel_delayed_work_sync(...) ((void)0)
#define ARRAY_SIZE(a) (sizeof(a)/sizeof(a[0]))
#define scnprintf snprintf
#define atomic_read(p) (*(p))
#define ktime_to_ms(x) (x)
#define ktime_get_boottime() jiffies
#define ktime_get_boottime_seconds() (jiffies/1000)
#define extcon_get_state(d,k) ((d)->host)
#define of_find_node_by_path(a) ((void*)1)
#define of_node_put(a) ((void)0)
#define usb_role_switch_find_by_fwnode(f) (&sw)
#define usb_role_switch_get_role(s) ((s)->role)
#define usb_role_switch_put(s) ((void)0)
#define bus_find_device_by_name(a,b,c) (&fake_cc.dev)
#define i2c_verify_client(d) (&fake_cc)
#define usb_role_string(i) ((i)==1?"host":(i)==2?"device":"none")
#define i2c_smbus_read_byte_data(a,b) (test_cc())
#include "test-struct.h"
static struct i2c_client charger,fake_cc={.name="q10-sgm7220"};
static struct usb_role_switch sw;
static struct extcon_dev id;
static unsigned long jiffies;
static bool fast=true;
static int controller,ts1;
#define q10_mtu3_ready() (controller)
static int mode,cc,reg[256],fail,fail_ack,pulses,detected,bare_ops,write_fail;
static struct q10_power q;
static int adc(struct q10_power *q,int ch){return ch==11?q->regn:ts1;}
static int bad_cv_read;
static int rd(struct q10_power *q,int r){return bad_cv_read && r==4 ? -EIO : reg[r];}
static int refresh(struct q10_power *q){q->sampled=jiffies;q->error=fail;return fail;}
static int usb_role_switch_set_role(struct usb_role_switch *s,int r){
 if(fail_ack)return -EIO;
 if(r==1)assert(id.host && cc==1 && !(reg[0x50]&128));
 if(r==2)assert(cc==2 && !id.host && !(reg[1]&1));
 s->role=r;
 return 0;
}
static int i2c_smbus_write_byte_data(struct i2c_client *d,int r,int v){
 if(write_fail==r){write_fail=0;return -EIO;}
 if(r==0x19){assert(cc==2 && !sw.role && !id.host && !q.owned);pulses++;}
 if(r==1 && (v&1))assert(cc==1 && id.host && sw.role==1 && !q.requested);
 if(r==0x21){assert(q.ts_raw>256 && v==0xd8);bare_ops++;}
 if(r==0x12 && (v&128) && !(reg[r]&128))detected++;
 reg[r]=v;
 return 0;
}
static int i2c_smbus_write_i2c_block_data(struct i2c_client *c,int r,int n,const u8 *v){
 assert(n==8 && r==0x70 && !q.gauge && !q.owned);return 0;
}
static int test_cc(void){return cc<<6;}
static int port_host(struct q10_power *);
#define dev_err(...) ((void)0)
#define dev_err_ratelimited(...) ((void)0)
#include "cell50e.h"
#include "charge.c"
#include "otg.c"
#include "reference.c"
static void tick(void){ref_work(&q.supply.work);jiffies+=150;}
static void run(int n){while(n--)tick();}
static void init(int raw){
 memset(&q,0,sizeof(q));memset(reg,0,sizeof(reg));memset(&sw,0,sizeof(sw));
 mode=fail=fail_ack=pulses=detected=bare_ops=write_fail=0;
 cc=2;reg[4]=0x3c;reg[0x50]=128;reg[0x13]=raw;reg[0x12]=0xd0;reg[2]=0x17;reg[7]=0x4c;
 reg[3]=0x22;id.host=0;q.edev=&id;q.client=&charger;charger.dev.q=&q;
 controller=1;ts1=320;q.ready=true;q.presence=q.observed=q.raw=-1;q.phase_name="startup";q.drop="none";
 q.status=POWER_SUPPLY_STATUS_CHARGING;q.ts_raw=184;q.regn=900;
 q.vbat=3900000;q.ibat=1900000;q.ibus=1250000;q.ntc_mc=26000;q.junction=330;
 q.vbus=5050000;jiffies=1;
}
static void track(void){
 init(4);run(20);assert(q.phase==VERIFY && pulses==1 && q.requested);
 q.vbus=9075000;run(18);assert(q.fast_verified && q.auto_limit && q.phase==TRACK);
}
int main(void){
 char buf[4096];
 init(4);q.role_changing=true;
 assert(port_show(&charger.dev,NULL,buf)>0 && strstr(buf,"phase=busy"));
 assert(otg_show(&charger.dev,NULL,buf)>0 && strstr(buf,"state=busy"));
 init(4);cc=1;id.host=1;reg[0x50]=0;fail_ack=1;run(10);
 assert(!q.owned && q.phase==WAIT && !q.role_changing && (reg[0x12]&128));
 init(4);q.ts_raw=320;id.host=1;assert(probe_supply(&q)<0 && !bare_ops);
 init(4);q.ts_raw=320;q.regn=-1;assert(probe_supply(&q)<0 && !bare_ops);
 init(4);q.ts_raw=320;q.gauge=&charger;assert(probe_supply(&q)<0 && !bare_ops);
 init(4);q.ts_raw=320;fail=-EIO;assert(probe_supply(&q)<0 && !bare_ops);
 init(4);q.ts_raw=320;reg[1]=1;assert(probe_supply(&q)<0 && !bare_ops);
 init(4);q.ts_raw=320;q.junction=650;assert(probe_supply(&q)<0 && !bare_ops);
 init(4);ts1=185;assert(!probe_supply(&q) && q.presence==1 && !bare_ops);
 init(4);assert(!probe_supply(&q) && q.presence==1 && !bare_ops);
 init(4);q.ready=false;q.early=true;controller=0;q.ts_raw=320;q.ibat=0;
 assert(!probe_supply(&q) && q.bare_init && bare_ops==1 && !q.sw && !detected);
 run(12);
 assert(q.bare_init && !q.requested && !detected && !q.sw);
 controller=1;run(20);assert(bare_ops==1 && q.controller_ms && q.bare_ms);
 assert(!q.ready && q.requested && !pulses && q.request_ms>q.bc12_ms && !q.fast_verified);
 q.vbus=9075000;while(!q.good && jiffies<12000)tick();
 assert(q.good==1 && !q.fast_verified);
 port_show(&charger.dev,NULL,buf);assert(strstr(buf,"supply_ok=0"));
 run(10);assert(q.fast_verified && q.verified_ms>q.request_ms);
 assert(negotiate_store(&charger.dev,NULL,"ready 0 1",9)==9);run(8);
 assert(q.ready && q.tries==1 && detected==1);
 port_show(&charger.dev,NULL,buf);assert(strstr(buf,"supply_ok=1"));
 jiffies+=5100;port_show(&charger.dev,NULL,buf);assert(strstr(buf,"supply_ok=0"));
 init(2);q.ready=false;q.early=true;run(30);assert(!sw.role && !pulses && !q.owned);
 assert(negotiate_store(&charger.dev,NULL,"ready 1 1",9)==9);run(6);assert(sw.role==2);
 init(4);q.ready=false;q.early=true;cc=1;id.host=1;reg[0x50]=0;run(30);
 assert(!q.owned && !sw.role);assert(negotiate_store(&charger.dev,NULL,"ready 0 1",9)==9);
 run(8);assert(q.owned && sw.role==1);
 init(4);q.ready=false;assert(negotiate_store(&charger.dev,NULL,"ready 0 0",9)==9);
 run(40);assert(!q.requested && !pulses);fast=true;
 init(4);q.ready=false;q.early=true;run(6);assert(detected);
 assert(negotiate_store(&charger.dev,NULL,"defer",5)==5);
 run(30);assert(!q.requested && !pulses && !q.early);
 puts("Lab44 early sink and handoff passed");
 init(4);fail_ack=1;run(60);assert(!pulses && !detected && q.phase==WAIT);
 init(2);run(40);assert(sw.role==2 && !pulses && !q.owned);
 cc=1;id.host=1;reg[0x50]=0;run(10);
 assert(sw.role==1 && q.owned && (reg[1]&1));
 cc=2;id.host=0;reg[0x50]=128;reg[0x13]=5;run(30);
 assert(!q.owned && sw.role==2 && !pulses);
 init(4);cc=1;run(15);assert(!q.owned && !sw.role);
 init(4);cc=1;id.host=1;run(15);assert(!q.owned && !sw.role);
 init(4);cc=1;id.host=1;mode=1;reg[0x50]=0;run(15);assert(!q.owned && !sw.role);
 init(3);run(80);assert(!pulses && detected==4 && q.phase==WAIT);
 assert(negotiate_store(&charger.dev,NULL,"retry",5)==5);run(64);assert(pulses==1);
 q.vbus=9075000;q.ibus=490000;run(24);assert(q.fast_verified);
 reg[0x13]=6;reg[0x12]&=127;run(26);
 assert(q.recover_detect==1 && (reg[0x12]&128) && q.paused && q.now_in==500);
 reg[0x13]=3;run(36);assert(q.fast_verified && pulses==1 && !q.trial_end && !q.paused);
 init(6);run(12);reg[0x13]=4;run(8);assert(pulses==1);
 init(6);run(80);assert(!pulses && q.phase==WAIT);
 init(4);q.ts_raw=257;q.ibat=0;run(30);assert(bare_ops==1 && !pulses && q.bare_init && q.board && (reg[2]&0x1f)==0x17);
 q.vbus=9000000;run(20);assert(q.fast_verified && !q.limits && !pulses);
 init(4);q.ts_raw=256;run(5);assert(q.presence==1 && !bare_ops);
 init(4);q.ts_raw=300;q.gauge=&charger;run(60);assert(!bare_ops && !pulses);
 init(4);q.ts_raw=300;fail=-ENXIO;run(60);assert(!bare_ops && !pulses);
 init(4);q.held=true;run(80);assert(!pulses);
 track();
 assert(trial_store(&charger.dev,NULL,"2000 3000",9)==9);
 run(14);assert(q.trial_end && q.now_bat>2000);
 fail=-ENXIO;run(15);assert(q.paused && !q.trial_end && q.now_in==500 && q.phase==RECOVER);
 fail=0;q.ibus=490000;run(20);assert(q.fast_verified && !q.paused && q.phase==TRACK);
 q.ibus=700000;run(60);assert(q.now_in==1500 && q.now_bat<=2000 && !q.trial_end && pulses==1);
 assert(port_show(&charger.dev,NULL,buf)<4096);puts(buf);
 cc=0;reg[0x50]=0;run(2);assert(!q.limits && !q.requested && !sw.role);
 track();reg[0x13]=6;reg[0x12]&=127;run(25);
 assert(q.recover_detect==1 && (reg[0x12]&128) && q.paused);
 reg[0x13]=4;q.ibus=500000;run(30);
 assert(q.fast_verified && pulses==1 && q.phase==TRACK);
 track();q.ntc_mc=46000;run(18);assert(!q.fast_verified && !q.trial_end && q.now_in==500);
 assert(!strcmp(q.drop,"battery-temp"));
 track();q.status=0;run(18);assert(!q.fast_verified && !strcmp(q.drop,"not-charging"));
 track();q.junction=701;run(18);assert(!q.fast_verified && !strcmp(q.drop,"junction-temp"));
 track();reg[0x13]=6;run(18);assert(!q.fast_verified && !strcmp(q.drop,"bc12-changed"));
 track();q.vbus=9950000;run(18);assert(!q.fast_verified && !strcmp(q.drop,"vbus-high"));
 track();q.held=true;run(18);assert(!q.fast_verified && !strcmp(q.drop,"charge-policy"));
 track();q.ibat=10000;run(18);assert(!q.fast_verified && !strcmp(q.drop,"low-ibat"));
 track();q.vbat=4250001;run(18);assert(!q.fast_verified && !strcmp(q.drop,"battery-voltage"));
 track();q.ntc_mc=40000;q.vbat=4250000;q.junction=700;assert(!session_block(&q));
 puts("PASS fast charge guard boundaries and separate stop reasons");
 track();write_fail=7;fail=-ENXIO;run(18);assert(!q.fast_verified && !q.trial_end);
 track();q.vbus=5150000;run(19);assert(!q.fast_verified);
 assert(!strcmp(q.drop,"vbus-low"));
 puts("Lab44 emulated port tests passed");
 init(2);
 for(int i=0;i<20;i++){
  run(36);assert(q.phase==DATA && sw.role==USB_ROLE_DEVICE && !q.owned && pulses==i);
  cc=0;reg[0x50]=0;run(6);assert(!sw.role && !q.owned);
  cc=1;id.host=1;run(12);assert(q.phase==HOST && sw.role==USB_ROLE_HOST && q.owned);
  cc=0;id.host=0;run(6);assert(!sw.role && !q.owned && !(reg[1]&1));
  cc=2;reg[0x13]=4;reg[0x50]=128;run(20);
  assert(!sw.role && !q.owned && q.requested && pulses==i+1);
  // Model adapter completion. While the PE command remains busy a new
  // command must not be sent, even after an intervening cable change.
  reg[0x19]&=~0x80;q.vbus=9050000;run(20);assert(q.fast_verified && q.phase==TRACK);
  cc=0;reg[0x50]=0;run(6);assert(!sw.role && !q.requested && !q.fast_verified);
  cc=2;reg[0x50]=128;reg[0x13]=2;q.vbus=5050000;
 }
 puts("PASS 20 simulated data / host / charger / detach cycles without a reboot");
 init(4);reg[0x19]=0x80;run(42);assert(!pulses && !q.requested);
}
