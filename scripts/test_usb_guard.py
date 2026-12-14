"""Host-test the actual read-only USB SPM guard with mocked register reads."""
from pathlib import Path
import argparse
import json
import subprocess
from prepare_nand_readonly import body_span

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parents[1]
source=(root/'port/usb-guard/q10_usb_guard.c').read_text()
start,end=body_span(source,'q10_usb_guard_init')
assert 'writel(' not in source and 'iowrite' not in source
prefix=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint32_t u32;
#define __iomem
#define pr_info(...) printf(__VA_ARGS__)
#define pr_err(...) printf(__VA_ARGS__)
static bool compatible=true, map_failed;
static unsigned maps,reads,unmaps;
static u32 registers[1024];
static bool of_machine_is_compatible(const char *s) {
 assert(!strcmp(s,"mediatek,evb6890v1_64_cpe_nand"));return compatible;
}
static void *ioremap(unsigned long base,unsigned long size) {
 assert(base==0x10006000 && size==0x1000);maps++;
 return map_failed?NULL:registers;
}
static u32 readl(void *p) {reads++;return *(u32 *)p;}
static void iounmap(void *p) {assert(p==registers);unmaps++;}
'''
tests=r'''
int main(void) {
 for(unsigned usb=0;usb<32;usb++) for(unsigned phy=0;phy<32;phy++) {
  registers[0x340/4]=usb;registers[0x31c/4]=phy;
  int ret=q10_usb_guard_init();
  assert(ret==((usb==13 && phy==13)?0:-EHOSTDOWN));
 }
 assert(maps==1024 && unmaps==1024 && reads==4096);
 compatible=false;assert(q10_usb_guard_init()==-ENODEV);assert(maps==1024);
 compatible=true;map_failed=true;assert(q10_usb_guard_init()==-ENOMEM);
 assert(unmaps==1024 && reads==4096);
 return 0;
}
'''
a.output.parent.mkdir(parents=True,exist_ok=True)
c=a.output.with_suffix('.c');exe=a.output.with_suffix('.bin')
c.write_text(prefix+'\nstatic int q10_usb_guard_init(void) {'+source[start:end]+'}\n'+tests)
subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(c),'-o',str(exe)],check=True)
subprocess.run([str(exe.resolve())],stdout=subprocess.DEVNULL,check=True)
a.output.write_text(json.dumps({'passed':True,'actual_guard_function_executed':True,
 'power_bit_combinations':1024,'wrong_machine_rejected':True,'mapping_failure_handled':True,
 'only_readl_no_register_writes':True,'sanitizers':['ASan','UBSan'],'hardware_tested':False},indent=2)+'\n')
print('USB power guard: 1024 register-state cases and error cases passed.')
