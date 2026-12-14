"""Host-executed fault tests of the actual RO BBT reader and command gate.

No NAND hardware is accessed. Missing mutation symbols deliberately make any
accidental BBT program/erase reference a link error. ASan/UBSan check lifetimes.
"""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import argparse

ROOT = Path(__file__).resolve().parents[1]
UTILITY = r'''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <stdarg.h>
#include <sys/types.h>
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
#define PAGE_SIZE 4096
#define pr_info(...) printf(__VA_ARGS__)
#define pr_err(...) printf(__VA_ARGS__)
static unsigned allocation, fail_allocation;
static void *mem_alloc(unsigned n, unsigned size) {
    allocation++;
    return allocation == fail_allocation ? NULL : calloc(n, size);
}
static void mem_free(void *p) { free(p); }
static int scnprintf(char *p, size_t n, const char *fmt, ...) {
    va_list ap; int result;
    va_start(ap, fmt); result = vsnprintf(p, n, fmt, ap); va_end(ap);
    return result < 0 ? 0 : (result >= (int)n ? (int)n - 1 : result);
}
'''
CORE = r'''
struct nandx_info {
    u64 total_size;
    u32 block_size, page_size, oob_size, bbt_goodblocks;
};
int nandx_read(u8 *, u8 *, u64, size_t);
'''
HARNESS = r'''
#include "nandx_util.h"
#include "nandx_core.h"
#include "q10_readonly.h"
#include "bbt.h"
#include <assert.h>
static unsigned char pages[4][4096];
static int fail_read = -1, corrected;
static unsigned tests;

int nandx_read(u8 *data, u8 *oob, u64 offset, size_t length) {
    unsigned i = (0x40000000ULL - offset) / 262144 - 1;
    assert(i < 4 && length == 4096 && !oob);
    if ((int)i == fail_read) return -EIO;
    memcpy(data, pages[i], length);
    return corrected;
}

#include "bbt_under_test.c"

static void reset_pages(void) {
    q10_bbt_release();
    memset(pages, 0xff, sizeof(pages));
    memcpy(pages[0], "Bbt0", 4); pages[0][4] = 1;
    memcpy(pages[1], "1tbB", 4); pages[1][4] = 1;
    /* A factory-bad and a worn block, identical in both copies. */
    for (unsigned i = 0; i < 2; i++) {
        pages[i][5 + GET_ENTRY(17)] &= ~(3 << GET_POSITION(17));
        pages[i][5 + GET_ENTRY(45)] &= ~(3 << GET_POSITION(45));
        pages[i][5 + GET_ENTRY(45)] |= 2 << GET_POSITION(45);
    }
    fail_read = -1; corrected = 0; allocation = 0; fail_allocation = 0;
}

static void verify_rejected(struct nandx_info *n) {
    assert(scan_bbt(n) < 0);
    assert(!table);
    assert(bbt_is_bad(n, 0) == 1);
    tests++;
}

int main(void) {
    struct nandx_info n = { .total_size = 0x40000000ULL, .block_size = 262144,
                           .page_size = 4096, .oob_size = 64 };
    unsigned char saved[1024];
    reset_pages();
    assert(scan_bbt(&n) == 0);
    assert(bbt_is_bad(&n, 0) == 0);
    assert(bbt_is_bad(&n, 17ULL * n.block_size) == 1);
    assert(bbt_is_bad(&n, 45ULL * n.block_size) == 1);
    assert(bbt_is_bad(&n, -1) == 1);
    assert(bbt_is_bad(&n, n.total_size) == 1);
    for (unsigned i = 4092; i < 4096; i++)
        assert(bbt_is_bad(&n, (u64)i * n.block_size) == 1);
    tests++;
    memcpy(saved, table, sizeof(saved));
    assert(bbt_mark_bad(&n, 0) == -EROFS);
    assert(nand_unmarkbad_bbt(&n, 0) == -EROFS);
    assert(memcmp(saved, table, sizeof(saved)) == 0);
    tests++;
    reset_pages(); memset(pages[0], 0xff, 4096); verify_rejected(&n);
    reset_pages(); memset(pages, 0xff, sizeof(pages)); verify_rejected(&n);
    reset_pages(); pages[1][4] = 2; verify_rejected(&n);
    reset_pages(); pages[1][5] ^= 1; verify_rejected(&n);
    reset_pages(); memcpy(pages[2], pages[0], 4096); verify_rejected(&n);
    for (int i = 0; i < 4; i++) {
        reset_pages(); fail_read = i; verify_rejected(&n);
    }
    for (unsigned i = 1; i <= 3; i++) {
        reset_pages(); fail_allocation = i; verify_rejected(&n);
    }
    reset_pages(); n.total_size /= 2; verify_rejected(&n); n.total_size *= 2;
    reset_pages(); corrected = 3; assert(scan_bbt(&n) == 0); tests++;
    for (int cmd = -1; cmd <= 256; cmd++) {
        const int allowed[] = {0x00,0x05,0x30,0x31,0x32,0x3f,0x70,0x78,
                               0x90,0xe0,0xec,0xee,0xef,0xff};
        int expected = 0;
        for (unsigned i = 0; i < sizeof(allowed)/sizeof(allowed[0]); i++)
            if (cmd == allowed[i]) expected = 1;
        assert(q10_nand_command_allowed(cmd) == expected);
    }
    tests++;
    q10_bbt_release();
    printf("Q10_RO_HOST_TESTS=%u\n", tests);
    return 0;
}
'''


def main(output_path=None):
    with tempfile.TemporaryDirectory(prefix='q10-ro-tests-') as tmp:
        p = Path(tmp)
        (p / 'nandx_util.h').write_text('#pragma once\n' + UTILITY)
        (p / 'nandx_core.h').write_text('#pragma once\n' + CORE)
        shutil.copyfile(ROOT / 'reference/fg360-sdk-nand/drivers/mtd/nandx/include/internal/bbt.h', p / 'bbt.h')
        with (p / 'bbt.h').open('a') as f:
            f.write('\nvoid q10_bbt_release(void);\n')
        shutil.copyfile(ROOT / 'port/nand-readonly/bbt_readonly.c', p / 'bbt_under_test.c')
        shutil.copyfile(ROOT / 'port/nand-readonly/q10_readonly.h', p / 'q10_readonly.h')
        (p / 'test.c').write_text(HARNESS)
        command = ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-g',
                   '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                   str(p / 'test.c'), '-o', str(p / 'test')]
        subprocess.run(command, check=True)
        result = subprocess.run([str(p / 'test')], check=True, text=True, capture_output=True)
        print(result.stdout)
        import re
        count = int(re.search(r'Q10_RO_HOST_TESTS=(\d+)', result.stdout)[1])
        output = ROOT / 'out/nand-readonly'
        output.mkdir(parents=True, exist_ok=True)
        (output_path or output / 'host-tests.json').write_text(json.dumps({
            'passed': True, 'cases': count, 'asan': True, 'ubsan': True,
            'tested_source': 'port/nand-readonly/bbt_readonly.c',
            'coverage': ['valid BBT', 'bad and reserved marks', 'mutation rejected',
                         'missing BBT', 'version/content mismatch', 'duplicates',
                         'read failures', 'allocation failures', 'wrong geometry',
                         'corrected reads', 'all 256 command bytes and invalid values'],
            'hardware_accessed': False,
        }, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    main(parser.parse_args().output)
