/* Q10 Lab41. One owner for MTU3, RT9467, BC1.2, OTG and PE/QC.
 * The extcon callback can run in atomic context. Only enqueue work there.
 * The worker and all sysfs writers are serialized by q->lock. */
enum q10_phase { IDLE,PREPARE,CLASSIFY,CHARGER,VERIFY,TRACK,RECOVER,DATA,HOST,WAIT };
static const char *const phases[]={"idle","prepare","bc12","charger","verify","track","recover","data","host","wait"};
static void log_step(struct q10_power *q,const char *why,int rc)
{
 char *line=q->trace[q->trace_n++%ARRAY_SIZE(q->trace)];
 scnprintf(line,sizeof(q->trace[0]),"%lus #%u %s rc=%d cc=%d id=%d role=%d dp=%d mV=%d mA=%d",
   (unsigned long)ktime_get_boottime_seconds(),q->generation,why,rc,q->cc,
   !q->id_host,q->usb_role,q->raw,q->error?-1:q->vbus/1000,q->now_in);
 dev_info_ratelimited(&q->client->dev,"Lab41 %s\n",line);
}

static unsigned long boot_ms(void)
{
 return ktime_to_ms(ktime_get_boottime());
}
static void phase(struct q10_power *q,int p,int ms)
{
 if(p==CLASSIFY && !q->bc12_ms)q->bc12_ms=boot_ms();
 if(p==TRACK && !q->verified_ms)q->verified_ms=boot_ms();
 q->due=jiffies+msecs_to_jiffies(ms);
 if(q->phase!=p || q->phase_name!=phases[p]){
  q->phase=p;q->phase_name=phases[p];log_step(q,q->phase_name,0);
 }
}

static int get_id(struct q10_power *q)
{
 return q->edev?extcon_get_state(q->edev,EXTCON_USB_HOST):-ENODEV;
}
static int port_host(struct q10_power *q)
{
 return mode!=1 && q->sw && q->usb_role==USB_ROLE_HOST &&
  usb_role_switch_get_role(q->sw)==USB_ROLE_HOST &&
  get_id(q)==1 && cc_source(q)==1;
}
#include "fast.c"

static int apply_role(struct q10_power *q,int role)
{
 int rc;
 if(!q->sw)return -ENODEV;
 if(q->owned && role!=USB_ROLE_HOST)return -EBUSY;
 if(role==USB_ROLE_HOST && (get_id(q)!=1 || cc_source(q)!=1))return -EAGAIN;
 if(role==USB_ROLE_DEVICE && (get_id(q)!=0 || cc_source(q)!=2))return -EAGAIN;
 log_step(q,"role-start",role);
 WRITE_ONCE(q->role_changing,true);
 rc=usb_role_switch_set_role(q->sw,role);
 q->usb_role=usb_role_switch_get_role(q->sw);
 WRITE_ONCE(q->role_changing,false);
 if(!rc && q->usb_role!=role)rc=-EIO;
 log_step(q,"role-ack",rc);
 return rc;
}

/* GLO_023.040 0x82eb2c and the two 5.4.238 kernels 0x6dfa48.
 * None of these writes reset the running power IC. Never run the
 * compensation on an ADC error or a contradictory connected gauge. */
