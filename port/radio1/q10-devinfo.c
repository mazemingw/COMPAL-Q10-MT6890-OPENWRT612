// SPDX-License-Identifier: GPL-2.0-only
/* Read-only calibration provider from this device's LK copy, not MMIO. */
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/of.h>
#include <linux/nvmem-provider.h>
#include <linux/slab.h>
#include "q10_devinfo.h"
struct q10_devinfo { u8 *data; size_t size; };
static int q10_devinfo_read(void *context, unsigned int offset, void *dest, size_t bytes)
{
	struct q10_devinfo *info = context;
	return q10_devinfo_copy(info->data, info->size, offset, dest, bytes);
}
static int q10_devinfo_probe(struct platform_device *pdev)
{
	struct device_node *chosen;
	struct device *dev = &pdev->dev;
	struct nvmem_config config = {};
	struct q10_devinfo *info;
	const u8 *tag;
	int len, ret;
	size_t bytes;
	chosen = of_find_node_by_path("/chosen");
	if (!chosen) return -ENODEV;
	tag = of_get_property(chosen, "atag,devinfo", &len);
	ret = q10_devinfo_validate(tag, tag ? len : 0, &bytes);
	if (ret) { of_node_put(chosen); return dev_err_probe(dev, ret, "invalid LK devinfo length\n"); }
	info = devm_kzalloc(dev, sizeof(*info), GFP_KERNEL);
	if (!info) { of_node_put(chosen); return -ENOMEM; }
	info->data = devm_kmemdup(dev, tag + 4, bytes, GFP_KERNEL);
	of_node_put(chosen);
	if (!info->data) return -ENOMEM;
	info->size = bytes;
	config.dev = dev;
	config.name = "q10-lk-devinfo";
	config.size = bytes;
	config.stride = 1;
	config.word_size = 1;
	config.read_only = true;
	config.add_legacy_fixed_of_cells = true;
	config.reg_read = q10_devinfo_read;
	config.priv = info;
	ret = PTR_ERR_OR_ZERO(devm_nvmem_register(dev, &config));
	if (!ret) dev_info(dev, "Q10 read-only LK devinfo: %zu words\n", bytes / 4);
	return ret;
}
static const struct of_device_id q10_devinfo_match[] = {
	{ .compatible = "compal,q10-lk-devinfo" }, { }
};
MODULE_DEVICE_TABLE(of, q10_devinfo_match);
static struct platform_driver q10_devinfo_driver = {
	.probe = q10_devinfo_probe,
	.driver = { .name = "q10-lk-devinfo", .of_match_table = q10_devinfo_match },
};
module_platform_driver(q10_devinfo_driver);
MODULE_LICENSE("GPL");
