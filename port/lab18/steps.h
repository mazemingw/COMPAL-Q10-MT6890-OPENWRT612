/* SPDX-License-Identifier: GPL-2.0-only */
#include "opp.h"
static const unsigned int rates[]={Q10_RATES};
#define NORMAL_IDX 6
#define CHECK_IDX 7
#define N_OPPS ARRAY_SIZE(rates)
static int last_ok=-1;
static unsigned int good;
static int accept_index(unsigned int index, unsigned int maximum)
{
 int t;
 if (index>=N_OPPS || index>maximum) return -ERANGE;
 t=get_temp_mc();
 if(t<0) return t;
 if(t>=75000 || (t>=65000 && index>NORMAL_IDX)) return -EOVERFLOW;
 return 0;
}
static int verify_index(unsigned int index)
{
 int i,observed,successive=0;
 for(i=0;i<18;i++){
  usleep_range(1000,1600);
  observed=get_rate_khz();
  if(observed>0 && abs(observed-(int)rates[index])<=rates[index]/60){
   if(++successive==2) return 0;
  }else successive=0;
 }
 pr_err("q10-dvfs: mismatch index=%u wanted=%u measured=%d kHz\n",index,rates[index],observed);
 return -ERANGE;
}
static int switch_index(unsigned int index, unsigned int maximum)
{
 int rc=accept_index(index,maximum);
 if (rc) return rc;
 rc=hw_request(index);
 if (!rc) rc=verify_index(index);
 if(!rc) {
  last_ok=index;
  ++good;
 }
 return rc;
}
static int boot_check(void)
{
 static const u8 order[]={NORMAL_IDX,CHECK_IDX,NORMAL_IDX};
 int i,rc,rate,t;
 rate=get_rate_khz();
 t=get_temp_mc();
 pr_info("q10-dvfs: baseline=%d kHz max_temp=%d\n",rate,t);
 if(rate<970000 || rate>1030000 || t<0 || t>=50000) return -ERANGE;
 rc=hw_platform();
 if (rc) return rc;
 t=get_temp_mc();
 if (t<0 || t>=50000) return -ERANGE;
 rc=hw_prepare();
 hw_report();
 if (rc) return rc;
 for(i=0;i<ARRAY_SIZE(order);i++){
  rc=switch_index(order[i],CHECK_IDX);
  hw_report();
  if (rc) return rc;
  msleep(20);
  rc=verify_index(order[i]);
  if (rc) return rc;
 }
 return 0;
}