static int bare_power(struct q10_power *q)
{
 static const u8 sequence[]={0x49,0x32,0xb6,0x27,0x48,0x18,0x03,0xe2};
 int rc,close;
 if(q->gauge || q->held || q->owned || !q->regn || q->error || q->adc_error ||
    q->ts_raw<=256 || q->ts_raw>400 || q->junction<0 || q->junction>600 ||
    q->cc!=2 || q->id_host || get_id(q)!=0 || cc_source(q)!=2 || q->vbus<4300000 ||
    q->vbus>9900000)return -EAGAIN;
 {
  int pg=rd(q,0x50),ctrl=rd(q,1);
  if(pg<0 || (pg&0x90)!=0x80 || ctrl<0 || (ctrl&7))return -EAGAIN;
 }
 if(!q->bare_written){
  rc=i2c_smbus_write_i2c_block_data(q->client,0x70,sizeof(sequence),sequence);
  if(!rc)rc=i2c_smbus_write_byte_data(q->client,0x21,0xd8);
  close=i2c_smbus_write_byte_data(q->client,0x70,0);
  if(rc || close)return -EIO;
  q->bare_written=true;
 }
 if(cell_guard(q))return -EIO;
 rc=checked(q,2,0x1f,0x17);
 if(!rc){q->bare_init=true;if(!q->bare_ms)q->bare_ms=boot_ms();}
 return rc;
}
static int snapshot(struct q10_power *q)
{
 int err;
 q->sampled=0;
 err=refresh(q);
 if(err || q->adc_error || q->regn<=0 || q->ts_raw<=0 || q->ts_raw>400){
  q->absent_count=0;
  return err?err:-EIO;
 }
 if(q->ts_raw>256){
  if(q->gauge || q->seen_battery){
   q->presence=-1;q->absent_count=0;
   return -ENODATA;
  }
  if(q->absent_count<2)q->absent_count++;
  if(q->absent_count>=2){
   q->presence=0;
   if(!q->bare_init && q->cc==2 && !q->owned && !q->limits){
    err=bare_power(q);
    if(err){log_step(q,"bare-setup",err);return err;}
    log_step(q,"bare-power",0);
   }
  }
 }else{
  if(q->bare_written){q->presence=-1;return -ESTALE;}
  q->presence=1;q->seen_battery=true;q->absent_count=0;
 }
 q->ref_te=q->presence;
 return 0;
}

/* Called once in I2C probe, before registering any async callbacks.
 * A short REGN/TS check precedes the confirming full sample on bare boards.
 * A missing signal is unknown, never evidence that a battery is absent. */
static int probe_supply(struct q10_power *q)
{
 int pg,ts,regn;
 q->cc=cc_source(q);
 q->id_host=get_id(q);
 pg=rd(q,0x50);
 if(q->cc!=2 || q->id_host!=0 || pg<0 || (pg&0x90)!=0x80)return -EAGAIN;
 regn=adc(q,11);
 if(regn<=0)return -EIO;
 msleep(35);
 ts=adc(q,6);
 if(ts<=0 || ts>400)return -EIO;
 if(ts>256){
  if(q->gauge)return -ENODATA;
  q->absent_count=1;
 }
 return snapshot(q);
}

static int port_reset(struct q10_power *q,const char *why)
{
 int rc;
 q->armed=false;
 stop_otg(q,"disabled");
 if(q->owned)return -EIO;
 q->source_seen=false;
 rc=release_dpdm(q);
 if(rc)return rc;
 if(q->sw && (q->usb_role!=USB_ROLE_NONE || usb_role_switch_get_role(q->sw)!=USB_ROLE_NONE)){
  rc=apply_role(q,USB_ROLE_NONE);
  if(rc)return rc;
 }
 q->generation++;q->retries=q->bc_wait=q->prep=q->tries=q->good=0;
 q->raw=-1;q->manual=false;q->ref_fault=false;q->limit_fault=0;
 q->observed=-1;q->settle=0;q->sampled=0;q->bare_init=false;
 q->auto_limit=false;q->now_in=q->now_bat=0;
 q->next_sample=jiffies;
 q->recover_detect=0;
 phase(q,IDLE,0);log_step(q,why,0);
 return 0;
}

static void acknowledge_attach(struct q10_power *q)
{
 int rc;
 if(q->phase==IDLE)phase(q,PREPARE,0);
 if(q->phase!=PREPARE || time_before(jiffies,q->due))return;
 rc=apply_role(q,USB_ROLE_NONE);
 if(!rc)rc=restart_detection(q);
 if(!rc)return;
 log_step(q,"prepare-failed",rc);
 if(++q->prep<=5)phase(q,PREPARE,300);
 else{q->ref_fault=true;phase(q,WAIT,1000);}
}

