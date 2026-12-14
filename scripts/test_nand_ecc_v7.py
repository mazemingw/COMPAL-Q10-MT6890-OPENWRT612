"""Run generated ECC decoder, accounting helpers and MTD read wrapper on host."""
from pathlib import Path
import argparse
import json
import subprocess
from prepare_nand_readonly import body_span

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--prepared', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()

def function(file, name, signature):
    s = (a.prepared / file).read_text()
    start, end = body_span(s, name)
    return signature + '{' + s[start:end] + '}\n'

prefix = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
typedef unsigned int u32;
typedef unsigned char u8;
#define loff_t long long
#define ENANDREAD 1025
#define max(a,b) ((a)>(b)?(a):(b))
#define pr_debug(...) ((void)0)
#define pr_err(...) ((void)0)
struct nfiecc_status {u32 corrected, failed, bitflips;};
'''
header = (a.prepared / 'include/internal/q10_ecc_account.h').read_text()
mock = r'''
#define ECC_DEC_FER 1
#define NFIECC_DECFER 64
#define NFIECC_DECENUM(i) ((i)*4)
struct nfiecc {struct {void *regs;} res; struct {int deccon;} config;
 struct {u32 err_mask;} *caps; struct nfiecc_status ecc_status;
 u32 last_decode_status[16];};
