/* Run the actual driver function with deterministic I2C replies. */
#include <errno.h>
#include <assert.h>
#include <stdio.h>
#include <stdbool.h>
typedef unsigned char u8;
struct i2c_client {int dev;};
struct q10_power {struct i2c_client *client;bool owned,latched;int adc_ctrl,adc_channel,adc_errno,last_ch,last_raw,prior_ch,prior_raw,vbus_polls;};
static int role,ctl,delay,count,reads,size,wrong;
static int rd(struct q10_power *q,int reg){if(reg==0x42)return wrong==2;assert(reg==0x11);return ctl;}
static int cc_source(struct q10_power *q){return role;}
static void stop_otg(struct q10_power *q,const char *reason){q->owned=false;}
static int i2c_smbus_write_byte_data(struct i2c_client *c,int reg,int data){
 assert(reg==0x11);ctl=data;return 0;
}
static int i2c_smbus_read_i2c_block_data(struct i2c_client *c,int reg,int n,u8 *data){
 assert(reg==0x44 && n==2 && !(ctl&1));reads++;data[0]=3;data[1]=32;return size;
}
static void msleep(int ms){assert(ms==35);if(++count>=delay)ctl&=~1;if(wrong==1)ctl=16;}
#define dev_warn_ratelimited(...) ((void)0)
#define usleep_range(a,b) ((void)0)
#include "adc.c"
int main(void){
 struct i2c_client c={0};
 for(int trial=0;trial<8;trial++){
  struct q10_power q={.client=&c,.owned=true};
  delay=trial==0?1:trial==1?9:trial==2?20:2;
  count=reads=0;size=trial==3?1:2;role=trial==4?0:1;ctl=trial==5?0x41:0;wrong=trial==6?1:trial==7?2:0;
  int r=adc(&q,4);
  if(trial<2){assert(r==800&&q.owned&&!q.latched&&reads==1);continue;}
  assert(!q.owned&&q.latched&&q.adc_channel==4&&q.adc_errno==r&&reads==(trial==3));
  assert(r==((trial==2||trial==5||trial==7)?-ETIMEDOUT:trial==4?-ENODEV:-EIO));
 }
 struct q10_power q2={.client=&c,.owned=true,.last_ch=12,.last_raw=33};
 wrong=ctl=count=0;delay=1;assert(adc(&q2,1)==800 && q2.prior_ch==12 && q2.prior_raw==33 && q2.vbus_polls==1);
 puts("PASS ADC fast/slow, timeout, short read, role loss, stuck START, wrong channel");
}
