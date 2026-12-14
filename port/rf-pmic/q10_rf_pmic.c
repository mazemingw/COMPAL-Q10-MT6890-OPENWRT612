// SPDX-License-Identifier: GPL-2.0-only
/* Manual Q10 MT6330 RF LP binding. No voltage, charger or battery writes. */
#include <linux/module.h>
#include <linux/of.h>
#include <linux/spmi.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include "q10-rf-lp-table.h"
struct q10_rf { struct spmi_device *sdev; struct mutex lock; bool applied; };
static int rf_read(struct q10_rf *rf, u16 address, u8 *value)
{ return spmi_ext_register_readl(rf->sdev,address,value,1); }
static int rf_write(struct q10_rf *rf, u16 address, u8 value)
{ return spmi_ext_register_writel(rf->sdev,address,&value,1); }
#include "q10-rf-lp-apply.h"
static ssize_t status_show(struct device *dev, struct device_attribute *attr, char *buf)
{
 struct q10_rf *rf=dev_get_drvdata(dev); int i,used=0,ret; u8 value;
 mutex_lock(&rf->lock);
 used+=sysfs_emit_at(buf,used,"Q10_MT6330_RF_PMIC chip=3030 applied=%u\n",rf->applied);
 for(i=0;i<(int)ARRAY_SIZE(q10_rf_fields);i++) {
  ret=rf_read(rf,q10_rf_fields[i].address,&value);
  if(ret) { mutex_unlock(&rf->lock); return ret; }
  used+=sysfs_emit_at(buf,used,"%04x=%02x mask=%02x wanted=%02x %s\n",q10_rf_fields[i].address,value,q10_rf_fields[i].mask,q10_rf_fields[i].value,q10_rf_fields[i].name);
 }
 mutex_unlock(&rf->lock); return used;
}
static ssize_t apply_store(struct device *dev, struct device_attribute *attr, const char *buf,size_t count)
{
 struct q10_rf *rf=dev_get_drvdata(dev); int ret;
 if(!sysfs_streq(buf,"1")) return -EINVAL;
 mutex_lock(&rf->lock);
 ret=q10_rf_apply(rf);
 if(!ret) rf->applied=true;
 mutex_unlock(&rf->lock);
 return ret?ret:count;
}
static DEVICE_ATTR_RO(status);
static DEVICE_ATTR_WO(apply);
static struct attribute *rf_attrs[]={&dev_attr_status.attr,&dev_attr_apply.attr,NULL};
static const struct attribute_group rf_group={.name="q10_rf",.attrs=rf_attrs};
static int rf_probe(struct spmi_device *sdev)
{
 struct q10_rf *rf; int ret; u8 low,high;
 if(!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand") || sdev->usid!=4) return -ENODEV;
 rf=devm_kzalloc(&sdev->dev,sizeof(*rf),GFP_KERNEL);if(!rf)return -ENOMEM;
 rf->sdev=sdev;mutex_init(&rf->lock);dev_set_drvdata(&sdev->dev,rf);
 ret=rf_read(rf,Q10_MT6330_SWCID0,&low);if(ret)return ret;
 ret=rf_read(rf,Q10_MT6330_SWCID1,&high);if(ret)return ret;
 if(low!=0x30 || high!=0x30) return dev_err_probe(&sdev->dev,-ENODEV,"Unexpected PMIC chip %02x%02x\n",high,low);
 ret=devm_device_add_group(&sdev->dev,&rf_group);if(ret)return ret;
 dev_info(&sdev->dev,"Q10 RF PMIC 3030: read-only until explicit q10_rf/apply\n");
 return 0;
}
static const struct of_device_id rf_match[]={{.compatible="compal,q10-mt6330-rf"},{}};
MODULE_DEVICE_TABLE(of,rf_match);
static struct spmi_driver rf_driver={.probe=rf_probe,.driver={.name="q10-rf-pmic",.of_match_table=rf_match}};
module_spmi_driver(rf_driver);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 manual MT6330 RF LP bindings; masked control fields only");
