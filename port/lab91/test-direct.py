"""Compile the exact staged direct sink logic and RT9467 masked-write helper."""
import sys, subprocess, tempfile, os
from pathlib import Path
base=Path(sys.argv[1])/'drivers/q10'
driver=(base/'p16-power.c').read_text()
assert '#include "p16-charge.c"' not in driver and 'negotiate_store' not in driver
assert 'module_i2c_driver(q10_p16_driver)' in driver
if '--logic-only' not in sys.argv:assert 'late_initcall(q10_mtu3_init)' in (base.parent/'usb/mtu3/mtu3_plat.c').read_text()
assert 'cell_field(q,2,1,0)' not in driver and driver.index('if(q->lab37 && q->base_ok)probe_supply_only(q);')<driver.index('devm_power_supply_register')
assert 'if(!q->lab37 && cell_guard(q))' in driver
assert (base/'direct-sink.inc').read_bytes()==Path(__file__).with_name('direct-sink.inc').read_bytes()
assert (base/'direct-role.h').read_bytes()==(Path('port/lab73-compat/direct-role.h')).read_bytes()
c=r'''
#include <errno.h>
#undef NDEBUG
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#define HZ 1000
#define USB_ROLE_NONE 0
#define DIRECT_AUTO 0
#define DIRECT_DEVICE 1
#define dev_info(...)
#define dev_info_ratelimited(...)
#define time_before(x,y) ((x)<(y))
#define time_after_eq(x,y) ((x)>=(y))
struct direct_sample {int cc,id,pg,ctrl;};
struct q10_power{
 struct direct_sample input;
 int base_ok,stopped,cv_fault,mode,sw,probing,verified,requested,detecting,saved,done;
 int sampled,sink_mv,lab37,client;
 const char *reason;
};
static int reg[256],cc,id,role,ready,vbus,temp,current9,fail,raise_mv,pulses,writes,highs,drop,delay;
static unsigned long jiffies;
static void msleep(int t){jiffies+=t;if(delay && jiffies>=delay)cc=2;if(drop && jiffies>=drop)cc=0;}
static int usb_role_switch_get_role(int x){return role;}
static int q10_mtu3_ready(void){return ready;}
static int rd(struct q10_power*q,int r){return reg[r];}
static int i2c_smbus_write_byte_data(int client,int r,int v){
 assert(r==0x12 || r==0x13);
 if(++writes==fail)return -EIO;
 if(r==0x13 && (v&0xe0)==0x20){
  assert((reg[2]&2) && cc==2 && !id && !role && (reg[0x13]&7)==4);
  pulses++;vbus=raise_mv;
 }
 reg[r]=v;
 return 0;
}
static int adc(struct q10_power*q,int ch){
 if(ch==1){if(vbus>=8100)highs++;return vbus/25;}
 if(ch==12)return temp;
 assert(ch==9);return current9;
}
static struct direct_sample sample_port(struct q10_power*q){
 return (struct direct_sample){cc,id,reg[0x50],reg[1]};
}
static struct q10_power init(int lab){
 memset(reg,0,sizeof(reg));
 jiffies=id=role=ready=fail=pulses=writes=highs=current9=drop=delay=0;
 reg[2]=2;reg[0x50]=0x80;reg[0x12]=0xd0;reg[0x13]=0x84;
 cc=2;vbus=5000;temp=35;raise_mv=9000;
 return (struct q10_power){.lab37=lab,.base_ok=1,.reason="startup"};
}
'''
helper=(base/'cell50e.h').read_text()
c+=helper[helper.index('static int cell_field'):helper.index('static int cell_verify')]
c+=(base/'direct-sink.inc').read_text()
c+=r'''
int main(void){
 for(int lab=0;lab<=1;lab++){
  struct q10_power q=init(lab);
  if(!lab){
   for(int initial=0;initial<256;initial++){
    q=init(0);reg[2]=initial;
    probe_supply_only(&q);ready=q.sw=1;
    for(int mode=0;mode<4;mode++){
     q.mode=mode;cc=0;assert(!own_supply(&q));cc=2;assert(!own_supply(&q));
    }
    assert(!writes && !pulses && !jiffies && !q.verified && reg[2]==initial);
   }
   continue;
  }
  reg[2]=3;reg[0x42]=0x40;
  probe_supply_only(&q);
  assert(q.verified && pulses==1 && highs==2 && !ready && !q.sw && reg[2]==3 && jiffies>=2200);
  ready=q.sw=1;
  assert(own_supply(&q) && pulses==1 && q.verified);
  cc=0;assert(!own_supply(&q) && !q.verified && !q.done && reg[0x12]==0xd0 && reg[0x13]==0x84);
  cc=2;vbus=5000;
  assert(own_supply(&q) && pulses==2 && q.verified);
  q.mode=3;
  assert(!own_supply(&q) && !q.verified && !q.requested);
  /* No role switch in probe, then the real controller, then a data-only mode. */
  for(int target=1;target<=3;target++){
   q=init(lab);probe_supply_only(&q);
   assert(q.verified && !q.sw && !ready);
   q.probing=1;
   assert(own_supply(&q) && q.verified);
   q.probing=0;ready=q.sw=1;
   assert(own_supply(&q) && q.verified && pulses==1);
   assert(!release_dpdm(&q));
   q.mode=target;
   vbus=5000;
   assert(!own_supply(&q) && !q.verified && !q.requested && pulses==1);
  }
  for(int initial=0;initial<256;initial++){
   q=init(lab);reg[2]=initial;
   reg[0x42]=0x40;
   probe_supply_only(&q);
   assert(q.verified==!!(initial&2) && reg[2]==initial);
  }
  q=init(lab);q.base_ok=0;probe_supply_only(&q);assert(!pulses && !writes);
  q=init(lab);vbus=9000;reg[0x13]=0x24;
  probe_supply_only(&q);assert(q.verified && !pulses);
  q=init(lab);cc=0;delay=160;probe_supply_only(&q);assert(q.verified);
  for(int source=0;source<8;source++){
   q=init(lab);reg[0x13]=0x80|source;
   probe_supply_only(&q);
   assert(pulses==(source==4) && q.verified==(source==4) && jiffies<5500);
  }
  for(int f=0;f<27;f++){
   q=init(lab);
   switch(f){
   case 0:cc=-1;break;case 1:cc=1;break;case 2:id=1;break;case 3:id=-1;break;
   case 4:reg[1]=1;break;case 5:reg[1]=4;break;case 6:reg[0x50]=0x90;break;
   case 7:reg[0x51]=0x10;break;case 8:reg[2]=-EIO;break;case 9:reg[2]=0;break;
   case 10:reg[0x19]=0x80;break;case 11:reg[0x42]=0x80;break;
   case 12:temp=51;break;case 13:current9=1;break;case 14:vbus=6000;break;
   case 15:vbus=4450;break;case 16:ready=1;break;case 17:role=q.sw=1;break;
   case 18:q.cv_fault=1;break;case 19:q.stopped=1;break;case 20:reg[0x13]=-EIO;break;
   case 21:reg[0x12]=-EIO;break;case 22:drop=200;break;case 23:cc=3;break;
   case 24:fail=1;break;case 25:fail=2;break;case 26:fail=3;break;
   }
   probe_supply_only(&q);assert(!pulses && !q.verified && !q.requested && !q.detecting);
  }
  for(int f=0;f<11;f++){
   q=init(lab);probe_supply_only(&q);ready=q.sw=1;
   switch(f){
   case 0:vbus=8000;break;case 1:vbus=10000;break;case 2:reg[0x42]=0xc0;break;
   case 3:reg[0x13]=0x25;break;case 4:temp=51;break;case 5:id=1;break;
   case 6:role=1;break;case 7:current9=-1;break;case 8:reg[0x50]=0;break;
   case 9:cc=-1;break;case 10:q.mode=2;break;
   }
   own_supply(&q);assert(!q.verified && !q.requested && pulses==1 && reg[2]==2);
   own_supply(&q);assert(pulses==1);
  }
  q=init(lab);reg[0x13]=0x83;probe_supply_only(&q);
  assert(!q.done && !q.requested && !pulses);
  ready=q.sw=1;reg[0x13]=0x84;
  assert(own_supply(&q) && q.verified && pulses==1);
  q=init(lab);reg[0x13]=0x83;probe_supply_only(&q);
  ready=q.sw=1;own_supply(&q);
  assert(q.done && !q.requested && !pulses);
  q=init(lab);raise_mv=5000;
  probe_supply_only(&q);
  assert(jiffies<5500 && !q.verified && !q.requested && pulses==1 && q.done);
  ready=q.sw=1;
  for(int n=0;n<100;n++)own_supply(&q);
  assert(pulses==1);
  q=init(lab);drop=2200;probe_supply_only(&q);
  assert(!q.verified && highs==2 && !q.requested);
  q=init(lab);probe_supply_only(&q);fail=writes+1;
  assert(sink_exit(&q,"fault") && q.requested && !q.verified);
  assert(!release_dpdm(&q) && !q.requested);
 }
 puts("PASS 256 CTRL2 values per profile, early probe and role handover");
 puts("PASS both direct profiles, 8 sources, 27 admission faults, 11 live faults, 5V fallback, unplug, role, retry release");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/('probe.exe' if os.name=='nt' else 'probe')
    cc=[os.environ['ZIG'],'cc'] if 'ZIG' in os.environ else ['gcc']
    source=Path(tmp)/'test.c'
    source.write_text(c)
    subprocess.run(cc+['-Wall','-Werror','-O1',source,'-o',exe],check=True)
    subprocess.run([exe],check=True)
