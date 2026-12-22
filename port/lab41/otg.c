// SPDX-License-Identifier: GPL-2.0-only
/* IDDIG plus SGM7220 source authorization. q->lock excludes BC1.2. */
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
 dev_info_ratelimited(&q->client->dev,"Lab41 OTG %s\n",reason);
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
 if (port_host(q)!=1) {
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
 /* Use the 5.00 V extcon target without resetting the
  * whole charger. Probe writes 0x5a (LBP enabled, OLP code 2).
  * otg_of_parse_cb clears OTG_PIN_EN. Regulator enable uses bit 0. */
 if (checked(q,5,0xfc,0x5c) || checked(q,10,0xff,0x5a)) {
  stop_otg(q,"config-error");
  return;
 }
 if (port_host(q)!=1) {
  stop_otg(q,"role-changed");
  return;
 }
 power=rd(q,0x50);
 if (power<0 || (power&0x80) || checked(q,1,3,1)) {
  stop_otg(q,"enable-error");
  return;
 }
 if (port_host(q)!=1) {
  stop_otg(q,"role-changed");
  return;
 }
 note_otg(q,"on");
}

static ssize_t otg_show(struct device *dev,struct device_attribute *a,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 const char *state;
 int ctrl,lim,cv;
 ssize_t n;
 if(READ_ONCE(q->role_changing) || !mutex_trylock(&q->lock))
  return sysfs_emit(buf,"state=busy\n");
 state=q->reason?q->reason:"disabled";
 ctrl=rd(q,1);
 lim=rd(q,10);
 cv=rd(q,5);
 if (q->owned && !q->disabling)
  state=ctrl<0?"i2c-error":(ctrl&3)==1?"on":"boost-off";
 n=sysfs_emit(buf,"state=%s\ncontrol=opa_mode\nctrl=%d\nlimit=%d\ncv=%d\n",state,ctrl,lim,cv);
 if (q->owned && !q->disabling && lim==0x5a && cv>=0 && (cv&0xfc)==0x5c)
  n+=sysfs_emit_at(buf,n,"lbp_mv=2800\nolp_ma=1100\ntarget_uv=5000000\n");
 mutex_unlock(&q->lock);
 return n;
}

static DEVICE_ATTR_RO(otg);
