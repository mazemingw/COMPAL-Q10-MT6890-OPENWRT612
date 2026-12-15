/* SPDX-License-Identifier: GPL-2.0-only */
/* Q10 strict reader for the SDK's data-area BBT format. Never creates/repairs. */
#include "nandx_util.h"
#include "nandx_core.h"
#include "bbt.h"

static u8 *table;
static u32 blocks;

static u8 bbt_value(u32 block)
{
    return (table[GET_ENTRY(block)] >> GET_POSITION(block)) & BBT_ENTRY_MASK;
}

int scan_bbt(struct nandx_info *nand)
{
    u8 *page, *copies[2] = { NULL, NULL };
    u8 version[2] = { 0, 0 };
    u64 addresses[2] = { 0, 0 };
    static const u8 patterns[2][4] = { { 'B','b','t','0' }, { '1','t','b','B' } };
    u32 bytes, i, j;
    int ret = -EINVAL;

    if (table)
        return -EBUSY;
    if (nand->total_size != 0x40000000ULL || nand->block_size != 262144 ||
        nand->page_size != 4096)
        return -ENODEV;
    blocks = nand->total_size / nand->block_size;
    bytes = GET_BBT_LENGTH(blocks);
    page = mem_alloc(1, nand->page_size);
    copies[0] = mem_alloc(1, bytes);
    copies[1] = mem_alloc(1, bytes);
    if (!page || !copies[0] || !copies[1]) {
        ret = -ENOMEM;
        goto out;
    }
    for (i = 0; i < NAND_BBT_SCAN_MAXBLOCKS; i++) {
        u64 address = nand->total_size - (u64)(i + 1) * nand->block_size;
        ret = nandx_read(page, NULL, address, nand->page_size);
        if (ret < 0)
            goto out;
        for (j = 0; j < 2; j++) {
            if (memcmp(page, patterns[j], 4))
                continue;
            /* Ambiguous duplicate descriptors also fail closed. */
            if (addresses[j]) {
                ret = -EINVAL;
                goto out;
            }
            addresses[j] = address;
            version[j] = page[4];
            memcpy(copies[j], page + 5, bytes);
        }
    }
    if (!addresses[0] || !addresses[1] || addresses[0] == addresses[1] ||
        version[0] != version[1] || memcmp(copies[0], copies[1], bytes)) {
        pr_err("Q10 RO: BBT absent/inconsistent; no creation or repair attempted\n");
        ret = -EINVAL;
        goto out;
    }
    table = copies[0];
    copies[0] = NULL;
    for (i = blocks - NAND_BBT_SCAN_MAXBLOCKS; i < blocks; i++) {
        if (bbt_value(i) == BBT_BLOCK_GOOD) {
            table[GET_ENTRY(i)] &= ~(BBT_ENTRY_MASK << GET_POSITION(i));
            table[GET_ENTRY(i)] |= BBT_BLOCK_RESERVED << GET_POSITION(i);
        }
    }
    pr_info("Q10 RO BBT: main=%#llx mirror=%#llx version=%u; no writes\n",
            addresses[0], addresses[1], version[0]);
    ret = 0;
out:
    mem_free(copies[0]);
    mem_free(copies[1]);
    mem_free(page);
    return ret;
}

int bbt_is_bad(struct nandx_info *nand, off_t offset)
{
    if (!table || offset < 0 || (u64)offset >= nand->total_size)
        return 1;
    return bbt_value(offset / nand->block_size) != BBT_BLOCK_GOOD;
}

int bbt_mark_bad(struct nandx_info *nand, off_t offset)
{
    (void)nand; (void)offset;
    return -EROFS;
}
int nand_unmarkbad_bbt(struct nandx_info *nand, off_t offset)
{
    (void)nand; (void)offset;
    return -EROFS;
}

void q10_bbt_release(void)
{
    mem_free(table);
    table = NULL;
    blocks = 0;
}

void get_bbt_goodblocks_num(struct nandx_info *nand)
{
    u32 i;
    nand->bbt_goodblocks = 0;
    if (!table)
        return;
    for (i = blocks - NAND_BBT_SCAN_MAXBLOCKS; i < blocks; i++)
        if (bbt_value(i) != BBT_BLOCK_FACTORY_BAD && bbt_value(i) != BBT_BLOCK_WORN)
            nand->bbt_goodblocks++;
}

u32 get_bad_block(struct nandx_info *nand, u32 *worn, u32 *factory, char *buf)
{
    u32 i, count = 0, bytes = 0;
    (void)nand;
    if (worn) *worn = 0;
    if (factory) *factory = 0;
    if (!table)
        return 0;
    for (i = 0; i < blocks; i++) {
        u8 mark = bbt_value(i);
        if (mark == BBT_BLOCK_WORN && worn) (*worn)++;
        if (mark == BBT_BLOCK_FACTORY_BAD && factory) (*factory)++;
        if (mark == BBT_BLOCK_WORN || mark == BBT_BLOCK_FACTORY_BAD) {
            count++;
            if (buf && bytes < PAGE_SIZE)
                bytes += scnprintf(buf + bytes, PAGE_SIZE - bytes, "%u\n", i);
        }
    }
    return buf ? bytes : count;
}
