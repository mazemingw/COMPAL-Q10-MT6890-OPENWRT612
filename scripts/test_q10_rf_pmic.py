"""Fault-test the actual masked PMIC engine. Does not access a PMIC."""
from pathlib import Path
import sys,tempfile,subprocess,json
ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1])
source=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
typedef uint16_t u16;typedef uint8_t u8;
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define dev_err(...) ((void)0)
#include "q10-rf-lp-table.h"
struct q10_rf {int unused;};
static u8 regs[0x2300],initial[0x2300];static int calls,writes,fail_at;
static int index_of(u16 address){for(int i=0;i<24;i++)if(q10_rf_fields[i].address==address)return i;assert(0);return -1;}
static int rf_read(struct q10_rf *rf,u16 a,u8 *v){(void)rf;index_of(a);calls++;if(calls==fail_at)return -EIO;*v=regs[a];return 0;}
static int rf_write(struct q10_rf *rf,u16 a,u8 v){(void)rf;int i=index_of(a);assert(!((v^regs[a])&~q10_rf_fields[i].mask));writes++;regs[a]=v;calls++;return calls==fail_at?-EIO:0;}
#include "q10-rf-lp-apply.h"
static void reset(u8 v){memset(regs,v,sizeof(regs));memcpy(initial,regs,sizeof(regs));calls=writes=fail_at=0;}
int main(void){
 struct q10_rf rf={0};
 for(int v=0;v<256;v++){
  reset(v);assert(q10_rf_apply(&rf)==0);
  for(int i=0;i<24;i++){u16 a=q10_rf_fields[i].address;assert(regs[a]==((v&~q10_rf_fields[i].mask)|q10_rf_fields[i].value));}
 }
 reset(0x5a);assert(q10_rf_apply(&rf)==0);int total=calls;
 for(int f=1;f<=total;f++){
  reset(0x5a);fail_at=f;assert(q10_rf_apply(&rf)==-EIO);assert(!memcmp(regs,initial,sizeof(regs)));
  if(f<=24)assert(!writes);
 }
 return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);(d/'test.c').write_text(source)
 subprocess.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(ROOT/'port/rf-pmic'),str(d/'test.c'),'-o',str(d/'test')],check=True)
 subprocess.run([str(d/'test')],check=True)
out.write_text(json.dumps(dict(passed=True,actual_production_engine=True,register_fields=24,all_initial_byte_values=256,unrelated_bits_preserved=True,preflight_failure_no_writes=True,transient_write_and_verify_failures_rolled_back=True,address_sanitizer=True,undefined_sanitizer=True),indent=2)+'\n')
print('Q10_RF_PMIC_HOST_TEST_PASS')
