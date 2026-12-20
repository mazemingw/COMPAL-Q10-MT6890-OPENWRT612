/* Execute the same bounded state machine as the lab module. */
#include <assert.h>
#include <stdlib.h>
#include <errno.h>
#include <stdio.h>
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define pr_info(...) ((void)0)
#define pr_err(...) ((void)0)
#define msleep(x) ((void)0)
#define usleep_range(a,b) ((void)0)
typedef unsigned char u8;
static int temp,khz,fault,platform,prep,calls;
static int get_temp_mc(void){return temp;}
static int get_rate_khz(void){return khz;}
static int hw_platform(void){platform++;return fault==1?-EIO:0;}
static int hw_prepare(void){assert(platform==1);prep++;if(fault==5)temp=90000;return fault==2?-EIO:0;}
static int hw_request(unsigned int n){
 static const int plan[]={6,7,6};
 assert(platform==1 && prep==1 && calls<3 && n==plan[calls]);calls++;
 if(fault==3)khz=500000;else if(fault==4)return -ETIMEDOUT;else khz=n==6?1059900:1133700;
 if(fault==6 && calls==1)temp=-ENODATA;
 return 0;
}
static void hw_report(void){}
#include "steps.h"
int main(void){
 for(fault=0;fault<=8;fault++){
  good=platform=prep=calls=0;last_ok=-1;
  temp=fault==7?52000:33000;khz=fault==8?500000:1000000;
  int rc=boot_check();
  if(!fault)assert(!rc&&last_ok==6&&good==3&&calls==3);
  else assert(rc<0);
  if(fault==1||fault>=7)assert(!prep);
  if(fault==3||fault==4||fault==6)assert(calls==1);
  else if(fault)assert(!calls);
 }
 assert(N_OPPS==16 && rates[0]==500000 && rates[15]==2000000);
 for(int i=1;i<16;i++)assert(rates[i]>rates[i-1]);
 temp=30000;assert(accept_index(8,7)<0 && accept_index(16,16)<0);
 temp=68000;assert(accept_index(6,15)==0 && accept_index(7,15)<0);
 puts("PASS lab18: two-step validation, cold startup, 500 MHz stall, missing ACK, thermal, timeout, index bounds");
}
