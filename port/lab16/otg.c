// SPDX-License-Identifier: GPL-2.0-only
/* RT9467 DS-02 sections 0x01, 05, 0a, 0d, 50, 51, 55.
 * Only the host service renews the lease. All charger I/O uses q->lock.
 * Never assume PWR_RDY=0 means the connector is at vSafe0V. */
static int cc_source(struct q10_power *q)
{
 struct device *dev = bus_find_device_by_name(&i2c_bus_type, NULL, "4-0047");
 struct i2c_client *cc;
 int s = -ENODEV;
 if (!dev)
  return s;
 cc = i2c_verify_client(dev);
 if (cc && cc->adapter == q->client->adapter &&
     !strcmp(cc->name, "q10-sgm7220") && device_is_bound(dev))
  s = i2c_smbus_read_byte_data(cc, 9);
 put_device(dev);
 return s < 0 ? s : s >> 6;
}

static bool leased(struct q10_power *q)
{
 return q->armed && time_before(jiffies, q->until) && !q->stopping;
}

static int checked(struct q10_power *q, u8 reg, u8 mask, u8 val)
{
 int v;
 if (update(q,reg,mask,val) < 0)
  return -EIO;
 v=rd(q,reg);
 return v<0 || (v&mask)!=(val&mask) ? -EIO : 0;
}

static void note_otg(struct q10_power *q, const char *reason)
{
 if (q->reason && !strcmp(q->reason,reason)) return;
 q->reason=reason;
 dev_info_ratelimited(&q->client->dev,"Lab16 OTG %s, output_after_action_uv=%d\n",reason,q->out_uv);
}

/* Stock 023.040 uses active-high DRVVBUS (GPIO41). Its value is a
 * digital readback only. VBUS still needs a separate ADC measurement. */
static int drvbus_level(struct q10_power *q)
{
 return q->drvbus ? gpiod_get_value_cansleep(q->drvbus) : -ENODEV;
}

/* Mark ownership before the first write: an I2C NACK can be ambiguous. */
static void stop_otg(struct q10_power *q, const char *reason)
{
 int i;
 if (q->owned) {
  for (i=0;i<3;i++) {
   /* Try both ways to turn off even if the first one failed. */
   gpiod_set_value_cansleep(q->drvbus,0);
   if (!checked(q,1,3,0) && drvbus_level(q)==0) break;
   msleep(5);
  }
  if (i==3 || checked(q,5,0xfc,q->old_cv) ||
      checked(q,10,0xff,q->old_limit) ||
      checked(q,0x65,0xe0,q->old_mask)) {
   q->latched=true;
   note_otg(q,"shutdown-error");
   return; /* keep retrying; never restart on this attachment */
  }
  q->owned=false;
  q->sampled=0;
 }
 q->out_uv=0;
 note_otg(q,reason);
}

static bool good_battery(struct q10_power *q, bool running)
{
 return !q->error && !q->adc_error &&
        q->vbat >= (running ? 3500000 : 3700000) && q->vbat<=4350000 &&
        q->ntc_mc>=10000 && q->ntc_mc<=40000 &&
        q->junction>=0 && q->junction<=700;
}

static bool ok_input(struct q10_power *q)
{
 int m=rd(q,1), p=rd(q,0x50), fault=rd(q,0x51), gate=rd(q,0x0d);
 return m>=0 && !(m&7) && p>=0 && !(p&0x90) &&
        fault>=0 && !(fault&0xf0) && gate>=0 && (gate&2);
}

