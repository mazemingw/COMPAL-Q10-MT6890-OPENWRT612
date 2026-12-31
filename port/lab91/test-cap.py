"""Exercise the actual staged CPUFreq ceiling, self-test and IPI guard."""
from pathlib import Path
import subprocess,sys,tempfile
d=Path(sys.argv[1]).parent/'drivers'
s=(d/'q10_dvfs.c').read_text()
boot=s[s.index('#ifndef Q10_SIM',s.index('static int __init start')):s.index(' policy=cpufreq_cpu_get(0)')]
thermal=s[s.index('static int effective_max'):s.index('static unsigned int allowed;')]
assert 'boot_max=allowed=ceiling;' in s and 'for(i=0;i<=boot_max;i++)' in s
assert 'ret=switch_index(index,boot_max)' in s and 'index>READ_ONCE(allowed)' in s
c=r'''
#include <assert.h>
#include <stdio.h>
#include <errno.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define min(a,b) ((a)<(b)?(a):(b))
#define pr_err(...)
#define pr_info(...)
#define usleep_range(...)
#define msleep(...)
struct device_node {const char *compat;};
static struct device_node node;
static struct device_node *of_find_node_by_path(const char *s) {assert(!strcmp(s,"/i2c@11c44000/charger@5b"));return &node;}
static int of_device_is_compatible(struct device_node *np,const char *s){return !strcmp(np->compat,s);}
#define of_node_put(x) ((void)(x))
static int freq,peak,limit,temp;
static int get_temp_mc(void){return temp;}
static int get_rate_khz(void){return freq;}
static int hw_platform(void){return 0;}
static int hw_prepare(void){return 0;}
static void hw_report(void){}
static int hw_request(unsigned int index);
#include "steps.h"
static int hw_request(unsigned int i){
 assert(i<N_OPPS);
 freq=rates[i];if(freq>peak)peak=freq;
 assert(freq<=limit);
 return 0;
}
static unsigned int ceiling,boot_max;
static int configure(void){
''' + boot + '\nreturn 0;\n}\n' + thermal + r'''
int main(void){
 const char *dt[]={"compal,q10-rt9467-p16legacy","compal,q10-rt9467-p16-lab37","compal,q10-rt9467-telemetry","unknown"};
 for(int n=0;n<4;n++)for(int input=0;input<256;input++){
  node.compat=dt[n];ceiling=input;
  freq=1000000;peak=0;temp=30000;limit=n?2000000:1000000;
  int rc=configure();
  if(n==3 || (n==0?input<5:input<7||input>=16)){assert(rc<0);continue;}
  assert(!rc && ceiling==(n?input:5));
  assert(!boot_check());assert(peak==(n?1134000:937000));
  boot_max=ceiling;
  for(temp=0;temp<=80000;temp+=1000){
   int max=effective_max(temp);
   if(temp>=75000){assert(max<0);continue;}
   assert(max>=0 && max<=ceiling && rates[max]<=limit);
  }
  temp=35000;
  for(int i=0;i<17;i++){
   int ok=switch_index(i,boot_max);
   assert((ok==0)==(i<=ceiling));
   if(!n && i>5)assert(switch_index(i,15)<0);
  }
  assert(peak==rates[ceiling]);
 }
 puts("PASS ARM64 CPUFreq 4 DT profiles x 256 ceiling inputs, self-test, thermal limits and forced over-cap requests");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'test'
    subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2','-I',str(d),'-x','c','-','-o',exe],input=c,text=True,check=True)
    subprocess.run(['qemu-aarch64',exe],check=True)
