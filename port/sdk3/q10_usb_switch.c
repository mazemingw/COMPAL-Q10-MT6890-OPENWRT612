// SPDX-License-Identifier: GPL-2.0-only
/* Q10 stock DT typec_switch: PTN36241G C1=GPIO95 high, C2=GPIO94
 * high-Z/no bias; FUSB304 enable=GPIO92 low, select=GPIO93 high/low.
 * Values follow the supplied SDK ptn36241g.c/fusb304.c, not an EVB guess.
 * These are USB data-path controls; VBUS/charging registers are untouched.
 */
#include <linux/module.h>
#include <linux/device.h>
#include <linux/of.h>
#include <linux/gpio/driver.h>
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/pinctrl/pinconf-generic.h>
#include <linux/pinctrl/consumer.h>
#include <linux/pinctrl/machine.h>
#include <linux/platform_device.h>
static struct platform_device *bias_device;
static struct pinctrl *bias_pinctrl;
static unsigned long c2_bias[]={PIN_CONF_PACKED(PIN_CONFIG_BIAS_DISABLE,0)};
static struct pinctrl_map c2_map[]={
 {.dev_name="q10-usb-bias",.name="default",.type=PIN_MAP_TYPE_CONFIGS_GROUP,
  .ctrl_dev_name="10005000.pinctrl",.data.configs={.group_or_pin="GPIO94",.configs=c2_bias,.num_configs=1}}
};
static struct gpio_chip *chip;
static struct gpio_device *gpio_dev;
static struct gpio_desc *pins[4];
static int old_direction[4],old_value[4];
static int orientation=1;
static int set_orientation(const char *v,const struct kernel_param *p)
{
 int value,ret=kstrtoint(v,0,&value);if(ret)return ret;
 if(value!=1&&value!=2)return -EINVAL;
 orientation=value;
 if(pins[1])gpiod_set_value_cansleep(pins[1],value==1);
 return 0;
}
static const struct kernel_param_ops orientation_ops={.set=set_orientation,.get=param_get_int};
module_param_cb(orientation,&orientation_ops,&orientation,0644);
MODULE_PARM_DESC(orientation,"SDK orientation: 1 normal/CC1, 2 reverse/CC2");
static int match_chip(struct gpio_chip *gc,const void *unused)
{
 return gc->parent&&gc->ngpio>95&&of_device_is_compatible(gc->parent->of_node,"mediatek,mt6880-pinctrl");
}
static void restore_pins(void)
{
 int i;
 if(bias_pinctrl){pinctrl_put(bias_pinctrl);bias_pinctrl=NULL;}
 if(bias_device){platform_device_unregister(bias_device);bias_device=NULL;pinctrl_unregister_mappings(c2_map);}
 for(i=3;i>=0;i--)if(pins[i]){
  if(old_direction[i]==0)gpiod_direction_output(pins[i],old_value[i]);else gpiod_direction_input(pins[i]);
  gpiochip_free_own_desc(pins[i]);pins[i]=NULL;
 }
 if(gpio_dev){gpio_device_put(gpio_dev);gpio_dev=NULL;}
}
static int __init q10_switch_init(void)
{
 int i,ret,stage=0;
 if(!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))return -ENODEV;
 gpio_dev=gpio_device_find(NULL,match_chip);if(!gpio_dev)return -ENODEV;
 chip=gpio_device_get_chip(gpio_dev);if(!chip){gpio_device_put(gpio_dev);gpio_dev=NULL;return -ENODEV;}
 for(i=0;i<4;i++){
  pins[i]=gpiochip_request_own_desc(chip,92+i,"q10-usb-data-switch",GPIO_ACTIVE_HIGH,GPIOD_ASIS);
  if(IS_ERR(pins[i])){ret=PTR_ERR(pins[i]);pins[i]=NULL;goto fail;}
  old_direction[i]=gpiod_get_direction(pins[i]);old_value[i]=gpiod_get_value_cansleep(pins[i]);
 }
 stage=1;ret=gpiod_direction_output(pins[3],1);if(ret)goto fail;
 ret=gpiod_direction_input(pins[2]);if(ret)goto fail;
 /* Paris exposes group config setters, not pin_config_set. Use its native
  * pinctrl group path, exactly as the stock c2_active DT state does. */
 stage=2;ret=pinctrl_register_mappings(c2_map,ARRAY_SIZE(c2_map));if(ret)goto fail;
 bias_device=platform_device_register_simple("q10-usb-bias",PLATFORM_DEVID_NONE,NULL,0);
 if(IS_ERR(bias_device)){ret=PTR_ERR(bias_device);bias_device=NULL;pinctrl_unregister_mappings(c2_map);goto fail;}
 bias_pinctrl=pinctrl_get_select_default(&bias_device->dev);
 if(IS_ERR(bias_pinctrl)){ret=PTR_ERR(bias_pinctrl);bias_pinctrl=NULL;goto fail;}
 stage=3;
 ret=gpiod_direction_output(pins[0],0);if(ret)goto fail;
 ret=gpiod_direction_output(pins[1],orientation==1);if(ret)goto fail;
 pr_info("Q10 USB3 data switch: PTN active, FUSB orientation=%d (GPIO92..95)\n",orientation);
 return 0;
fail:pr_err("Q10 USB3 switch init failed: stage=%d error=%d\n",stage,ret);restore_pins();return ret;
}
static void __exit q10_switch_exit(void){restore_pins();}
module_init(q10_switch_init);module_exit(q10_switch_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 stock USB Type-C redriver and lane mux");
