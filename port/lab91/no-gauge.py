"""Lab91 boards have no optional I2C4 fuel gauge."""
from pathlib import Path
import sys
base=Path(sys.argv[1])/'drivers/q10'
f=base/'policy.c'
s=f.read_text()
s=s[:s.index('/* Q10 I2C4 optional BQ27426')]+s[s.index('static void exit_policy'):]
s=s.replace(' if(q->gauge)i2c_unregister_device(q->gauge);\n','')
assert 'gauge' not in s
f.write_text(s)
f=base/'q10_power.c'
s=f.read_text()
for v in ('struct i2c_client *gauge;', 'static void gauge_sample(struct q10_power *,char *,int *);\n','  gauge_sample(q,buf,&ret);\n',' find_gauge(q);\n'):
    assert s.count(v)==1
    s=s.replace(v,'')
assert 'gauge' not in s
f.write_text(s)
print('PASS ordinary voltage estimate only, no optional fuel gauge I2C probe')