static void classify(struct q10_power *q)
{
 int dp=rd(q,0x13),pg=rd(q,0x50),rc;
 if(dp<0 || pg<0 || !(pg&0x80)){phase(q,PREPARE,300);return;}
 q->raw=dp&7;
 if(q->raw==1 && ++q->bc_wait<=5){phase(q,CLASSIFY,300);return;}
 log_step(q,"classified",0);
 if((q->raw==3 || q->raw==6 || q->raw==0) && q->retries<3){
  q->retries++;
  rc=restart_detection(q);
  if(rc)phase(q,PREPARE,300);
  return;
 }
 q->detecting=false;
 if(q->raw==2 || q->raw==5){
  /* Do not expose the gadget to a still-high rail. */
  q->sampled=0;
  if(refresh(q) || q->vbus<4000000 || q->vbus>5500000){
   if(++q->prep<=5)phase(q,PREPARE,500);
   else phase(q,WAIT,1000);
   return;
  }
  if(!q->ready){phase(q,CLASSIFY,400);return;}
  if(mode==2){phase(q,WAIT,1000);return;}
  rc=apply_role(q,USB_ROLE_DEVICE);
  if(rc && ++q->prep<=5){phase(q,PREPARE,300);return;}
  phase(q,rc?WAIT:DATA,1000);return;
 }
 if(q->raw==4 || (q->raw==3 && q->manual)){
  q->ref_active=q->raw==4;
  phase(q,CHARGER,0);return;
 }
 /* Never send PE on an unclassified link. */
 phase(q,WAIT,1000);
}

static void sink_step(struct q10_power *q)
{
 int rc,dp;
 if(q->phase==IDLE || q->phase==PREPARE){acknowledge_attach(q);return;}
 if(time_before(jiffies,q->due))return;
 if(q->phase==CLASSIFY){classify(q);return;}
 if(q->phase==DATA || q->phase==WAIT){
  dp=rd(q,0x13);
  if(q->phase==WAIT && dp>=0 && (dp&7)!=q->raw &&
     ((dp&7)==2 || (dp&7)==4 || (dp&7)==5) && q->prep<=5){
   q->retries=0;phase(q,PREPARE,0);
  }else phase(q,q->phase,2000);
  return;
 }
 rc=snapshot(q);
 if(rc){
  if(q->requested || q->limits)throttle(q,"adc-or-presence",rc);
  else phase(q,CHARGER,1500);
  return;
 }
 if(q->phase==TRACK || q->phase==VERIFY || q->phase==RECOVER){
  monitor_fast(q);return;
 }
 if(q->phase!=CHARGER)return;
 if(q->presence<0){phase(q,CHARGER,300);return;}
 /* Revalidate residual high VBUS after a reboot without another pulse. */
 if(q->vbus>=8100000 && q->vbus<=9900000 && (q->raw==4 || (q->manual && q->raw==3 && q->presence==1)) && fast_input(q) &&
    (fast_battery(q) || (q->presence==0 && q->bare_init))){
  q->board=q->presence==0;q->requested=true;q->good=0;
  phase(q,VERIFY,1000);return;
 }
 if((!fast && !q->manual) || q->tries>=3){phase(q,WAIT,1500);return;}
 rc=request_fast(q);
 if(!rc)return;
 if(q->requested){throttle(q,"request-failed",rc);return;}
 if(rc!=-EAGAIN)log_step(q,"request-io",rc);
 phase(q,CHARGER,3000);
}

static void host_step(struct q10_power *q)
{
 int rc,ctrl;
 if(q->phase==WAIT || time_before(jiffies,q->due))return;
 if(q->owned){
  ctrl=rd(q,1);
  if(ctrl<0 || !(ctrl&1)){
   stop_otg(q,"boost-off");phase(q,WAIT,1000);
  }
  return;
 }
 if(mode==1 || q->presence!=1 || q->bare_written){phase(q,WAIT,1000);return;}
 rc=rd(q,0x50);
 if(rc<0 || (rc&0x80)){
  if(++q->prep<=5){phase(q,HOST,100);return;}
  stop_otg(q,"input-or-busy");phase(q,WAIT,1000);return;
 }
 if(q->usb_role!=USB_ROLE_HOST){
  if(checked(q,0x12,0x80,0)){phase(q,WAIT,1000);return;}
  q->detecting=true;
  rc=apply_role(q,USB_ROLE_HOST);
  if(rc){
   if(checked(q,0x12,0x80,0x80)==0)q->detecting=false;
   note_otg(q,"host-failed");phase(q,WAIT,1000);return;
  }
  q->armed=true;
 }
 /* No pending detector once USBCHGEN is confirmed clear. */
 q->detecting=false;
 start_otg(q);
 q->detecting=true;
 if(!q->owned && !q->source_seen && ++q->prep<2){phase(q,HOST,100);return;}
 phase(q,q->owned && !q->disabling?HOST:WAIT,0);
}


