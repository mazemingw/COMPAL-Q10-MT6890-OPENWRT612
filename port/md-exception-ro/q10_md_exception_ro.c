// SPDX-License-Identifier: GPL-2.0-only
/* Q10 MODEM2: snapshot only the runtime-confirmed MDCCCI/MDSS shared RAM.
 * No MMIO control registers, address parameters, writes or live mappings.
 */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/of.h>
#include <linux/sysfs.h>
#include <linux/kobject.h>
#include <linux/slab.h>
#define Q10_EE_PHYS 0x7e400000
#define Q10_EE_SIZE 0x6800
static void *snapshot;
static ssize_t read_snapshot(struct file *file, struct kobject *kobj,
 struct bin_attribute *attr, char *buf, loff_t off, size_t count)
{
 if (off < 0) return -EINVAL;
 if (off >= Q10_EE_SIZE) return 0;
 count = min_t(size_t, count, Q10_EE_SIZE - off);
 memcpy(buf, snapshot + off, count);
 return count;
}
static struct bin_attribute snapshot_attr = {
 .attr = {.name="q10_md_exception_ro", .mode=0400},
 .size=Q10_EE_SIZE, .read=read_snapshot,
};
static int __init snapshot_init(void)
{
 void __iomem *mapped; int ret;
 if (!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand")) return -ENODEV;
 snapshot=kmalloc(Q10_EE_SIZE,GFP_KERNEL);
 if (!snapshot) return -ENOMEM;
 mapped=ioremap(Q10_EE_PHYS,Q10_EE_SIZE);
 if (!mapped) { kfree(snapshot); return -ENOMEM; }
 memcpy_fromio(snapshot,mapped,Q10_EE_SIZE);
 iounmap(mapped);
 ret=sysfs_create_bin_file(kernel_kobj,&snapshot_attr);
 if (ret) kfree(snapshot);
 return ret;
}
static void __exit snapshot_exit(void)
{
 sysfs_remove_bin_file(kernel_kobj,&snapshot_attr);
 kfree(snapshot);
}
module_init(snapshot_init);module_exit(snapshot_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 fixed read-only MD exception RAM snapshot");
