"""Exercise production IO-copy code, including the actual 12-byte MMIO tail."""
from pathlib import Path
import sys,tempfile,subprocess,json
ROOT=Path(__file__).resolve().parents[1]
kernel,out=map(Path,sys.argv[1:3])
header=kernel/'drivers/misc/mediatek/ccci_util/q10-dump-copy.h'
assert header.read_bytes()==(ROOT/'port/modem1/q10-dump-copy.h').read_bytes()
source=r'''
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t u8;typedef uint32_t u32;
#define __iomem
static const u8 *begin,*end;static int words,bytes;
static u32 readl(const void *p){u32 v;assert(!((uintptr_t)p&3));assert((const u8*)p>=begin&&(const u8*)p+4<=end);memcpy(&v,p,4);words++;return v;}
static u8 readb(const void *p){assert((const u8*)p>=begin&&(const u8*)p<end);bytes++;return *(const u8*)p;}
#include "q10-dump-copy.h"
int main(void){
 for(int align=0;align<8;align++)for(int n=0;n<=130;n++){
  u8 *src=malloc(n+align+1),*dst=malloc(n+2);assert(src&&dst);
  for(int i=0;i<n+align+1;i++)src[i]=(u8)i;
  memset(dst,0x5a,n+2);begin=src+align;end=begin+n;words=bytes=0;
  q10_dump_copy(dst+1,begin,n);assert(!memcmp(dst+1,begin,n)&&dst[0]==0x5a&&dst[n+1]==0x5a);
  assert(words*4+bytes==n);if(align==0&&n==12)assert(words==3&&bytes==0);
  free(src);free(dst);
 }return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);(d/'test.c').write_text(source)
 subprocess.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(header.parent),str(d/'test.c'),'-o',str(d/'test')],check=True)
 subprocess.run([str(d/'test')],check=True)
(out/'modem-dump-host-tests.json').write_text(json.dumps(dict(passed=True,actual_production_header=True,alignments=8,lengths=131,cases=1048,actual_12_byte_mmio_tail=True,address_sanitizer=True,undefined_sanitizer=True),indent=2)+'\n')
print('Q10_MODEM_IO_DUMP_TEST_PASS')
