// SPDX-License-Identifier: GPL-2.0
/*
 * Copyright (c) 2019 MediaTek Inc.
 * Author:	Guochun Mao	<guochun.mao@mediatek.com>
 *		Xiaolei Li	<xiaolei.li@mediatek.com>
 */

#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/slab.h>
#include <linux/string.h>
#include <linux/mtd/mtd.h>
#include <linux/mtd/partitions.h>
#include <asm/div64.h>
#include <linux/unaligned.h>

#define MAX_PARTITION_COUNT 128
#define MAX_PARTITION_NAME_LEN 64
#define PT_SIG      0x50547633           //"PTv3"
#define MPT_SIG     0x4D505433           //"MPT3"
#define PT_SIG_SIZE 8

#define is_valid_mpt(buf) (get_unaligned_le32(buf) == MPT_SIG)
#define is_valid_pt(buf) (get_unaligned_le32(buf) == PT_SIG)
#define is_valid_pt_v1(buf) (get_unaligned_le32(buf) == PT_SIG_V1)

typedef struct
{
    char name[MAX_PARTITION_NAME_LEN];     /* partition name */
    unsigned long long size;     						/* partition size */
    unsigned long long part_id;                          /* partition region */ //will be used as download type on L branch. xiaolei
    unsigned long long offset;       					/* partition start */
    unsigned long long mask_flags;       				/* partition flags */
} pt_resident;

static int pmt_add_part(struct mtd_partition *part, char *name,
				 u64 offset, uint32_t mask_flags, uint64_t size)
{
	part->name = kstrdup_const(name, GFP_KERNEL);
	if (!part->name) return -ENOMEM;
	part->offset = offset;
	part->mask_flags = mask_flags;
	part->size = size;
	return 0;
}

static int pmt_parse(struct mtd_info *master,
			     const struct mtd_partition **pparts,
			     struct mtd_part_parser_data *data)
{
	struct mtd_partition *parts;
	int err, i;
	u_char *buf;
	u32 pmt_size = sizeof(pt_resident) * MAX_PARTITION_COUNT;
	u8 pmt[PT_SIG_SIZE] = {0};
	pt_resident *pt;
	size_t bytes_read = 0;
	u64 pmt_start_addr = master->size - 6ULL * master->erasesize;
	loff_t pmt_addr;
	u8 max_partition_count = 0;

	dev_dbg(&master->dev, "PMT: enter pmt parser...\n");

	(void)data;
	if (master->size != 0x40000000ULL || master->erasesize != 262144 || master->writesize != 4096)
		return -ENODEV;

	buf = kzalloc(pmt_size, GFP_KERNEL);
	if (buf == NULL)
		return -ENOMEM;

	for (i = 0; i < 2; i++) {
		pmt_addr = pmt_start_addr + i * (loff_t)master->erasesize;

		err = mtd_block_isbad(master, pmt_addr);
		if (err) {
			dev_err(&master->dev,
				"PMT: PMT block %d is bad\n", i);
			err = -EFAULT;
			continue;
		}

		err = mtd_read(master, pmt_addr, sizeof(pmt),
			       &bytes_read, pmt);
		if (err < 0 || bytes_read != sizeof(pmt)) {
			if (!err) err = -EIO;
			dev_err(&master->dev,
				"PMT: read PMT block %d fail\n", i);
			continue;
		}

		if (is_valid_mpt(pmt) == 0 && is_valid_pt(pmt) == 0) {
			dev_err(&master->dev,
				"PMT: not find sig in PMT block %d\n", i);
			err = -EFAULT;
			continue;
		}

		err = mtd_read(master, pmt_addr + PT_SIG_SIZE, pmt_size,
			       &bytes_read, buf);
		if (err < 0 || bytes_read != pmt_size) {
			if (!err) err = -EIO;
			dev_err(&master->dev,
				"PMT: read PMT block %d fail\n", i);
			continue;
		}

		break;
	}

	if (err < 0)
		goto freebuf;

