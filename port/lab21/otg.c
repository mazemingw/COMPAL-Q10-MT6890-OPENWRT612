// SPDX-License-Identifier: GPL-2.0-only
/* SGM7220 reg 9[7:6] -> RT9467 regulator, as in the 4.19.205 image.
 * Host selection is local to Q10; this board driver polls CC in place
 * of the reference IRQ. q->lock also serializes the charger path. */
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
 dev_info_ratelimited(&q->client->dev,"Lab21 OTG %s\n",reason);
}

/* A failed I2C acknowledgement is ambiguous. Restore only after
 * OPA_MODE has been cleared and read back. */
static void stop_otg(struct q10_power *q, const char *reason)
{
 if (q->owned) {
  if (checked(q,1,3,0) || checked(q,5,0xfc,q->old_cv) ||
      checked(q,10,0xff,q->old_limit)) {
   q->disabling=true;
   note_otg(q,"shutdown-error");
   return;
  }
  q->owned=false;
  q->disabling=false;
  q->sampled=0;
 }
 note_otg(q,reason);
}

static void start_otg(struct q10_power *q)
{
 int cv,lim,ctrl,power;
 if (q->ref_active && ref_restore(q)) {
  note_otg(q,"input-or-busy");
  return;
 }
 if (q->detecting || q->requested || q->board) {
  note_otg(q,"input-or-busy");
  return;
 }
 ctrl=rd(q,1);
 power=rd(q,0x50);
 cv=rd(q,5);
 lim=rd(q,10);
 if (ctrl<0 || power<0 || cv<0 || lim<0) {
  note_otg(q,"i2c-error");
  return;
 }
 /* Never drive a port already supplied from an external source. */
 if ((ctrl&5) || (power&0x80)) {
  note_otg(q,"input-or-busy");
  return;
 }
 q->source_seen=true;
 q->old_cv=cv;
 q->old_limit=lim;
 q->owned=true;
 q->sampled=0;
 /* Use the reference post-reset VOTGBST field without resetting the
  * whole charger. Probe writes 0x5a (LBP enabled, OLP code 2).
  * otg_of_parse_cb clears OTG_PIN_EN. Regulator enable uses bit 0. */
 if (checked(q,5,0xfc,0x64) || checked(q,10,0xff,0x5a)) {
  stop_otg(q,"config-error");
  return;
 }
 if (cc_source(q)!=1) {
  stop_otg(q,"role-changed");
  return;
 }
 if (checked(q,1,3,1)) {
  stop_otg(q,"enable-error");
  return;
 }
 if (cc_source(q)!=1) {
  stop_otg(q,"role-changed");
  return;
 }
 note_otg(q,"on");
}

static void otg_work(struct work_struct *work)
{
 struct q10_power *q=container_of(to_delayed_work(work),struct q10_power,otg);
 int role;
 mutex_lock(&q->lock);
 if (!q->armed || q->stopping) {
  q->source_seen=false;
  stop_otg(q,"disabled");
 } else if (q->disabling) {
  stop_otg(q,"disabled");
 } else {
  role=cc_source(q);
  if (role<0) {
   /* A failed read is not an attach or detach event. */
   if (role==-ENODEV) stop_otg(q,"cc-error");
   else if (!q->owned) note_otg(q,"cc-error");
  } else if (role!=1) {
   q->source_seen=false;
   stop_otg(q,role==2?"sink":role?"accessory":"waiting");
  } else if (!q->source_seen) {
   start_otg(q);
  }
 }
 if (!q->stopping && (q->armed || q->owned))
  schedule_delayed_work(&q->otg,msecs_to_jiffies(80));
 mutex_unlock(&q->lock);
}

/* Read control bits on demand only. Never read clear-on-read IRQs,
 * poll VBUS, or attempt to re-enable a tripped regulator. */
static ssize_t otg_show(struct device *dev,struct device_attribute *a,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 const char *state;
 int ctrl,lim,cv;
 ssize_t n;
 mutex_lock(&q->lock);
 state=q->reason?q->reason:"disabled";
 ctrl=rd(q,1);
 lim=rd(q,10);
 cv=rd(q,5);
 if (q->owned && !q->disabling)
  state=ctrl<0?"i2c-error":(ctrl&3)==1?"on":"boost-off";
 n=sysfs_emit(buf,"state=%s\ncontrol=opa_mode\nctrl=%d\nlimit=%d\ncv=%d\n",state,ctrl,lim,cv);
 if (q->owned && !q->disabling && lim==0x5a && cv>=0 && (cv&0xfc)==0x64)
  n+=sysfs_emit_at(buf,n,"lbp_mv=2800\nolp_ma=1100\ntarget_uv=5050000\n");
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
 if (q->armed!=arm) {
  q->armed=arm;
  q->source_seen=false;
  if (!arm) stop_otg(q,"disabled");
  mod_delayed_work(system_wq,&q->otg,0);
 }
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
