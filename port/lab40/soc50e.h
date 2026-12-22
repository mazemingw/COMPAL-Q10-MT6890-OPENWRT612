/* SPDX-License-Identifier: GPL-2.0-only */
/* Display only. The charger ADC does not measure signed pack current.
 * The voltage anchors are initial estimates, not a measured OCV curve. */
#define CELL_MAH 5000
#define MAS_PER_POINT (CELL_MAH * 36)
static int cell_percent(int mv)
{
 static const int curve[][2]={
  {3300,0},{3480,2},{3600,5},{3660,10},{3710,20},{3760,30},
  {3810,40},{3860,50},{3910,60},{3960,70},{4030,80},{4100,90},{4150,99}
 };
 int i;
 if(mv<=curve[0][0])return 0;
 for(i=1;i<ARRAY_SIZE(curve);i++){
  int a=curve[i-1][0],span=curve[i][0]-a;
  if(mv<=curve[i][0])
   return curve[i-1][1]+((mv-a)*(curve[i][1]-curve[i-1][1])+span/2)/span;
 }
 return 99;
}
static int median_mv(int a,int b,int c)
{
 int t;
 if(a>b){t=a;a=b;b=t;}
 if(b>c)b=c;
 return a>b?a:b;
}
/* Process successful, time-spaced conversions, never page views. */
static void cell_sample(struct q10_power *q,unsigned long now)
{
 int mv=q->vbat/1000,ma=0,target,delta,elapsed;
 bool charging=!q->held && q->status==POWER_SUPPLY_STATUS_CHARGING;
 bool full=!q->held && q->status==POWER_SUPPLY_STATUS_FULL && mv>=4050;
 if(q->presence==0 || q->ts_raw<=0 || q->ts_raw>256 || mv<2500 || mv>4600)
  return;
 if(q->soc_valid && time_before(now,q->estimate_at+5*HZ))return;
 elapsed=q->soc_valid?(now-q->estimate_at)/HZ:0;
 if(!q->soc_valid || elapsed>20){
  q->mv1=q->mv2=mv;
  q->charge_mas=q->last_ma=q->full_n=0;
 }
 q->estimate_at=now;
 q->estimate=median_mv(q->mv1,q->mv2,mv)*1000;
 q->mv2=q->mv1;q->mv1=mv;
 target=cell_percent(q->estimate/1000);
 if(!q->soc_valid){
  q->soc_valid=true;q->soc=target;q->soc_at=now;
 }
 if(full){
  if(q->full_n<3)q->full_n++;
 }else q->full_n=0;
 if(charging && !q->adc_error && q->ibat>0 && q->ibat<=5000000)
  ma=q->ibat/1000;
 /* Integrate positive samples only as a pace limit. Never invent discharge
  * current, bridge an ADC gap or accumulate credit during CV taper. */
 if(!ma || !q->last_ma || target<=q->soc)q->charge_mas=0;
 else if(elapsed<=20){
  q->charge_mas+=(ma+q->last_ma)*elapsed/2;
  if(q->charge_mas>MAS_PER_POINT)q->charge_mas=MAS_PER_POINT;
 }
 q->last_ma=ma;
 if(q->full_n>=3)target=100;
 delta=target-q->soc;
 if(delta==0)return;
 if(delta>0){
  if(!charging && q->full_n<3)return;
  if(time_before(now,q->soc_at+12*HZ))return;
  if(q->full_n<3 && q->charge_mas<MAS_PER_POINT &&
     time_before(now,q->soc_at+60*HZ))return;
  q->soc++;q->charge_mas=0;
 }else{
  /* Block load-release rebound, ignore charge ripple. Let sustained low
   * voltage catch up faster; protection always sees the raw measurement. */
  if((charging || full) && q->estimate>3500000)return;
  if(time_before(now,q->soc_at+(q->estimate<=3500000?5:15)*HZ))return;
  q->soc--;
 }
 q->soc_at=now;
}