	pt = (pt_resident *)buf;
	for (i = 0 ; i < MAX_PARTITION_COUNT ; i++) {
		if (!pt[i].name[0] || (unsigned char)pt[i].name[0] == 0xff)
			break;
	}
	max_partition_count = i;
	dev_dbg(&master->dev, "pmt there are <%d> parititons.\n",
				max_partition_count);

	/* Never register the scatter's encoded reserved PMT entry. */
	dev_info(&master->dev, "Q10 PMT fresh-format compatibility: records=%u\n", max_partition_count);
	if ((max_partition_count != 44 && max_partition_count != 45) ||
	    (max_partition_count == 45 && (
	    strnlen(pt[44].name, MAX_PARTITION_NAME_LEN) != 3 ||
	    memcmp(pt[44].name, "pmt", 3) || pt[44].size != 0x80000))) {
		err = -EINVAL;
		goto freebuf;
	}
	max_partition_count = 44;
 if(strncmp(pt[43].name,"rootfs_a",MAX_PARTITION_NAME_LEN) ||
  pt[43].offset != 0x22080000ULL || pt[43].size != 0x1de00000ULL) {
  err=-EINVAL;goto freebuf;
 }

	for (i = 0; i < max_partition_count; i++) {
		if (!strnlen(pt[i].name, MAX_PARTITION_NAME_LEN) ||
		    strnlen(pt[i].name, MAX_PARTITION_NAME_LEN) == MAX_PARTITION_NAME_LEN ||
		    !pt[i].size || pt[i].offset >= pmt_start_addr ||
		    pt[i].size > pmt_start_addr - pt[i].offset ||
		    pt[i].offset % master->erasesize || pt[i].size % master->erasesize ||
		    pt[i].offset != (i ? pt[i-1].offset + pt[i-1].size : 0)) {
			err = -EINVAL;
			goto freebuf;
		}
	}
	if (pt[43].offset + pt[43].size != pmt_start_addr) {
		err = -EINVAL;
		goto freebuf;
	}

	parts = kcalloc(max_partition_count,
			sizeof(struct mtd_partition), GFP_KERNEL);
	if (parts == NULL) {
		err = -ENOMEM;
		goto freebuf;
	}

	for (i = 0 ; i < max_partition_count ; i++) {
		err = pmt_add_part(&parts[i], pt[i].name,
				pt[i].offset, i==43 ? 0 : MTD_WRITEABLE, pt[i].size);
		if (err) {
			while (i--) kfree_const(parts[i].name);
			kfree(parts);
			goto freebuf;
		}

	}

	*pparts = parts;
	kfree(buf);
	return max_partition_count;

freebuf:
	kfree(buf);
	return err < 0 ? err : -EINVAL;
};

static struct mtd_part_parser pmt_parser = {
	.owner = THIS_MODULE,
	.parse_fn = pmt_parse,
	.name = "q10-pmt-repartition1",
};

static int __init pmtpart_init(void)
{
	return register_mtd_parser(&pmt_parser);
}

static void __exit pmtpart_exit(void)
{
	deregister_mtd_parser(&pmt_parser);
}

module_init(pmtpart_init);
module_exit(pmtpart_exit);

MODULE_LICENSE("GPL v2");
MODULE_DESCRIPTION("PMT partitioning for flash memories");

int q10_pmt_repartition1_parse(struct mtd_info *master, const struct mtd_partition **parts);
void q10_pmt_repartition1_free(const struct mtd_partition *parts);

int q10_pmt_repartition1_parse(struct mtd_info *master, const struct mtd_partition **parts)
{
    return pmt_parse(master, parts, NULL);
}
EXPORT_SYMBOL_GPL(q10_pmt_repartition1_parse);

void q10_pmt_repartition1_free(const struct mtd_partition *parts)
{
    int i;
    if (!parts) return;
    for (i = 0; i < 44; i++) kfree_const(parts[i].name);
    kfree(parts);
}
EXPORT_SYMBOL_GPL(q10_pmt_repartition1_free);
