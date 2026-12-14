"""Execute the generated PMT parser with captured geometry and corrupt inputs."""
from pathlib import Path
import json
import re
import subprocess
import tempfile
import argparse

ROOT = Path(__file__).resolve().parents[1]

PREFIX = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef unsigned char u_char;
typedef long loff_t;
#define __init
#define __exit
#define GFP_KERNEL 0
#define THIS_MODULE NULL
#define module_init(x)
#define module_exit(x)
#define MODULE_LICENSE(x)
#define MODULE_AUTHOR(x)
#define MODULE_DESCRIPTION(x)
#define EXPORT_SYMBOL_GPL(x)
#define dev_dbg(dev, ...) ((void)(dev))
#define dev_err(dev, ...) ((void)(dev))
#define kzalloc(size, flags) calloc(1, size)
#define kcalloc(n, size, flags) calloc(n, size)
#define kfree(p) free((void *)(p))
#define kfree_const(p) free((void *)(p))
static int fail_name, short_read, fail_primary, bad_blocks;
static char *kstrdup_const(char *name, int flags) {
    char *p; (void)flags;
    if (fail_name) return NULL;
    p = malloc(strlen(name)+1);
    if (p) strcpy(p, name);
    return p;
}
static uint32_t get_unaligned_le32(const void *p) {
    const unsigned char *b=p;
    return (uint32_t)b[0] | (uint32_t)b[1]<<8 | (uint32_t)b[2]<<16 | (uint32_t)b[3]<<24;
}
struct mtd_info { u64 size; u32 erasesize, writesize; int dev; };
struct mtd_partition { const char *name; u64 offset, size; u32 mask_flags; };
struct mtd_part_parser_data { int unused; };
struct mtd_part_parser {
    void *owner;
    int (*parse_fn)(struct mtd_info *, const struct mtd_partition **, struct mtd_part_parser_data *);
    const char *name;
};
static int register_mtd_parser(struct mtd_part_parser *p) { (void)p; return 0; }
static void deregister_mtd_parser(struct mtd_part_parser *p) { (void)p; }
static int mtd_read(struct mtd_info *, loff_t, size_t, size_t *, u_char *);
static int mtd_block_isbad(struct mtd_info *m, loff_t ofs) { (void)m; (void)ofs; return bad_blocks; }
'''

SUFFIX = r'''
static pt_resident records[128];
static int mtd_read(struct mtd_info *m, loff_t ofs, size_t len, size_t *retlen, u_char *buf) {
    u64 base=m->size-6ULL*m->erasesize;
    int index=((u64)ofs-base)/m->erasesize;
    u64 relative=(u64)ofs-base-(u64)index*m->erasesize;
    assert(index==0 || index==1);
    if (fail_primary && !index) return -EIO;
    *retlen = short_read ? len-1 : len;
    if (relative==0) {
        uint32_t signature=PT_SIG;
        assert(len==8); memset(buf,0,len); memcpy(buf,&signature,4);
    } else {
        assert(relative==8 && len==sizeof(records)); memcpy(buf, records, len);
    }
    return 0;
}
static struct mtd_info master={.size=0x40000000ULL,.erasesize=262144,.writesize=4096};
static unsigned tests;
static void reset(void) {
    memset(records,0,sizeof(records));
    for (unsigned i=0;i<46;i++) {
        strcpy(records[i].name, expected[i].name);
        records[i].offset=expected[i].offset; records[i].size=expected[i].size;
    }
    strcpy(records[46].name,"pmt"); records[46].size=0x80000; records[46].offset=0xffff0004;
    fail_name=short_read=fail_primary=bad_blocks=0;
}
static void rejected(void) {
    const struct mtd_partition *parts=NULL;
    assert(q10_pmt_readonly_parse(&master,&parts)<0);
    assert(parts==NULL); tests++;
}
static void accepted(void) {
    const struct mtd_partition *parts=NULL;
    assert(q10_pmt_readonly_parse(&master,&parts)==46);
    for (unsigned i=0;i<46;i++) {
        assert(!strcmp(parts[i].name,expected[i].name));
        assert(parts[i].offset==expected[i].offset && parts[i].size==expected[i].size);
        assert(strcmp(parts[i].name,"pmt"));
    }
    q10_pmt_readonly_free(parts); tests++;
}
int main(void) {
    assert(!pmtpart_init());
    reset(); accepted();
    reset(); fail_primary=1; accepted();
    reset(); strcpy(records[46].name,"wrong"); rejected();
    reset(); records[46].size=0x40000; rejected();
    reset(); records[20].offset=0x40000000ULL; rejected();
    reset(); records[20].offset--; rejected();
    reset(); records[20].size=0; rejected();
    reset(); memset(records[20].name,'x',64); rejected();
    reset(); records[45].size-=262144; rejected();
    reset(); records[46].name[0]=0; rejected();
    reset(); strcpy(records[47].name,"unexpected"); rejected();
    reset(); fail_name=1; rejected();
    reset(); short_read=1; rejected();
    reset(); bad_blocks=1; rejected();
    reset(); master.size/=2; rejected(); master.size*=2;
    pmtpart_exit();
    printf("Q10_PMT_HOST_TESTS=%u\n",tests);
    return 0;
}
'''


def main(prepared=None, output_path=None):
    prepared = prepared or ROOT / 'build/nand-readonly/nandx/q10_pmt_ro.c'
    parts = json.loads((ROOT / 'evidence/ssh-followup/20261211-203044/analysis.json').read_text())['registered_partitions']
    expected = 'static const struct mtd_partition expected[46] = {\n'
    expected += ''.join(f'{{.name="{p["name"]}",.offset={p["start"]}ULL,.size={p["size"]}ULL}},\n' for p in parts)
    expected += '};\n'
    source = re.sub(r'^#include[^\n]*$', '', prepared.read_text(), flags=re.M)
    with tempfile.TemporaryDirectory(prefix='q10-pmt-test-') as tmp:
        p = Path(tmp)
        (p / 'test.c').write_text(PREFIX + source + expected + SUFFIX)
        subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-g',
                        '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                        str(p / 'test.c'), '-o', str(p / 'test')], check=True)
        result = subprocess.run([str(p / 'test')], check=True, text=True, capture_output=True)
        print(result.stdout)
        count = int(re.search(r'Q10_PMT_HOST_TESTS=(\d+)', result.stdout)[1])
        (output_path or ROOT / 'out/nand-readonly/pmt-host-tests.json').write_text(json.dumps({
            'passed': True, 'cases': count, 'asan': True, 'ubsan': True,
            'geometry_source': 'evidence/ssh-followup/20261211-203044/analysis.json',
            'hardware_accessed': False,
            'coverage': ['46 captured partitions match', 'reserved PMT excluded',
                         'primary read failure fallback', 'invalid tail', 'range and alignment',
                         'unterminated names', 'missing or extra records', 'name allocation failure',
                         'short reads', 'bad PMT blocks', 'wrong geometry'],
        }, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    main(args.prepared, args.output)
