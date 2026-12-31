"""Build 5 V P16 and Lab37-only DPDM ownership."""
from pathlib import Path
import sys
base=Path(sys.argv[1])/'drivers/q10'
p=base/'p16-power.c'
s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub(s[s.index('/* P16 supply'):s.index('#include')], '/* Direct-only RT9467 policy. No OTG boost. */\n')
sub('#include "direct-role.h"', '#include "direct-role.h"\n#include "usb-board.h"')
sub(' bool lab37, ready, failed;', ''' bool lab37, ready, failed, probing, verified, done;
 bool base_ok, compensated, overridden, te_changed, window_fault, started;
 int sink_mv, vsys_mv, regn_mv, ctrl2, presence, base_rc, initial_ctrl, old_te, saved_limit;
 unsigned long check_due;''')
sub(s[s.index('static bool p16_sink'):s.index('static struct direct_sample sample_port')], '')
sub('/* Called with q->lock held.', '#include "direct-base.inc"\n#include "direct-sink.inc"\n\n/* Called with q->lock held.')
sub(' direct_step(q);', ''' if(!q->check_due || time_after_eq(jiffies,q->check_due) ||
    (q->overridden && !dc_sink(q))){
  dc_update(q);
  q->check_due=jiffies+HZ;
 }
 if(q10_mtu3_ready() && q->sw){
  if(!q->lab37 && q->mode==DIRECT_AUTO && q->base_ok &&
     q->input.cc==2 && !q->input.id && dc_dcp(q)){
   q->reason=q->overridden?"margin-3a":"dcp-5v";
   if(usb_role_switch_get_role(q->sw)!=USB_ROLE_NONE)
    q->role_rc=usb_role_switch_set_role(q->sw,USB_ROLE_NONE);
  }else if(!q->lab37 || !own_supply(q))direct_step(q);
  else if(usb_role_switch_get_role(q->sw)!=USB_ROLE_NONE)
   q->role_rc=usb_role_switch_set_role(q->sw,USB_ROLE_NONE);
 }else if(q->verified || q->requested || q->detecting){
  /* Before late_initcall there is no switch. Continue monitoring. */
  q->probing=true;
  if(!q10_mtu3_ready())own_supply(q);
  else sink_exit(q,"controller-missing");
  q->probing=false;
 }''')
sub('q->stable?msecs_to_jiffies(250):HZ','(q->stable || q->requested || !q->sw)?msecs_to_jiffies(250):HZ')
sub(' q->ready=true;', ''' if(mode!=DIRECT_AUTO && (release_dpdm(q) || dc_normal_limit(q))){
  mutex_unlock(&q->lock);
  return -EIO;
 }
 q->ready=true;''')
sub('role_rc=%d\\n",','role_rc=%d\\ninput_only=1\\nsupply_ok=%d\\nsink_mv=%d\\nbase_ok=%d\\nbase_rc=%d\\nqc_verified=%d\\nstrategy=%s\\nvsys_mv=%d\\nregn_mv=%d\\nctrl2=%d\\ninitial_ctrl=%d\\nmargin=%d\\ncompensated=%d\\n",')
sub('q->input.pg,q->input.ctrl,q->role_rc);','q->input.pg,q->input.ctrl,q->role_rc,q->verified,q->sink_mv,q->base_ok,q->base_rc,q->verified,q->lab37?"official54":"margin419",q->vsys_mv,q->regn_mv,q->ctrl2,q->initial_ctrl,q->overridden,q->compensated);')
sub('&dev_attr_negotiate.attr,&dev_attr_source.attr,','')
sub(' q->host_mv=-1;', ''' q->host_mv=q->sink_mv=q->vsys_mv=q->regn_mv=q->ctrl2=q->presence=-1;
 q->initial_ctrl=rd(q,2);
 q->base_rc=-EAGAIN;
''')
sub(' i2c_set_clientdata(c,q);ret=', ''' dc_update(q);
 if(q->lab37 && q->base_ok)probe_supply_only(q);
 i2c_set_clientdata(c,q);ret=''')
sub(' if(!q->sw){\n  np=', ' if(!q->sw && q10_mtu3_ready()){\n  np=')
sub(' if (want==USB_ROLE_HOST && q->cv_fault)', ''' if (want==USB_ROLE_DEVICE) {
  int raw=adc(q,1);
  q->input=sample_port(q);
  if (raw<180 || raw>220 || q->input.cc!=2 || q->input.id ||
      q->input.pg<0 || (q->input.pg&0x90)!=0x80 ||
      q->input.ctrl<0 || (q->input.ctrl&7)) {
   want=USB_ROLE_NONE;
   q->reason="input-range";
  }
 }
 if (want==USB_ROLE_HOST && q->cv_fault)''')
sub('static int cc_source(struct q10_power *q)','static int cc_reg(struct q10_power *q,u8 reg)')
sub('read_byte_data(cc, 9)','read_byte_data(cc, reg)')
sub('return s < 0 ? s : s >> 6;', '''return s;
}
static int cc_source(struct q10_power *q)
{
 int s=cc_reg(q,9);
 return s<0?s:s>>6;''')
sub(r'presence=-1\n',r'presence=%d\n')
sub('q->lab37?"lab37":"lab73",q->ready,','q->lab37?"lab37":"lab73",q->ready,q->presence,')
sub(' q->stopped=true;', ''' q->stopped=true;
 dc_drop(q,-ESHUTDOWN);''')
sub(' q->ready=true;', ' q->check_due=0;\n q->ready=true;')
(base/'direct-base.inc').write_bytes(Path(__file__).with_name('direct-base.inc').read_bytes())
p.write_bytes(s.encode())
(base/'direct-sink.inc').write_bytes(Path(__file__).with_name('direct-sink.inc').read_bytes())
print('PASS P16 margin419 and Lab37 official54 overlay')
