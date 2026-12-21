"""Instrument Lab11 without changing its power limits or rearming policy."""
from pathlib import Path
import sys
src=Path(__file__).resolve().parent.parent/'lab11'
dst=Path(sys.argv[1])
dst.mkdir(exist_ok=True)
def edit(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
s=(src/'otg.c').read_text()
edit('Lab11 OTG %s, VBUS %d uV','Lab11D OTG %s, output_after_action_uv=%d')
edit('  return "boost-fault";','''  if (e&0x80) return "boost-overload";
  if (e&0x40) return "boost-mid-ov";
  if (e&0x20) return "boost-bat-uv";
  if (f&0xf0) return "charger-fault";
  if (p&0x10) return "thermal-regulation";
  if (!(m&1)) return "boost-off";
  return "boost-fault";''')
edit('  if (raw<190 || raw>210) return "voltage-fault";','''  q->fault_adc=raw;
  if (raw<0) return "adc-error";
  if (raw<190) return "vbus-low";
  if (raw>210) return "vbus-high";''')
edit(' m=rd(q,1);p=rd(q,0x50);f=rd(q,0x51);e=rd(q,0x55);',''' m=rd(q,1);p=rd(q,0x50);f=rd(q,0x51);e=rd(q,0x55);
 q->fault_ctl=m;q->fault_stat=p;q->fault_reg=f;q->fault_irq=e;''')
edit(' if (!q->owned) {\n  msleep(40);',''' q->fault_adc=q->fault_ctl=q->fault_stat=q->fault_reg=q->fault_irq=-9999;
 if (!q->owned) {
  msleep(40);''')
edit('  q->latched=true;\n  stop_otg(q,err);',r'''  int last=q->out_uv;
  q->latched=true;
  stop_otg(q,err);
  /* Only report readings already acquired. Never delay shutdown for diagnostics.
   * -9999 means the corresponding sample wasn't taken on the faulting pass. */
  dev_warn(&q->client->dev,"Lab11D stop=%s prev_output_uv=%d adc_raw=%d sample_uv=%d ctrl=%d stat=%d fault=%d irq=%d cached_vbat_uv=%d ntc_mc=%d tj_decic=%d refresh_err=%d\n",
   err,last,q->fault_adc,q->fault_adc>=0?q->fault_adc*25000:-1,q->fault_ctl,
   q->fault_stat,q->fault_reg,q->fault_irq,q->vbat,q->ntc_mc,q->junction,q->error);''')
edit('    q->reason?q->reason:"disabled",q->out_uv,q->latched);',r'''    q->reason?q->reason:"disabled",q->out_uv,q->latched);
 if (q->latched)
  n+=sysfs_emit_at(buf,n,"adc_raw=%d\nctrl=%d\nstat=%d\nfault=%d\nirq=%d\n",
    q->fault_adc,q->fault_ctl,q->fault_stat,q->fault_reg,q->fault_irq);''')
(dst/'otg.c').write_text(s)
fields=' int fault_adc,fault_ctl,fault_stat,fault_reg,fault_irq;'
s=(src/'module.sh').read_text().split('mkdir host\n')[0]
edit('out=$PWD/out/lab11','out=$PWD/out/lab11-diag')
edit('k=$(cat "$out/tree")','k=$(cat out/lab10/tree)\ncmp "$k/.config" out/lab11/config')
edit('cp port/lab11/otg.c','cp "$out/otg.c"')
edit(' int out_uv;',fields+'\n int out_uv;')
(dst/'module.sh').write_text(s)
s=(src/'test-otg.c').read_text()
edit(' int out_uv;',fields+'\n int out_uv;')
edit('#define dev_warn(...) ((void)0)','#define dev_warn(d,...) printf(__VA_ARGS__)\n#define sysfs_emit_at(b,n,...) sprintf((b)+(n),__VA_ARGS__)')
edit('char text[128];','char text[512];')
edit(' puts("PASS OTG',r''' on();reg[1]=0x10;tick();off();assert(!strcmp(q.reason,"boost-off") && q.fault_irq==0 && q.fault_adc==-9999);
 for(int i=0;i<3;i++){
  on();jiffies+=1200;out_raw=i==0?-110:i==1?189:211;tick();off();
  assert(!strcmp(q.reason,i==0?"adc-error":i==1?"vbus-low":"vbus-high"));
  assert(q.fault_adc==out_raw);
  otg_show(&charger.dev,NULL,text);assert(strstr(text,"output_uv=0\nlatched=1\nadc_raw="));
 }
 on();reg[0x55]=128;tick();off();assert(!strcmp(q.reason,"boost-overload"));
 puts("PASS OTG''')
(dst/'test-otg.c').write_text(s)

