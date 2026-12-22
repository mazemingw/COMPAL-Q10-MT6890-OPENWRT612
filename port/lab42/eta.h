/* SPDX-License-Identifier: GPL-2.0-only */
/* Measured charge current, observed discharge slope. Display only. */
enum { ETA_IDLE, ETA_DISCHARGE, ETA_CHARGE, ETA_HOLD, ETA_FULL };
static void cell_trend(struct q10_power *q,unsigned long now)
{
 int mode=ETA_IDLE,i,limit=100,ma=0;
 if(!q->soc_valid || q->presence==0 || q->ts_raw<=0 || q->ts_raw>256 ||
    q->vbat<2500000 || q->vbat>4600000 || q->cv_fault){
  q->eta_mode=q->eta_min=q->eta_n=0;
  return;
 }
 if(q->status==POWER_SUPPLY_STATUS_DISCHARGING)mode=ETA_DISCHARGE;
 else if(q->held)mode=ETA_HOLD;
 else if(q->status==POWER_SUPPLY_STATUS_FULL && q->full_n>=3)mode=ETA_FULL;
 else if(q->status==POWER_SUPPLY_STATUS_CHARGING){
  mode=ETA_CHARGE;
  if(!q->adc_error && q->ibat>=50000 && q->ibat<=5000000)ma=q->ibat/1000;
  if(q->high>0 && q->high<CELL_CV_MV*1000)limit=cell_percent(q->high/1000);
 }
 if(q->eta_mode!=mode || now-q->eta_last>25 || q->eta_limit!=limit){
  q->eta_since=now;q->eta_n=q->eta_ma=q->eta_min=0;
 }else if(now-q->eta_last<5 && (mode!=ETA_CHARGE || ma))return;
 q->eta_last=now;q->eta_mode=mode;q->eta_limit=limit;q->eta_min=0;
 if(mode==ETA_CHARGE){
  if(!ma){q->eta_n=q->eta_ma=0;q->eta_since=now;}
  else{
   q->eta_ma=q->eta_n?(7*q->eta_ma+ma+4)/8:ma;
   if(q->eta_n<6)q->eta_n++;
   if(q->eta_n>=6 && now-q->eta_since>=30 && q->soc<limit){
    /* Remaining mAh / averaged mA. Allow for CV taper near full. */
    int mins=((limit-q->soc)*(CELL_MAH/100)*60+q->eta_ma-1)/q->eta_ma;
    if(limit==100 && q->eta_ma>=400)mins+=(mins+7)/8;
    if(mins<=1440)q->eta_min=mins;
   }
  }
 }else if(mode==ETA_DISCHARGE && now-q->eta_since>=390){
  /* Discard the post-unplug relaxation period and any time before a gap. */
  for(i=q->hist_count;i>0;i--){
   int k=(q->hist_head+360-i)%360,drop=q->hist_pct[k]-q->soc;
   unsigned long secs=now-q->hist_sec[k];
   if(q->hist_sec[k]<q->eta_since+90 || secs>1800 || secs<300 ||
      q->hist_mode[k]!=mode || drop<2)continue;
   q->eta_min=(q->soc*secs+drop*30)/(60*drop);
   if(q->eta_min>2880)q->eta_min=0;
   break;
  }
 }
 /* Keep the latest observation per minute. No writes to NAND. */
 i=(q->hist_head+359)%360;
 if(!q->hist_count || q->hist_sec[i]/60!=now/60){
  i=q->hist_head;q->hist_head=(i+1)%360;
  if(q->hist_count<360)q->hist_count++;
 }
 q->hist_sec[i]=now;q->hist_pct[i]=q->soc;q->hist_mode[i]=mode;
}
