"""Overlay for the normal RT9467 only. Leave both direct policies separate."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'drivers/q10'
def change(name,*pairs):
    f=p/name
    s=f.read_text()
    for before,after in pairs:
        assert s.count(before)==1,(name,before)
        s=s.replace(before,after)
    f.write_text(s)
change('q10_power.c',
 ('bool early,role_changing;', 'bool early,role_changing,early_auto;\n unsigned int reclass;\n unsigned long reclass_after;'))
change('reference.c',
 ('q->data_checks=q->fast_rounds=0;', 'q->data_checks=q->fast_rounds=0;\n q->reclass=q->reclass_after=0;'),
 ('static void sink_step(struct q10_power *q)', '''/* Only schedule BC1.2. No D+/D- request or direct promotion of a
 * non-standard supply. Neither a paused gadget nor a failed session
 * is evidence of a charger. Count even failed reads against the budget. */
static bool retry_unclassified(struct q10_power *q,int dp)
{
 if(!fast || !q->ready || mode==2 || q->raw<0 ||
    (q->raw!=0 && q->raw!=3 && q->raw!=6) || dp<0 || (dp&7)!=q->raw ||
    q->reclass>=2 || q->manual || q->tries || q->requested ||
    q->ref_fault || q->limit_fault || q->limits || q->cv_fault ||
    q->reprobing || q->usb_protected || q->data_checks || q->reset_pending ||
    q->role_changing || atomic_read(&q->edges))return false;
 if(!q->reclass_after){
  q->reclass_after=jiffies+(q->reclass?45:12)*HZ;
  return false;
 }
 if(time_before(jiffies,q->reclass_after))return false;
 q->reclass_after=0;
 q->reclass++;
 if(!fast_input(q) || snapshot(q) || q->vbus<4500000 || q->vbus>5500000 ||
    q->junction<0 || q->junction>600 || !fast_input(q) ||
    atomic_read(&q->edges))return false;
 dp=rd(q,0x13);
 if(dp<0 || (dp&7)!=q->raw)return false;
 /* One detection per retry, not a new three-retry sequence. */
 q->prep=0;q->retries=3;
 log_step(q,"bc12-late-recheck",0);
 phase(q,PREPARE,0);
 return true;
}

static void sink_step(struct q10_power *q)'''),
 ('  /* Allow a delayed fresh attempt', '  if(retry_unclassified(q,dp))return;\n  /* Allow a delayed fresh attempt'),
 ('if(fast && q->raw==4 && q->tries>=3', 'if(fast && mode!=2 && q->raw==4 && q->tries>=3'),
 ('if((!fast && !q->manual) || q->tries>=3)', '''/* Probe and BC1.2 can run before /init. Do not pulse until the
  * mounted configuration authorizes the default or UCI is ready. */
 if(!q->ready && !q->early_auto){phase(q,CHARGER,300);return;}
 if(mode==2 || (!fast && !q->manual) || q->tries>=3)'''),
 (' if(sysfs_streq(buf,"defer")){', ''' if(sysfs_streq(buf,"early-auto")){
  if(q->ready || !q->early || mode!=0 || !fast)goto out;
  q->early_auto=true;ret=0;goto wake;
 }
 if(sysfs_streq(buf,"defer")){'''),
 ('q->early=false;', 'q->early=q->early_auto=false;'),
 ('if(!fast && q->requested && port_reset', 'if((!fast || mode==2) && q->requested && port_reset'),
 ('if(!q->ready || !q->sw || q->owned || q->usb_role!=USB_ROLE_NONE ||', 'if(!q->ready || mode==2 || !q->sw || q->owned || q->usb_role!=USB_ROLE_NONE ||'),
 (' n+=sysfs_emit_at(buf,n,"sdp_checks=',r''' n+=sysfs_emit_at(buf,n,"early_auto=%d\nlate_bc12=%u\n",q->early_auto,q->reclass);
 n+=sysfs_emit_at(buf,n,"sdp_checks='''))
print('PASS Lab91 ordinary power overlay')
