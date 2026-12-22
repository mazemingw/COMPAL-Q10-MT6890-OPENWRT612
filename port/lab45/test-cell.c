/* Test the production helpers against the existing port simulator. */
#define main port_suite
#include "test-port.c"
#undef main
#define POWER_SUPPLY_STATUS_FULL 4
#include "soc50e.h"
#define POWER_SUPPLY_STATUS_DISCHARGING 2
#include "eta.h"
#include "window-test.h"

static void soc_tick(int mv, int seconds)
{
 int old=q.soc;
 bool valid=q.soc_valid;
 q.vbat=mv*1000;
 jiffies+=seconds*HZ;
 cell_sample(&q,jiffies);
 if(valid)assert(abs(old-q.soc)<=1);
 assert(q.soc>=0 && q.soc<=100);
}
int main(void)
{
 int v,i,original;
 init(4);
 for(v=0;v<=255;v++){
  reg[4]=v;reg[0x1a]=255-v;
  original=reg[2];
  assert(!cell_guard(&q));
  assert((reg[4]>>1)==min(v>>1,25) && (reg[4]&1)==(v&1));
  assert(reg[0x1a]==((255-v)&0xc0) && reg[2]==original);
  assert(q.cv_mv<=4150 && q.cv_mv*101<4200*100);
 }
 reg[4]=0x54;write_fail=4;assert(!cell_guard(&q) && q.cv_mv==4150);
 reg[4]=0x54;reg[0x1a]=0x7f;run(40);
 assert(reg[4]==0x32 && reg[0x1a]==0x40);
 init(4);q.presence=1;reg[2]=0x17;q.vbat=3900000;
 assert(window_store(&charger.dev,NULL,"3860 4030 1",11)==11);
 for(i=0;i<3;i++)policy_work(&q.policy.work);
 assert(!q.held);
 assert(window_store(&charger.dev,NULL,"3860 4030 1",11)==11);
 q.vbat=3950000;
 for(i=0;i<3;i++)policy_work(&q.policy.work);
 assert(q.held && !(reg[2]&1));
 reg[4]=0x54;q.vbat=3800000;
 for(i=0;i<3;i++)policy_work(&q.policy.work);
 assert(!q.held && (reg[2]&1) && reg[4]==0x32);
 assert(window_store(&charger.dev,NULL,"3860 4200 1",11)==-EINVAL);
 assert(window_store(&charger.dev,NULL,"4100 4150 1",11)==11);
 bad_cv_read=1;assert(cell_guard(&q)<0 && q.cv_fault && !(reg[2]&1));
 bad_cv_read=0;assert(cell_guard(&q)<0 && q.cv_fault && !(reg[2]&1));
 q.held=true;assert(set_hold(&q,false)<0 && !(reg[2]&1));
 init(4);q.presence=1;q.status=2;
 soc_tick(3860,6);assert(q.soc==50);
 soc_tick(4180,6);assert(q.estimate==3860000 && q.soc==50);
 soc_tick(3860,6);soc_tick(3500,6);assert(q.soc==50);
 for(i=0;i<10;i++)soc_tick(3750,6);
 original=q.soc;assert(original<50);
 for(i=0;i<30;i++)soc_tick(4050,6);
 assert(q.soc==original);
 q.held=true;q.status=POWER_SUPPLY_STATUS_CHARGING;
 for(i=0;i<25;i++)soc_tick(4100,6);
 assert(q.soc==original);
 q.held=false;q.ibat=5000000;
 for(i=0;i<9;i++)soc_tick(4100,6);
 assert(q.soc>original);
 original=q.soc;soc_tick(4150,3600);
 assert(q.soc==original+1 && q.charge_mas==0);
 original=q.soc;for(i=0;i<50;i++)soc_tick(3300,0);
 assert(q.soc==original);
 q.adc_error=true;soc_tick(4030,6);assert(!q.last_ma && !q.charge_mas);
 init(4);q.presence=1;q.status=POWER_SUPPLY_STATUS_FULL;
 soc_tick(4150,6);assert(q.soc==99);
 soc_tick(4150,6);assert(q.soc==99);
 soc_tick(4150,6);assert(q.soc==100);
 init(4);q.presence=0;soc_tick(3990,6);assert(!q.soc_valid);
 q.presence=1;q.ts_raw=300;soc_tick(3990,6);assert(!q.soc_valid);
 for(v=2501;v<=4600;v++)assert(cell_percent(v)>=cell_percent(v-1));
 init(4);q.soc_valid=true;q.presence=1;q.soc=50;q.ibat=2000000;
 for(i=0;i<=36;i+=6)cell_trend(&q,i);
 assert(q.eta_min==85 && q.eta_mode==ETA_CHARGE);
 q.high=4030000;for(i=42;i<=78;i+=6)cell_trend(&q,i);
 assert(q.eta_min==45 && q.eta_limit==80);
 q.adc_error=1;cell_trend(&q,84);assert(!q.eta_min);
 q.held=true;cell_trend(&q,90);assert(q.eta_mode==ETA_HOLD && !q.eta_min);
 q.held=false;q.status=2;
 for(i=96;i<696;i+=6){q.soc=80-(i-96)/120;cell_trend(&q,i);}
 assert(q.eta_min>=120 && q.eta_min<=200);
 cell_trend(&q,900);assert(!q.eta_min);
 for(i=906;i<30000;i+=6)cell_trend(&q,i);
 assert(q.hist_count==360 && !q.eta_min && q.hist_sec[q.hist_head]>8300);
 q.status=4;q.full_n=3;cell_trend(&q,30000);assert(q.eta_mode==ETA_FULL && !q.eta_min);
 puts("PASS ETA charge, limit, hold, discharge, stale gap and six-hour history");
 puts("PASS 50E: 256 CV/IR combinations, brownout reset, hysteresis, ADC gap, peaks, hold, discharge, full");
 return 0;
}
