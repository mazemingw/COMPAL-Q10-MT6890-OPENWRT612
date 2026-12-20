/* QEMU only. No register access or injected frequencies in the release. */
#include "opp.h"
static const int simulated[]={Q10_RATES};
static int current_rate=1000000,stub_temp=33000;
static bool stall;
module_param(stub_temp,int,0600);
module_param(stall,bool,0600);
static int get_temp_mc(void){return READ_ONCE(stub_temp);}
static int get_rate_khz(void){return current_rate;}
static void hw_report(void){}
static void hw_close(void){}
static int hw_open(void){return 0;}
static int hw_platform(void){return 0;}
static int hw_prepare(void){current_rate=500000;return 0;}
static void hw_timesync(void){}
static int hw_request(unsigned int i)
{
 if(i>=ARRAY_SIZE(simulated))return -ERANGE;
 if(!stall)current_rate=simulated[i];
 return 0;
}
