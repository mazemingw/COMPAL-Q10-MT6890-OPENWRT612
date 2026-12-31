"""Clamp only the original P16 DT. Never invent a new MCUPM index."""
import sys
from pathlib import Path
d=Path(sys.argv[1])
def edit(file,*pairs):
    p=d/file
    s=p.read_text()
    for old,new in pairs:
        assert s.count(old)==1,old
        s=s.replace(old,new)
    p.write_text(s)
edit('steps.h',
 ('#define NORMAL_IDX 6', '''#define P16_TOP 5U
static bool p16_limit;
#define NORMAL_IDX 6'''),
 ('if (index>=N_OPPS || index>maximum)', 'if (index>=N_OPPS || index>maximum || (p16_limit && index>P16_TOP))'),
 ('static const u8 order[]={NORMAL_IDX,CHECK_IDX,NORMAL_IDX};','''const u8 order[]={p16_limit?4:NORMAL_IDX,p16_limit?P16_TOP:CHECK_IDX,p16_limit?4:NORMAL_IDX};'''),
 ('switch_index(order[i],CHECK_IDX)','switch_index(order[i],p16_limit?P16_TOP:CHECK_IDX)'))
edit('q10_dvfs.c',
 ('if (t>=65000) return NORMAL_IDX;', 'if (t>=65000) return min(boot_max,(unsigned int)NORMAL_IDX);'),
 (' if (ceiling<CHECK_IDX || ceiling>=N_OPPS) return -EINVAL;', '''#ifndef Q10_SIM
 {
  struct device_node *np=of_find_node_by_path("/i2c@11c44000/charger@5b");
  if (!np) return -ENODEV;
  p16_limit=of_device_is_compatible(np,"compal,q10-rt9467-p16legacy");
  if (!p16_limit && !of_device_is_compatible(np,"compal,q10-rt9467-p16-lab37") &&
      !of_device_is_compatible(np,"compal,q10-rt9467-telemetry")) {
   of_node_put(np);
   return -ENODEV;
  }
  of_node_put(np);
 }
#endif
 if (p16_limit) {
  if (rates[P16_TOP]>1000000 || rates[P16_TOP+1]<=1000000 || ceiling<P16_TOP)
   return -EINVAL;
  ceiling=P16_TOP;
  pr_info("q10-dvfs: P16 hard cap %u kHz\\n",rates[ceiling]);
 } else if (ceiling<CHECK_IDX || ceiling>=N_OPPS) return -EINVAL;'''))
print('PASS P16 CPUFreq hard cap overlay')
