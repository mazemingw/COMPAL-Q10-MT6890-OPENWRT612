"""Compile the deployed direct supply state machine with recorded register semantics."""
from pathlib import Path
import sys, tempfile, subprocess, os
here=Path(__file__).resolve().parent
d=Path(sys.argv[1])/'drivers/q10'
assert (d/'direct-base.inc').read_bytes()==(here/'direct-base.inc').read_bytes()
assert (d/'direct-sink.inc').read_bytes()==(here/'direct-sink.inc').read_bytes()
p=(d/'p16-power.c').read_text()
assert p.index(' dc_update(q);',p.index('static int probe(')) < p.index('probe_supply_only(q);')
assert 'q->presence,' in p and 'qc_verified=' in p
s=r'''
#include <stdio.h>
#include <stdbool.h>
#undef NDEBUG
#include <assert.h>
#include <errno.h>
#include <string.h>
#define USB_ROLE_NONE 0
#define DIRECT_AUTO 0
#define dev_info_ratelimited(...)
#define dev_err_ratelimited(...)
#define dev_err(...)
typedef unsigned char u8;
struct direct_sample {int cc,id,pg,ctrl;};
struct q10_power {
 struct direct_sample input;
 int lab37,mode,ready,sw,client,cv_mv,ts_raw,cv_fault,sampled,stopped;
 bool base_ok,compensated,overridden,te_changed,window_fault,started;
 int sink_mv,vsys_mv,regn_mv,ctrl2,presence,base_rc,initial_ctrl,old_te,saved_limit;
};
static int r[256],a[16],cc,id,advert,role,writes,fail,hidden,accesses,elapsed;
static int rd(struct q10_power*q,int addr){return r[addr];}
static void msleep(int n){elapsed+=n;}
static int adc(struct q10_power*q,int ch){return a[ch];}
static int usb_role_switch_get_role(int sw){return role;}
static int cc_reg(struct q10_power*q,int n){assert(n==8);return advert;}
static struct direct_sample sample_port(struct q10_power*q){
 return (struct direct_sample){cc,id,r[0x50],r[1]};
}
static int i2c_smbus_write_byte_data(int c,int addr,int v){
 assert(addr==2 || addr==3 || addr==4 || addr==0x1a || addr==0x70 || addr==0x21);
 if(++writes==fail)return -EIO;
 if(addr==0x70){assert(!v);hidden=0;}
 if(addr==0x21){assert(hidden && v==0xd8);accesses++;}
 r[addr]=v;return 0;
}
static int i2c_smbus_write_i2c_block_data(int c,int addr,int count,const u8*v){
 assert(addr==0x70 && count==8 && !hidden);
 if(++writes==fail)return -EIO;
 hidden=1;return 0;
}
'''
s+=(d/'cell50e.h').read_text()+'\n'+(d/'direct-base.inc').read_text()
s+=r'''
static struct q10_power setup(int lab){
 memset(r,0,sizeof r);memset(a,0,sizeof a);
 a[11]=900;a[6]=300;a[12]=35;a[3]=800;a[1]=200;
 cc=2;id=role=fail=writes=accesses=hidden=elapsed=0;advert=0x30;
 r[2]=0x17;r[3]=0x23;r[4]=60;r[0x50]=0x80;r[0x13]=0x84;
 return (struct q10_power){.lab37=lab,.ready=1,.sw=1,.presence=-1};
}
int main(void){
 struct q10_power q;
 for(int lab=0;lab<=1;lab++){
  for(int ts=-2;ts<=402;ts++){
   q=setup(lab);a[6]=ts;
   dc_update(&q);
   assert(q.base_ok==(ts>256 && ts<=400));
   assert(!hidden && accesses==(lab && q.base_ok));
   if(q.base_ok){
    assert(!q.presence && q.vsys_mv==4000 && q.sink_mv==5000);
    assert(elapsed==(lab?35:150));
    assert((r[2]&31)==(lab?23:11));
    assert(r[3]==(lab?0x23:0xeb));
    int before=writes;
    dc_update(&q);assert(writes==before);
    a[9]=1;dc_update(&q);
    assert(!q.base_ok && q.presence==1 && !(r[2]&1) && r[3]==0x23);
   }
  }
  for(int n=0;n<17;n++){
   q=setup(lab);
   switch(n){
    case 0:a[11]=0;break;case 1:a[9]=-1;break;case 2:a[12]=54;break;
    case 3:a[1]=260;break;case 4:a[3]=-1;break;case 5:cc=0;break;
    case 6:r[0x50]=0;break;case 7:r[0x51]=0x10;break;case 8:id=1;break;
    case 9:r[1]=4;break;case 10:r[1]=1;break;case 11:r[2]=0;break;
    case 12:r[0x19]=128;break;case 13:r[0x50]=-1;break;case 14:r[1]=-1;break;
    case 15:q.cv_fault=true;break;case 16:r[2]=-1;break;
   }
   dc_update(&q);assert(!q.base_ok && !accesses && !q.overridden);
  }
  for(int n=1;n<=(lab?5:3);n++){
   q=setup(lab);fail=n;dc_update(&q);
   assert(!q.base_ok && (!hidden || q.window_fault));
   dc_update(&q);assert(!hidden && q.base_ok);
  }
  q=setup(lab);dc_update(&q);cc=0;dc_update(&q);
  assert(!q.base_ok && !q.overridden && !q.compensated && r[3]==0x23);
 }
 for(int i=0;i<64;i++)for(int raw=0;raw<8;raw++){
  q=setup(0);advert=i;r[0x13]=raw;dc_update(&q);
  assert(dc_dcp(&q)==(raw==4));
  assert(q.overridden==((i&62)==48 && raw==4));
  assert((r[3]&1) && !(r[2]&16) && !accesses);
  advert=0;dc_update(&q);assert(!q.overridden && r[3]==0x23);
 }
 q=setup(0);q.mode=3;dc_update(&q);assert(!q.overridden);
 q=setup(0);role=1;dc_update(&q);assert(!q.overridden);
 q=setup(1);dc_update(&q);r[2]=3;dc_update(&q);assert(!q.base_ok);
 dc_update(&q);assert(q.base_ok && r[2]==23 && accesses==2);
 puts("PASS Lab91 direct base: TS sweep, register faults, mode, detach, restore and 512 CC/BC1.2 pairs");
}
'''
with tempfile.TemporaryDirectory() as tmp:
 exe=Path(tmp)/('base.exe' if os.name=='nt' else 'base')
 f=Path(tmp)/'base.c'
 f.write_text(s)
 cc=[os.environ['ZIG'],'cc'] if 'ZIG' in os.environ else ['gcc']
 subprocess.run(cc+['-std=gnu11','-Wall','-Werror','-O1',str(f),'-o',str(exe)],check=True)
 subprocess.run([exe],check=True,timeout=15)