static const char *start_otg(struct q10_power *q)
{
 int v,lim,raw,mask;
 if (q->ref_active && ref_restore(q)) return "input-or-busy";
 if (!q->drvbus) return "gpio-missing";
 q->fault_pin=drvbus_level(q);
 if (q->fault_pin!=0) return "gpio-not-low";
 if (q->detecting || q->requested || q->held || !ok_input(q))
  return "input-or-busy";
 q->sampled=0;
 if (refresh(q)<0) return "telemetry-error";
 if (q->vbat<3700000) return "battery-low-start";
 if (!good_battery(q,false))
  return "battery-or-temp";
 mask=rd(q,0x65);
 if (mask<0) return "i2c-error";
 v=rd(q,5); lim=rd(q,10);
 if (v<0 || lim<0 || rd(q,0x55)<0)
  return "i2c-error";
 raw=adc(q,1);
 if (raw<0) { q->fault_adc=raw; return "adc-error"; }
 if (raw>=32 || !ok_input(q))
  return "vbus-present";
 if (cc_source(q)!=1 || !leased(q))
  return "role-changed";
 q->old_cv=v;
 q->old_limit=lim;
 q->old_mask=mask;
 q->owned=true;
 /* 5.05 V, 0.7 A overload threshold. Keep stricter existing LBP. */
 lim=max(9,lim>>4)<<4 | 0x09;
 q->lbp_mv=2300+100*(lim>>4);
 /* Only unmask boost fault reporting while owned. Keep hardware protection enabled. */
 if (checked(q,0x65,0xe0,0) || checked(q,5,0xfc,25<<2) || checked(q,10,0xff,lim))
  return "config-error";
 dev_info(&q->client->dev,"Lab16 pre ctrl=%02x cv=%02x lim=%02x->%02x irq_mask=%02x->%02x gate=%02x vbat=%d\n",
   rd(q,1),rd(q,5),q->old_limit,rd(q,10),mask,rd(q,0x65),rd(q,13),q->vbat);
 raw=adc(q,1);
 if (raw<0) { q->fault_adc=raw; return "adc-error"; }
 if (raw>=32 || !ok_input(q) || !leased(q) || cc_source(q)!=1)
  return "role-changed";
 /* Arm both bits in one transaction. Do not switch to software
  * boost if the GPIO is unavailable or pin-mode readback fails. */
 q->fault_pin=drvbus_level(q);
 if (q->fault_pin!=0) return "gpio-not-low";
 if (checked(q,1,3,3)) {
  q->fault_ctl=rd(q,1);
  return "enable-error";
 }
 if (!leased(q) || cc_source(q)!=1) return "role-changed";
 gpiod_set_value_cansleep(q->drvbus,1);
 q->fault_pin=drvbus_level(q);
 if (q->fault_pin!=1) return "gpio-not-high";
 q->sampled=0;
 q->early=rd(q,1);
 msleep(20);
 return NULL;
}

static const char *check_otg(struct q10_power *q)
{
 int m,p,f,e,raw;
 if (cc_source(q)!=1 || !leased(q)) return "role-changed";
 q->fault_pin=drvbus_level(q);
 if (q->fault_pin!=1) return "gpio-not-high";
 m=rd(q,1);p=rd(q,0x50);f=rd(q,0x51);e=rd(q,0x55);
 q->fault_ctl=m;q->fault_stat=p;q->fault_reg=f;q->fault_irq=e;
 if (m<0 || p<0 || f<0 || e<0) return "i2c-error";
 if ((m&7)!=3 || (p&0x10) || (f&0xf0) || (e&0xe0)) {
  dev_warn(&q->client->dev,"OTG fault ctrl=%02x stat=%02x fault=%02x irq=%02x\n",m,p,f,e);
  if (e&0x80) return "boost-overload";
  if (e&0x40) return "boost-mid-ov";
  if (e&0x20) return "boost-bat-uv";
  if (f&0xf0) return "charger-fault";
  if (p&0x10) return "thermal-regulation";
  if (!(m&1)) return "boost-off";
  if (!(m&2)) return "pin-mode-lost";
  return "boost-fault";
 }
 if (!q->out_uv || time_after_eq(jiffies,q->recheck)) {
  raw=adc(q,1);
  q->fault_adc=raw;
  if (raw<0) return "adc-error";
  if (raw<190) return "vbus-low";
  if (raw>=210) return "vbus-high";
  q->out_uv=raw*25000;
  if (refresh(q)<0) return "telemetry-error";
  if (q->vbat<3500000) return "battery-low-run";
  if (!good_battery(q,true)) return "battery-or-temp";
  q->recheck=jiffies+HZ;
 }
 if (cc_source(q)!=1 || !leased(q)) return "role-changed";
 return NULL;
}

