"""Exercise the real bounded LK reader with malformed tags and boundary reads."""
from pathlib import Path
import argparse, subprocess, tempfile, json
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
source=r'''
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
typedef uint8_t u8; typedef uint32_t u32;
#include "q10_devinfo.h"
int main(void) {
 u8 tag[1208]={0}, dst[1200]; size_t n=999;
 assert(q10_devinfo_validate(NULL,0,&n)==-EINVAL);
 for(size_t len=0;len<4;len++) assert(q10_devinfo_validate(tag,len,&n)==-EINVAL);
 for(unsigned count=0;count<=301;count++) {
  tag[0]=count&255;tag[1]=count>>8;
  size_t len=4+count*4;
  int r=q10_devinfo_validate(tag,len,&n);
  if(count && count<=300) { assert(r==0 && n==count*4); assert(q10_devinfo_validate(tag,len-1,&n)==-EINVAL); assert(q10_devinfo_validate(tag,len+1,&n)==-EINVAL); }
  else assert(r==-EINVAL);
 }
 memset(tag,255,4); assert(q10_devinfo_validate(tag,sizeof(tag),&n)==-EINVAL);
 for(unsigned size=0;size<=1200;size+=4) {
  for(unsigned off=0;off<=size+1;off++) {
   for(size_t bytes=0;bytes<=8;bytes++) {
    int r=q10_devinfo_copy(tag,size,off,dst,bytes);
    assert((r==0)==(off<=size && bytes<=size-off));
   }
  }
  assert(q10_devinfo_copy(tag,size,UINT32_MAX,dst,1)==-EINVAL);
  assert(q10_devinfo_copy(tag,size,1,dst,SIZE_MAX)==-EINVAL);
 }
 return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);(d/'test.c').write_text(source);exe=d/'test'
 subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I',str(ROOT/'port/radio1'),str(d/'test.c'),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
a.output.write_text(json.dumps({'passed':True,'actual_production_header':True,'count_cases':302,'address_sanitizer':True,'undefined_sanitizer':True,'boundary_reads':True,'truncation_oversize_and_integer_wrap_rejected':True},indent=2)+'\n')
print('Q10_DEVINFO_HOST_TEST_PASS')
