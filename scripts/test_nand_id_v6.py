"""Execute the generated READ-ID capture function with mocked NAND operations."""
from pathlib import Path
import argparse
import json
import subprocess
from prepare_nand_readonly import body_span

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--prepared', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
args = p.parse_args()
source = (args.prepared / 'core/nand_device.c').read_text()
start, end = body_span(source, 'read_device_id')
body = source[start:end]
prefix = r'''
#include <assert.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned long long u64;
#define MAX_ID_NUM 8
#define pr_info(...) ((void)0)
struct nand_base {
    u64 q10_detected_id;
    int (*select_device)(struct nand_base *, int);
    int (*reset)(struct nand_base *);
    int (*read_id)(struct nand_base *, u8 *, int);
};
static int failed_stage, stage;
static u8 hardware_id[8] = {0xad,0xa3,0x81,0x16,0x20,2,0,0};
static int select_device(struct nand_base *n, int cs) {
    (void)n; (void)cs; stage=1; return failed_stage==1 ? -5 : 0;
}
static int reset(struct nand_base *n) {
    (void)n; stage=2; return failed_stage==2 ? -6 : 0;
}
static int read_id(struct nand_base *n, u8 *id, int count) {
    (void)n; stage=3;
    if(failed_stage==3) return -7;
    memcpy(id, hardware_id, count); return 0;
}
'''
tests = r'''
int main(void) {
    struct nand_base n={0,select_device,reset,read_id};
    u8 id[8]={0};
    assert(read_device_id(&n,0,id)==0);
    assert(n.q10_detected_id==0x201681a3adULL);
    hardware_id[0]=0x2c;
    assert(read_device_id(&n,1,id)==0);
    assert(n.q10_detected_id==0x201681a3adULL);
    assert(read_device_id(&n,0,id)==0);
    assert(n.q10_detected_id==0x201681a32cULL);
    for(int i=1;i<=3;i++) {
        failed_stage=i; n.q10_detected_id=0xdeadbeef;
        assert(read_device_id(&n,0,id)==-4-i);
        assert(n.q10_detected_id==0 && stage==i);
    }
    failed_stage=0; memset(hardware_id,0xff,sizeof(hardware_id));
    assert(read_device_id(&n,0,id)==0);
    assert(n.q10_detected_id==0xffffffffffULL);
    return 0;
}
'''
args.output.parent.mkdir(parents=True, exist_ok=True)
c = args.output.with_suffix('.c')
exe = args.output.with_suffix('.bin')
c.write_text(prefix + '\nstatic int read_device_id(struct nand_base *nand, int cs, u8 *id) {' + body + '}\n' + tests)
subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', str(c), '-o', str(exe)], check=True)
subprocess.run([str(exe.resolve())], check=True)
for name, statement in [
    ('core/nand_chip.c', 'chip->q10_detected_id = nand->q10_detected_id;'),
    ('core/core_io.c', 'nandx->info.ids = chip->q10_detected_id;'),
    ('core/nand_device.c', 'if (ret < 0) return ret;'),
]:
    assert statement in (args.prepared / name).read_text()
driver = (args.prepared / 'driver/kernel/driver.c').read_text()
assert 'nfc->info.ids & 0xffffffffffULL' in driver
assert 'Q10 NAND geometry:' in driver
args.output.write_text(json.dumps({'passed': True, 'actual_generated_function_executed': True,
    'cases': ['Q10 first five bytes', 'CS1 does not overwrite CS0', 'CS0 refreshes ID',
              'select error', 'reset error', 'READ-ID error', 'all-FF response'],
    'sanitizers': ['ASan', 'UBSan'], 'geometry_guard_preserved': True,
    'q10_hardware_tested': False}, indent=2) + '\n')
print('V6 actual READ-ID function: 7 cases passed with ASan/UBSan.')
