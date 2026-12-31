"""Run power-policy functions from the actual build against a fake RT9467."""
from pathlib import Path
import subprocess, tempfile, sys
k = Path(sys.argv[1])
q = k/'drivers/q10'
def fn(file, sig):
    block=(q/file).read_text()
    a=block.index(sig)
    return block[a:block.index('\n}',a)+3]
c=r'''
#include <stdio.h>
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <string.h>
#define USB_ROLE_NONE 0
#define POWER_SUPPLY_STATUS_NOT_CHARGING 3
#define POWER_SUPPLY_STATUS_CHARGING 1
#define HZ 1000
#define atomic_read(x) (*(x))
#define time_before(x,y) ((long)((x)-(y))<0)
enum { PREPARE, CHARGER, VERIFY, TRACK, RECOVER, DATA, WAIT };
static unsigned long jiffies;
static int mode,fast=1,role,cc,id,fail,pe,pulses,regs[256],new_ctrl;
struct q10_power {
 int bare_init,input_only,cv_fault,limit_fault,limits,error,adc_error,regn,status,ibat,junction,absent_count;
 int ts_raw,presence,requested,raw,ready,early_auto,manual,ref_fault,vbus,edges,held,verify,sampled;
 int vbat,stopping,suspended,owned,disabling,sw,usb_role,id_host,board,tries,client,legacy_dp,request_ms;
 int good,bc_wait,reclass,usb_protected,reprobing,data_checks,reset_pending,role_changing,prep,retries;
 int phase,paused,fast_verified,recover_detect,ref_te,seen_battery,cc;
 unsigned long reclass_after;
};
static int rd(struct q10_power*q,int a){return regs[a];}
static int get_id(struct q10_power*q){return id;}
static int cc_source(struct q10_power*q){return cc;}
static int usb_role_switch_get_role(int sw){return role;}
static __attribute__((unused)) int cell_field(struct q10_power*q,int a,int mask,int val){
 assert(a==2 && mask==1 && val==0);
 if(fail)return -EIO;
 regs[a]&=~1; return 0;
}
static void log_step(struct q10_power*q,const char *s,int i){}
static int refresh(struct q10_power*q){return fail;}
static int adc(struct q10_power*q,int reg){return reg==11?q->regn:q->ts_raw;}
static int checked(struct q10_power*q,int a,int m,int v){
 regs[a]=(regs[a]&~m)|v;
 if(new_ctrl)regs[2]|=1;
 return 0;
}
static int i2c_smbus_write_byte_data(int client,int reg,int value){pe++;return 0;}
static int update(struct q10_power*q,int a,int m,int v){if(a==0x13 && v==0x20)pulses++;return 0;}
static int boot_ms(void){return 2000;}
static void phase(struct q10_power*q,int p,int ms){q->phase=p;}
static int release_dpdm(struct q10_power*q){q->requested=0;q->fast_verified=0;return 0;}
static void throttle(struct q10_power*q,const char*why,int err){q->phase=RECOVER;q->fast_verified=0;}
static int limit_begin(struct q10_power*q){assert(!q->board);return 0;}
#define limit_default limit_begin
#define limit_tick limit_begin
static int safe_limit(struct q10_power*q){return 0;}
#define msleep(x) ((void)0)
static struct q10_power init(void){
 memset(regs,0,sizeof(regs));
 regs[0x50]=0x80;regs[0x13]=4;regs[2]=3;cc=2;
 id=fail=pe=pulses=role=mode=new_ctrl=0;fast=1;
 return (struct q10_power){.sw=1,.presence=-1,.absent_count=2,.ts_raw=320,.regn=11,.status=3,
     .junction=350,.vbus=5050000,.ntc_mc=-999999,.raw=4,.early_auto=1};
}
'''.replace('int vbat,','int ntc_mc,vbat,')
c+=fn('fast.c','static bool source_ok(')+fn('fast.c','static bool fast_input(')
assert not (q/'supply.inc').exists()
for name in ('const char *battery_block','bool fast_battery','int request_fast','const char *session_block','void monitor_fast'):
    c+=fn('fast.c','static '+name+'(')
c+=fn('reference.c','static int snapshot(')
c+=fn('reference.c','static int probe_supply(')
c+=fn('reference.c','static bool retry_unclassified(')
c+=r'''
int main(void){
 (void)monitor_fast;
 struct q10_power q=init();
 q.absent_count=0;
 assert(!probe_supply(&q) && q.absent_count==2 && q.presence<0 && !q.input_only);
 for(int sensor=-1;sensor<=405;sensor++){
  q=init();q.absent_count=0;q.ts_raw=sensor;
  int rc=probe_supply(&q);
  if(sensor<1 || sensor>400)assert(rc<0);
  else {
   assert(!rc && q.presence<0);
   assert(q.absent_count==(sensor>256?2:0));
  }
  assert(regs[2]==3 && !pulses && !pe);
 }
 q=init();q.ts_raw=192;q.ntc_mc=25000;
 assert(!probe_supply(&q) && q.presence==1 && !q.absent_count);
 q=init();q.regn=0;assert(probe_supply(&q)<0);
 q=init();cc=1;assert(probe_supply(&q)<0);
 q=init();id=1;assert(probe_supply(&q)<0);
 q=init();
 assert(request_fast(&q)<0 && !pulses && !pe && regs[2]==3);
 regs[2]=2;
 assert(!probe_supply(&q) && request_fast(&q)<0 && !pulses && !pe && regs[2]==2);
 puts("PASS 407 TS values, no forced charge changes, no unsensed high voltage");
 q=init();q.presence=1;q.status=1;q.vbat=3800000;q.ibat=300000;
 assert(request_fast(&q)<0 && !pe && !pulses);
 q.ntc_mc=25000;assert(!request_fast(&q) && pe==1 && pulses==1);
 for(int code=0;code<8;code++){
  q=init();q.ready=1;q.raw=regs[0x13]=code;jiffies=100;
  assert(!retry_unclassified(&q,code));
  jiffies+=12000;
  if(code==0||code==3||code==6){
   assert(retry_unclassified(&q,code) && q.reclass==1 && !pe && !pulses);
   assert(!retry_unclassified(&q,code));jiffies+=45000;
   assert(retry_unclassified(&q,code) && q.reclass==2);
   jiffies+=90000;assert(!retry_unclassified(&q,code));
  }else assert(!retry_unclassified(&q,code));
 }
 puts("PASS ordinary 9V: battery only, 8 BC1.2 codes");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'power'
    subprocess.run(['gcc','-std=gnu11','-Wall','-Werror','-O2','-x','c','-','-o',exe],input=c,text=True,check=True)
    subprocess.run([exe],check=True)