static void ref_work(struct work_struct *work)
{
 struct q10_power *q=container_of(to_delayed_work(work),struct q10_power,supply);
 struct device_node *np;
 int cc,id,pg,key,rc,edges;
 mutex_lock(&q->lock);
 if(q->stopping || q->suspended)goto done;
 edges=atomic_xchg(&q->edges,0);
 if(edges || q->observed<0 || !q->cv_due || time_after_eq(jiffies,q->cv_due)){
  cell_guard(q);
  q->cv_due=jiffies+5*HZ;
 }
 cc=cc_source(q);id=get_id(q);pg=rd(q,0x50);
 q->cc=cc;q->id_host=id;
 if(q->disabling || q->reset_pending || cc<0 || id<0 || pg<0){
  if(q->owned || q->disabling || q->reset_pending){
   q->reset_pending=port_reset(q,"signal-loss")!=0;
  }else if(q->limits || q->requested)throttle(q,"port-read",-EIO);
  else if(q->usb_role==USB_ROLE_DEVICE && cc==0)q->reset_pending=port_reset(q,"detach")!=0;
  goto again;
 }
 /* Suppress charger/VBUS notifications caused by our own boost.
  * Detect a fast unplug/replug even if we missed the low sample. */
 key=cc*4+id*2+(cc==2 && !!(pg&0x80));
 if(q->observed!=key || (edges && cc==2 && q->observed==key)){
  if(q->observed>=0 && port_reset(q,"cable")){
   q->reset_pending=true;goto again;
  }
  q->observed=key;q->settle=0;
  q->stable_after=jiffies+msecs_to_jiffies(q->booted && !(cc==2 && !id && (pg&0x80))?500:100);
  q->booted=false;
 }
 if(time_before(jiffies,q->stable_after))goto again;
 if((q->presence<0 || (!q->presence && !q->bare_init && cc==2 && !id && (pg&0x80))) &&
    time_after_eq(jiffies,q->next_sample) && !q->owned && !q->requested){
  rc=snapshot(q);
  q->next_sample=jiffies+msecs_to_jiffies(rc?1500:150);
 }
 /* No role calls during MTU3 registration. BC1.2 can start before /init.
  * Boost and gadget connection are still gated on userspace readiness. */
 if(!q10_mtu3_ready())goto again;
 if(!q->controller_ms)q->controller_ms=boot_ms();
 if(!q->ready && (!q->early || cc!=2 || id || !(pg&0x80)))goto again;
 if(!q->sw){
  np=of_find_node_by_path("/usb@11201000");
  if(np){
   q->sw=usb_role_switch_find_by_fwnode(of_fwnode_handle(np));
   of_node_put(np);
  }
  if(!q->sw)goto again;
  q->usb_role=usb_role_switch_get_role(q->sw);
 }
 if(cc==1 && id==1 && q->presence>=0)host_step(q);
 else if(cc==2 && !id && (pg&0x80))sink_step(q);
 else if(!q->owned)note_otg(q,cc==2?"sink":cc?"role-mismatch":"waiting");
again:
 if(!q->stopping)
  schedule_delayed_work(&q->supply,msecs_to_jiffies(q->owned?80:150));
done:
 mutex_unlock(&q->lock);
}

