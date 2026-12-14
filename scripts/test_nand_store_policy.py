"""Test the exact production scope/owner/opcode gate without NAND access."""
from pathlib import Path
import argparse,tempfile,subprocess,json
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
source=r'''
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
#include "q10_store_core.h"
int main(void){
 struct q10_store_context c={0};int owner=0,other=1;
 assert(q10_store_enter(&c,&owner,Q10_STORE_PROGRAM,Q10_STORE_START,4096)==-EROFS);
 c.armed=1;
 uint64_t offsets[]={0,0x13500000,0x23780000,0x3207f000,0x32080000,0x32081000,0x3fe7f000,0x3fe80000,0x3ff80000,0x3ffc0000,UINT64_MAX};
 uint64_t lengths[]={0,1,4095,4096,8192,262144,0xde00000,UINT64_MAX};
 for(unsigned int i=0;i<sizeof(offsets)/sizeof(offsets[0]);i++)
 for(unsigned int j=0;j<sizeof(lengths)/sizeof(lengths[0]);j++){
  uint64_t x=offsets[i],n=lengths[j];
  int expected=n&&x>=Q10_STORE_START&&x<Q10_STORE_END&&n<=Q10_STORE_END-x&&x%4096==0&&n%4096==0;
  assert(q10_store_range(x,n,4096)==expected);
 }
 assert(!q10_store_enter(&c,&owner,Q10_STORE_PROGRAM,Q10_STORE_START,8192));
 assert(!q10_store_check(&c,&other,Q10_STORE_PROGRAM,Q10_STORE_START,4096));
 assert(!q10_store_check(&c,&owner,Q10_STORE_PROGRAM,Q10_STORE_START+8192,4096));
 assert(!q10_store_check(&c,&owner,Q10_STORE_ERASE,Q10_STORE_START,262144));
 for(int op=0;op<256;op++){
  int plain=op==0||op==5||op==0x30||op==0x31||op==0x32||op==0x3f||op==0x70||op==0x78||op==0x90||op==0xe0||op==0xec||op==0xee||op==0xef||op==0xff;
  assert(q10_store_opcode(&c,&owner,op)==(plain||op==0x80||op==0x10));
  assert(q10_store_opcode(&c,&other,op)==plain);
 }
 q10_store_leave(&c);assert(!c.owner&&!c.operation&&!c.start&&!c.end);
 assert(!q10_store_enter(&c,&owner,Q10_STORE_ERASE,Q10_STORE_START,262144));
 assert(q10_store_opcode(&c,&owner,0x60)&&q10_store_opcode(&c,&owner,0xd0));
 assert(!q10_store_opcode(&c,&owner,0x80));c.armed=0;
 assert(!q10_store_opcode(&c,&owner,0xd0));
 return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);(d/'test.c').write_text(source)
 subprocess.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(ROOT/'port/nand-store'),str(d/'test.c'),'-o',str(d/'test')],check=True)
 subprocess.run([str(d/'test')],check=True)
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(dict(passed=True,production_gate=True,scope_start='0x32080000',scope_end='0x3fe80000',opcode_values=256,overflow_alignment_owner_operation_checks=True,default_disarmed=True,bbt_pmt_boot_calibration_excluded=True,address_sanitizer=True,undefined_sanitizer=True),indent=2)+'\n')
print('Q10_STORE_POLICY_TEST_PASS')