static void otg_work(struct work_struct *work)
{
 struct q10_power *q=container_of(to_delayed_work(work),struct q10_power,otg);
 const char *err=NULL;
 int role;
 mutex_lock(&q->lock);
 if (!leased(q)) {
  q->armed=false;
  stop_otg(q,"disabled");
  goto out;
 }
 role=cc_source(q);
 if (role!=1) {
  if (role==0 || role==2) q->latched=false;
  else if (q->owned) q->latched=true;
  stop_otg(q,role<0?"cc-error":role==2?"sink":role?"accessory":"waiting");
  goto out;
 }
 if (q->latched) {
  if (q->owned) stop_otg(q,"replug");
  goto out;
 }
 if (!q->owned) q->early=-9999;
 q->fault_pin=q->fault_adc=q->fault_ctl=q->fault_stat=q->fault_reg=q->fault_irq=-9999;
 if (!q->owned) {
  msleep(40);
  if (cc_source(q)!=1) goto out;
  err=start_otg(q);
 }
 if (!err) err=check_otg(q);
 if (err) {
  int last=q->out_uv,post_irq=-9999,post_fault=-9999;
  q->latched=true;
  stop_otg(q,err);
  /* A boost fault can arrive during the conversion. Read IRQ only
   * after shutdown, and label it separately from the pre-sample IRQ.
   * Never retry a low/high sample under power or re-arm on this plug.
   */
  if(!q->owned && last>0 && q->fault_adc>=0){
   post_irq=rd(q,0x55);
   post_fault=rd(q,0x51);
  }
  /* Never delay shutdown for diagnostics.
   * -9999 means the corresponding sample wasn't taken on the faulting pass. */
  dev_info(&q->client->dev,"Lab16 early_ctrl=%02x mask_after_stop=%02x gpio41=%d\n",q->early,rd(q,0x65),q->fault_pin);
  q->trip_count++;
  scnprintf(q->trip,sizeof(q->trip),
    "trip_count=%u\ntrip_uptime_s=%llu\ntrip_reason=%s\ntrip_prev_uv=%d\ntrip_adc_raw=%d\ntrip_sample_uv=%d\n"
    "trip_early_ctrl=%d\ntrip_gpio41=%d\ntrip_ctrl=%d\ntrip_stat=%d\ntrip_fault=%d\ntrip_irq=%d\ntrip_vbat_uv=%d\ntrip_ntc_mc=%d\ntrip_tj_decic=%d\ntrip_refresh_err=%d\n"
    "trip_prior_ch=%d\ntrip_prior_raw=%d\ntrip_vbus_polls=%d\ntrip_post_irq=%d\ntrip_post_fault=%d\n",
    q->trip_count,(unsigned long long)ktime_get_boottime_seconds(),err,last,q->fault_adc,
    q->fault_adc>=0?q->fault_adc*25000:-1,q->early,q->fault_pin,q->fault_ctl,q->fault_stat,q->fault_reg,q->fault_irq,
    q->vbat,q->ntc_mc,q->junction,q->error,
    q->fault_adc>=0?q->prior_ch:-9999,q->fault_adc>=0?q->prior_raw:-9999,
    q->fault_adc>=0?q->vbus_polls:-9999,post_irq,post_fault);
  dev_warn(&q->client->dev,"Lab16 stop=%s prev_output_uv=%d adc_raw=%d sample_uv=%d ctrl=%d stat=%d fault=%d irq=%d cached_vbat_uv=%d ntc_mc=%d tj_decic=%d refresh_err=%d prior_ch=%d prior_raw=%d polls=%d post_irq=%d post_fault=%d\n",
   err,last,q->fault_adc,q->fault_adc>=0?q->fault_adc*25000:-1,q->fault_ctl,
   q->fault_stat,q->fault_reg,q->fault_irq,q->vbat,q->ntc_mc,q->junction,q->error,
    q->fault_adc>=0?q->prior_ch:-9999,q->fault_adc>=0?q->prior_raw:-9999,
    q->fault_adc>=0?q->vbus_polls:-9999,post_irq,post_fault);
 } else note_otg(q,"on");
out:
 if (!q->stopping && (q->armed || q->owned))
  schedule_delayed_work(&q->otg,msecs_to_jiffies(q->owned?40:120));
 mutex_unlock(&q->lock);
}

static ssize_t otg_show(struct device *dev,struct device_attribute *a,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 ssize_t n;
 mutex_lock(&q->lock);
 n=sysfs_emit(buf,"state=%s\noutput_uv=%d\nlatched=%d\n",
    q->reason?q->reason:"disabled",q->out_uv,q->latched);
 n+=sysfs_emit_at(buf,n,"lbp_mv=%d\nlast_adc_ch=%d\nlast_adc_ctl=%d\nlast_adc_errno=%d\n",q->lbp_mv,q->adc_channel,q->adc_ctrl,q->adc_errno);
 n+=sysfs_emit_at(buf,n,"target_uv=5050000\nolp_ma=700\ncutoff_uv=5250000\ngpio41=%d\npin_available=%d\n%s",drvbus_level(q),!!q->drvbus,q->trip);
 mutex_unlock(&q->lock);
 return n;
}

static ssize_t otg_store(struct device *dev,struct device_attribute *a,const char *buf,size_t len)
{
 struct q10_power *q=dev_get_drvdata(dev);
 bool arm=sysfs_streq(buf,"host");
 if (!arm && !sysfs_streq(buf,"off")) return -EINVAL;
 mutex_lock(&q->lock);
 if (q->stopping) { mutex_unlock(&q->lock); return -ESHUTDOWN; }
 q->armed=arm;
 q->until=jiffies+8*HZ;
 if (!arm) stop_otg(q,"disabled");
 mod_delayed_work(system_wq,&q->otg,0);
 mutex_unlock(&q->lock);
 return len;
}
static DEVICE_ATTR_RW(otg);

static void end_otg(struct q10_power *q)
{
 mutex_lock(&q->lock);
 q->stopping=true;
 q->armed=false;
 stop_otg(q,"disabled");
 mutex_unlock(&q->lock);
 cancel_delayed_work_sync(&q->otg);
}