static void edge(struct q10_power *q)
{
 if(!READ_ONCE(q->stopping)){
  atomic_inc(&q->edges);
  mod_delayed_work(system_wq,&q->supply,0);
 }
}
static int cable_event(struct notifier_block *nb,unsigned long event,void *ptr)
{
 struct q10_power *q=container_of(nb,struct q10_power,cable_nb);
 edge(q);return NOTIFY_OK;
}
static void port_event(struct power_supply *psy)
{
 edge(power_supply_get_drvdata(psy));
}
static ssize_t port_show(struct device *dev,struct device_attribute *a,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int n,i;
 if(READ_ONCE(q->role_changing) || !mutex_trylock(&q->lock))
  return sysfs_emit(buf,"busy=1\nphase=busy\n");
 n=sysfs_emit(buf,"generation=%u\nready=%d\nswitch=%d\nrole=%s\ncc=%d\niddig=%d\npresence=%d\nbare_power=%d\nphase=%s\nraw=%d\nrechecks=%d\nrequests=%d\nbusy=%d\nverified=%d\n",
 q->generation,q->ready,!!q->sw,usb_role_string(q->usb_role),q->cc,q->id_host<0?-1:!q->id_host,
 q->presence,q->bare_init,q->phase_name,q->raw,q->retries,q->tries,
 q->phase==PREPARE || q->phase==CLASSIFY || q->phase==VERIFY || q->phase==RECOVER,q->fast_verified);
 n+=sysfs_emit_at(buf,n,"probe_done_ms=%lu\nprobe_presence=%d\nprobe_rc=%d\nbare_ms=%lu\ncontroller_ms=%lu\nmtu3_ready=%d\n",
 q->probe_done_ms,q->probe_presence,q->probe_rc,q->bare_ms,q->controller_ms,q10_mtu3_ready());
 n+=sysfs_emit_at(buf,n,"builtin=1\nearly=%d\nprobe_ms=%lu\nbc12_ms=%lu\nrequest_ms=%lu\nverified_ms=%lu\nsupply_ok=%d\n",
 q->early,q->probe_ms,q->bc12_ms,q->request_ms,q->verified_ms,
 q->presence==0 && q->bare_init && q->requested && q->fast_verified && q->phase==TRACK &&
 !q->error && !q->adc_error && !q->suspended && q->vbus>=8100000 && q->vbus<=9900000 &&
 q->sampled && time_before(jiffies,q->sampled+5*HZ) && !atomic_read(&q->edges) && fast_input(q));
 n+=sysfs_emit_at(buf,n,"last_drop=%s\nlast_errno=%d\ndrops=%u\nadc_ch=%d\nadc_step=%d\nadc_ctrl=%d\nadc_errno=%d\nadc_retries=%d\nlimit_error=%d\ntrial_s=%lu\nauto_limit=%d\n",
 q->drop,q->last_errno,q->drop_count,q->adc_channel,q->adc_stage,q->adc_ctrl,q->adc_errno,q->adc_retries,q->limit_fault,
 q->trial_end && time_before(jiffies,q->trial_end)?(q->trial_end-jiffies+HZ-1)/HZ:0,q->auto_limit);
 for(i=max(0,q->trace_n-(int)ARRAY_SIZE(q->trace));i<q->trace_n;i++)
  n+=sysfs_emit_at(buf,n,"event=%s\n",q->trace[i%ARRAY_SIZE(q->trace)]);
 mutex_unlock(&q->lock);
 return n;
}
static DEVICE_ATTR_RO(port);
static ssize_t negotiate_store(struct device *dev,struct device_attribute *a,const char *buf,size_t count)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int newmode,newfast,ret=-EAGAIN;
 char tail;
 bool bare=sysfs_streq(buf,"board");
 mutex_lock(&q->lock);
 if(q->stopping || q->suspended)goto out;
 if(sysfs_streq(buf,"defer")){
  if(q->ready)goto out;
  q->early=false;
  if(port_reset(q,"config-defer"))q->reset_pending=true;
  ret=0;goto wake;
 }
 if(sscanf(buf,"ready %d %d %c",&newmode,&newfast,&tail)==2 &&
    newmode>=0 && newmode<=2 && (newfast==0 || newfast==1)){
  if(q->ready && (mode!=newmode || fast!=newfast)){ret=-EBUSY;goto out;}
  mode=newmode;fast=newfast;
  if(!fast && q->requested && port_reset(q,"fast-disabled"))q->reset_pending=true;
  q->ready=true;ret=0;goto wake;
 }
 if(!bare && !sysfs_streq(buf,"retry")){ret=-EINVAL;goto out;}
 if(!q->ready || !q->sw || q->owned || q->usb_role!=USB_ROLE_NONE ||
    q->cc!=2 || q->id_host || get_id(q)!=0 || cc_source(q)!=2 ||
    q->presence!=(bare?0:1) || q->trial_end || q->limits || q->requested ||
    (q->phase!=WAIT && q->phase!=CHARGER))goto out;
 if(release_dpdm(q))goto out;
 q->manual=true;q->prep=0;q->retries=0;q->tries=0;
 q->ref_fault=false;phase(q,PREPARE,0);ret=0;
wake:
 mod_delayed_work(system_wq,&q->supply,0);
out:
 mutex_unlock(&q->lock);return ret?ret:count;
}
static DEVICE_ATTR_WO(negotiate);
static void ref_exit(struct q10_power *q)
{
 mutex_lock(&q->lock);
 WRITE_ONCE(q->stopping,true);
 port_reset(q,"shutdown");
 if(q->sw){usb_role_switch_put(q->sw);q->sw=NULL;}
 mutex_unlock(&q->lock);
 cancel_delayed_work_sync(&q->supply);
}