static u32 readl(void *p) {return *(u32 *)p;}
struct mtd_info {u32 bitflip_threshold; struct nfiecc_status ecc_stats;};
#define NFI_CTRL_ECC_GET_STATUS 1
static struct nfiecc_status pending, operation_status;
static int operation_ret;
static void nandx_get_device(struct mtd_info *m) {(void)m;}
static void nandx_release_device(struct mtd_info *m) {(void)m;}
static int nandx_ioctl(int cmd, void *arg) {
 assert(cmd==NFI_CTRL_ECC_GET_STATUS); *(struct nfiecc_status *)arg=pending;
 memset(&pending,0,sizeof(pending)); return 0;
}
static int nand_operation(struct mtd_info *m, loff_t from, size_t len,
 size_t *retlen, uint8_t *buf, void *oob, bool read) {
 (void)m;(void)from;(void)buf;(void)oob; assert(read);
 pending=operation_status; *retlen=len; return operation_ret;
}
'''
tests = r'''
int main(void) {
 u32 regs[32]={0}; struct {u32 err_mask;} caps={31};
 struct nfiecc e={0}; e.res.regs=regs; e.caps=(void *)&caps;
 assert(nfiecc_decode_status(&e,0,8)==0 && e.ecc_status.corrected==0);
 memset(&e.ecc_status,0,sizeof(e.ecc_status));
 regs[0]=0x0c000201;
 assert(nfiecc_decode_status(&e,0,4)==12);
 assert(e.ecc_status.corrected==15 && e.ecc_status.bitflips==12);
 memset(&e.ecc_status,0,sizeof(e.ecc_status)); regs[0]=0x03021f01;
 assert(nfiecc_decode_status(&e,0,4)==-ENANDREAD);
 assert(e.ecc_status.failed==1 && e.ecc_status.corrected==6);
 assert(e.ecc_status.bitflips==3);
 assert(q10_ecc_finish(&e.ecc_status,false,0)==-ENANDREAD);
 assert(q10_ecc_finish(&e.ecc_status,true,-ENANDREAD)==0);
 assert(e.ecc_status.failed==0 && e.ecc_status.corrected==0);
 q10_ecc_record(&e.ecc_status,31,31);
 assert(q10_ecc_finish(&e.ecc_status,true,-ETIMEDOUT)==-ETIMEDOUT);
 assert(e.ecc_status.failed==1);
 memset(&e.ecc_status,0,sizeof(e.ecc_status)); regs[0]=0x04030201;
 assert(nfiecc_decode_status(&e,1,2)==3 && e.ecc_status.corrected==5);
 /* PIO sector calls accumulate within one transaction. */
 memset(&e.ecc_status,0,sizeof(e.ecc_status));
 assert(nfiecc_decode_status(&e,0,1)==1);
 assert(nfiecc_decode_status(&e,1,1)==2);
 assert(e.ecc_status.corrected==3 && e.ecc_status.bitflips==2);
 memset(&e.ecc_status,0,sizeof(e.ecc_status));
 e.config.deccon=ECC_DEC_FER; regs[16]=2;
 assert(nfiecc_decode_status(&e,0,4)==-ENANDREAD && e.ecc_status.failed==1);
 struct nfiecc_status total={0}, page={2,0,2};
 q10_ecc_accumulate(&total,&page); page.corrected=5;page.bitflips=3;
 q10_ecc_accumulate(&total,&page);
 assert(total.corrected==7 && total.bitflips==3);
 page=(struct nfiecc_status){0,1,0};q10_ecc_accumulate(&total,&page);
 assert(total.failed==1 && total.corrected==7);
 /* Reproduce the raw 31x false-correction pattern, then normalize erased pages. */
 total=(struct nfiecc_status){0};
 for(int i=0;i<200432;i++) {
  page=(struct nfiecc_status){0};q10_ecc_record(&page,31,31);
  assert(q10_ecc_finish(&page,true,-ENANDREAD)==0);
  q10_ecc_accumulate(&total,&page);
 }
 assert(total.corrected==0 && total.failed==0);
 struct mtd_info m={9,{0}}; size_t n=0; u8 buf[1];
 pending=(struct nfiecc_status){31,1,31};
 operation_status=(struct nfiecc_status){7,0,3};operation_ret=3;
 assert(nand_read(&m,0,1,&n,buf)==3 && m.ecc_stats.corrected==7);
 assert(m.ecc_stats.failed==0); /* discarded stale probe status */
 operation_status=(struct nfiecc_status){0,1,0};operation_ret=0;
 assert(nand_read(&m,0,1,&n,buf)==-EBADMSG && m.ecc_stats.failed==1);
 operation_ret=-EBADMSG;
 assert(nand_read(&m,0,1,&n,buf)==-EBADMSG && m.ecc_stats.failed==2);
 operation_status=(struct nfiecc_status){0};operation_ret=-ETIMEDOUT;
 assert(nand_read(&m,0,1,&n,buf)==-ETIMEDOUT);
 assert(m.ecc_stats.corrected==7 && m.ecc_stats.failed==2);
 return 0;
}
'''
a.output.parent.mkdir(exist_ok=True, parents=True)
c = a.output.with_suffix('.c'); exe = a.output.with_suffix('.bin')
c.write_text(prefix + header + mock +
    function('core/nfi/nfiecc.c', 'nfiecc_decode_status', 'static int nfiecc_decode_status(struct nfiecc *ecc,u32 start_sector,u32 sectors)') +
    function('driver/kernel/driver.c', 'nand_read', 'static int nand_read(struct mtd_info *mtd,loff_t from,size_t len,size_t *retlen,uint8_t *buf)') + tests)
subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(c),'-o',str(exe)],check=True)
subprocess.run([str(exe.resolve())],check=True)
controller=(a.prepared/'core/nfi/nfi_base.c').read_text()
assert 'ret = q10_ecc_finish(&nb->ecc->ecc_status, nb->q10_page_empty, ret);' in controller
assert 'q10_ecc_accumulate(&nb->ecc->q10_totals, &nb->ecc->ecc_status);' in controller
a.output.write_text(json.dumps({'passed':True,'actual_generated_decoder_and_mtd_wrapper_executed':True,
 'erased_sector_reproduction_count':200432,'cases':['clean','correctable','uncorrectable sentinel excluded from corrected',
 'nonempty failure retained','empty ECC normalization','timeout retained even on empty flag',
 'nonzero start sector','PIO accumulation','FER failure','multi-page sum/max','failed sector aggregation',
 'erased-page reproduction','positive-result MTD statistics','stale probe status discarded','failed count and EBADMSG',
 'negative EBADMSG statistics','MTD timeout preserved'],
 'sanitizers':['ASan','UBSan'],'q10_hardware_tested':False},indent=2)+'\n')
print('V7 generated ECC decoder/helpers/MTD wrapper host tests passed.')
