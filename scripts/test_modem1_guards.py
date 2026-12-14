"""ASan/UBSan tests of production MD power and prepared LK tag reader."""
from pathlib import Path
import sys,re,tempfile,subprocess,json
ROOT=Path(__file__).resolve().parents[1]
kernel,out=map(Path,sys.argv[1:3])
assert (kernel/'drivers/pmdomain/mediatek/q10-md-power.h').read_bytes()==(ROOT/'port/modem1/q10-md-power.h').read_bytes()
power=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
typedef uint32_t u32;
#define BIT(n) (1U<<(n))
#define GENMASK(h,l) (((~0U)>>(31-(h)))&((~0U)<<(l)))
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define PWR_RST_B_BIT BIT(0)
#define PWR_ON_BIT BIT(2)
#define MTK_POLL_DELAY_US 1
#define MTK_POLL_TIMEOUT 1
#define dev_info(...) ((void)0)
struct regmap {u32 r[1024];};
struct scpsys {struct regmap *base;void *dev;};
struct data {u32 ctl_offs,pwr_sta_offs,pwr_sta2nd_offs,sta_mask;};
struct scpsys_domain {struct scpsys *scpsys;struct regmap *infracfg;struct data *data;};
static struct regmap base,infra;static int calls,fail_at,failed,after_error,ack=1,bp_ack=1;
static int fault(void){calls++;if(failed)after_error++;if(calls==fail_at){failed=1;return -EIO;}return 0;}
static int regmap_read(struct regmap*m,u32 reg,u32*v){int r=fault();if(r)return r;*v=m->r[reg/4];return 0;}
static void apply(struct regmap*m,u32 reg,u32 v){
 m->r[reg/4]=v;
 if(m==&base && reg==0x300 && ack)base.r[0x16c/4]=!!(v&PWR_ON_BIT);
 if(m==&infra && bp_ack) {
  u32 sta=reg==0x2a0||reg==0x2a4?0x228:reg==0xb84||reg==0xb88?0xb90:0xbb0;
  if(reg==0x2a0||reg==0xb84||reg==0xba4)m->r[sta/4]|=v;
  else m->r[sta/4]&=~v;
 }
}
static int regmap_write(struct regmap*m,u32 reg,u32 v){int r=fault();if(r)return r;apply(m,reg,v);return 0;}
static int regmap_set_bits(struct regmap*m,u32 reg,u32 v){int r=fault();if(r)return r;apply(m,reg,m->r[reg/4]|v);return 0;}
static int regmap_clear_bits(struct regmap*m,u32 reg,u32 v){int r=fault();if(r)return r;apply(m,reg,m->r[reg/4]&~v);return 0;}
#define regmap_read_poll_timeout(m,r,v,c,d,t) ({int e=regmap_read(m,r,&(v));e?e:((c)?0:-ETIMEDOUT);})
#include "q10-md-power.h"
static void reset(void){memset(&base,0,sizeof(base));base.r[0x170/4]=1;memset(&infra,0,sizeof(infra));calls=failed=after_error=0;ack=bp_ack=1;}
int main(void){
 struct data d={0x300,0x16c,0x170,1};struct scpsys s={&base,0};struct scpsys_domain p={&s,&infra,&d};
 reset();fail_at=0;assert(q10_md_power_on(&p)==0);int on_calls=calls;
 assert(base.r[0x300/4]==5 && base.r[0x16c/4]==1 && base.r[0x170/4]==1);
 calls=0;assert(q10_md_power_on(&p)==0 && calls==2); /* keep LK state, read-only */
 calls=0;assert(q10_md_power_off(&p)==0);int off_calls=calls;
 assert(!base.r[0x300/4] && !base.r[0x16c/4] && base.r[0x170/4]==1 && base.r[0x398/4]==3);
 calls=0;assert(q10_md_power_on(&p)==0 && calls>2);
 assert(base.r[0x300/4]==5 && base.r[0x16c/4]==1 && base.r[0x170/4]==1 && !base.r[0x398/4]);
 reset();fail_at=0;base.r[0x300/4]=9; /* actual Q10 failed-HS1 snapshot */
 assert(q10_md_power_on(&p)==0 && base.r[0x300/4]==13 && base.r[0x16c/4]==1);
 assert(q10_md_power_off(&p)==0 && base.r[0x300/4]==8 && base.r[0x170/4]==1);
 for(int n=1;n<=on_calls;n++){reset();fail_at=n;assert(q10_md_power_on(&p)==-EIO);assert(!after_error);}
 for(int n=1;n<=off_calls;n++){reset();base.r[0x300/4]=5;base.r[0x16c/4]=base.r[0x170/4]=1;fail_at=n;assert(q10_md_power_off(&p)==-EIO);assert(!after_error);}
 reset();fail_at=0;ack=0;assert(q10_md_power_on(&p)==-ETIMEDOUT);
 reset();infra.r[0xbb0/4]=BIT(6);bp_ack=0;assert(q10_md_power_on(&p)==-ETIMEDOUT);
 reset();bp_ack=0;assert(q10_md_power_off(&p)==-ETIMEDOUT);
 reset();p.infracfg=0;assert(q10_md_power_on(&p)==-ENODEV && q10_md_power_off(&p)==-ENODEV && !calls);
 return 0;
}
'''
text=(kernel/'drivers/misc/mediatek/ccci_util/ccci_util_lib_fo.c').read_text()
m=re.search(r'^static int find_ccci_tag_inf\([^;{}]*\)\s*\{',text,re.M)
assert m
depth=1;end=None
for token in re.finditer(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|[{}]',text[m.end():],re.S):
 if token[0]=='{':depth+=1
 elif token[0]=='}':
  depth-=1
  if not depth:end=m.end()+token.end();break
assert end
tag=r'''
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
#define CCCI_TAG_NAME_LEN_V2 64
#define CCCI_LK_INFO_VER_V2 2
#define MAX_LK_INFO_SIZE 65536
#define memcpy_fromio memcpy
#define min(a,b) ((a)<(b)?(a):(b))
struct _ccci_tag {char tag_name[16];unsigned int data_offset,data_size,next_tag_offset;};
struct _ccci_tag_v2 {char tag_name[64];unsigned int data_offset,data_size,next_tag_offset;};
static void *s_g_lk_inf_base;static unsigned int s_g_tag_inf_size,s_g_tag_cnt,s_g_lk_info_tag_version;
'''+text[m.start():end]+r'''
int main(void){
 char out[8];unsigned char blob[256]={0};s_g_lk_inf_base=blob;s_g_tag_inf_size=256;s_g_tag_cnt=1;s_g_lk_info_tag_version=2;
 struct _ccci_tag_v2 *v=(void*)blob;memcpy(v->tag_name,"test",5);v->data_offset=128;v->data_size=4;memcpy(blob+128,"ABCD",4);
 assert(find_ccci_tag_inf("test",out,8)==4 && !memcmp(out,"ABCD",4));
 assert(find_ccci_tag_inf("test",out,2)==2);assert(find_ccci_tag_inf("other",out,8)==-ENOENT);
 v->data_offset=UINT32_MAX;assert(find_ccci_tag_inf("test",out,8)==-EBADMSG);v->data_offset=128;
 v->data_size=UINT32_MAX;assert(find_ccci_tag_inf("test",out,8)==-EBADMSG);v->data_size=4;
 s_g_tag_cnt=100;assert(find_ccci_tag_inf("test",out,8)==-EBADMSG);s_g_tag_cnt=2;v->next_tag_offset=255;
 assert(find_ccci_tag_inf("other",out,8)==-EBADMSG);s_g_tag_cnt=1;
 memset(v->tag_name,'X',64);assert(find_ccci_tag_inf("other",out,8)==-ENOENT);
 s_g_tag_inf_size=65537;assert(find_ccci_tag_inf("other",out,8)==-EBADMSG);
 unsigned char *small=calloc(1,32);struct _ccci_tag *v1=(void*)small;
 strcpy(v1->tag_name,"v1");v1->data_offset=28;v1->data_size=4;memcpy(small+28,"DATA",4);
 s_g_lk_inf_base=small;s_g_tag_inf_size=32;s_g_tag_cnt=1;s_g_lk_info_tag_version=1;
 assert(find_ccci_tag_inf("v1",out,8)==4 && !memcmp(out,"DATA",4));free(small);
 return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 for name,source in [('power',power),('tags',tag)]:
  (d/(name+'.c')).write_text(source)
  subprocess.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(ROOT/'port/modem1'),str(d/(name+'.c')),'-o',str(d/name)],check=True)
  subprocess.run([str(d/name)],check=True)
(out/'modem-guard-host-tests.json').write_text(json.dumps(dict(passed=True,actual_production_functions=True,address_sanitizer=True,undefined_sanitizer=True,md_register_failures_abort=True,md_primary_status_only_matches_vendor=True,status2_stuck_high_hardware_case_exercised=True,lk_tag_bounds_checked=True,v1_short_header_exercised=True),indent=2)+'\n')
print('Q10_MODEM_GUARDS_HOST_TEST_PASS')
