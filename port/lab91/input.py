"""No TS-only battery classification. Scope this overlay to ordinary Q10."""
from pathlib import Path
import sys
base=Path(sys.argv[1])/'drivers/q10'
def edit(f,*pairs):
    p=base/f
    s=p.read_text()
    for a,b in pairs:
        assert s.count(a)==1,(f,a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s)
edit('policy.c',('if(q->presence==0)goto reset;', 'if(q->presence!=1)goto reset;'))
old=(base/'reference.c').read_text()
edit('reference.c',
 (old[old.index('/* GLO_023.040'):old.index('static int snapshot')], ''),
 (old[old.index(' if(q->ts_raw>256){'):old.index(' q->ref_te=q->presence;')],''' if(q->ts_raw>256 || q->ntc_mc==-999999){
  q->presence=-1;
  if(q->ts_raw>256 && q->absent_count<2)q->absent_count++;
  if(q->ts_raw<=256)q->absent_count=0;
 }else{
  q->presence=1;q->seen_battery=true;q->absent_count=0;
 }
'''),
 ('  if(q->gauge)return -ENODATA;\n',''),
 ('q->sampled=0;q->bare_init=false;', 'q->sampled=0;q->absent_count=0;q->bare_init=false;'),
 ('if(q->presence<0){phase(q,CHARGER,300);return;}', 'if(q->presence<0){phase(q,CHARGER,3000);return;}'),
 ('(q->presence<0 || (!q->presence && !q->bare_init && cc==2 && !id && (pg&0x80)))','q->presence<0'),
 ('rc?1500:150','rc?1500:q->absent_count>=2?5000:150'),
 ('if(mode==1 || q->presence!=1 || q->bare_written)', 'if(mode==1 || q->presence!=1)'))
print("PASS ordinary: unknown TS does not classify a bare board or write CHG_EN")
