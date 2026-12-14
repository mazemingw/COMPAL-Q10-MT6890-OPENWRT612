"""Fix device-memory debug dumping; add manual Q10 RF PMIC driver source."""
from pathlib import Path
import sys,shutil,re
ROOT=Path(__file__).resolve().parents[1]
kernel,out=map(Path,sys.argv[1:3])
directory=kernel/'drivers/misc/mediatek/ccci_util'
shutil.copyfile(ROOT/'port/modem1/q10-dump-copy.h',directory/'q10-dump-copy.h')
p=directory/'ccci_private_log.c';s=p.read_text()
s=s.replace('#include <linux/slab.h>','#include <linux/slab.h>\n#include <linux/io.h>\n#include "q10-dump-copy.h"')
for name,words in [('ccci_util_mem_dump',4),('ccci_util_cmpt_mem_dump',16)]:
 m=re.search(r'^void '+name+r'\([^;{}]*\)\s*\{',s,re.M);assert m
 depth=1;end=None
 for token in re.finditer(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|[{}]',s[m.end():],re.S):
  if token[0]=='{':depth+=1
  elif token[0]=='}':
   depth-=1
   if not depth:end=m.end()+token.end();break
 assert end
 fmt='%03X: '+' '.join(['%08X']*words)+'\\n'
 args=', '.join('row['+str(x)+']' for x in range(words))
 body='''
 u32 row[WORDS]; int offset, bytes;
 if (!start_addr || len <= 0) return;
 for (offset=0; offset<len; offset+=sizeof(row)) {
  bytes=min_t(int, len-offset, sizeof(row));
  memset(row, 0, sizeof(row));
  q10_dump_copy(row, (u8 *)start_addr+offset, bytes);
  ccci_dump_write(md_id, buf_type, 0, "FORMAT", offset, ARGS);
 }
'''.replace('WORDS',str(words)).replace('FORMAT',fmt).replace('ARGS',args)
 s=s[:m.end()]+body+'}'+s[end:]
p.write_text(s)
print('Prepared IO accessor dump copy; no ordinary memcpy reads from Device memory')
