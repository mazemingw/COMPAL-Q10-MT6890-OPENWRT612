// SPDX-License-Identifier: GPL-2.0-only
/* Q10 stock board: SGM7220 at I2C4:0x47, ORIENT on GPIO18.
 * Read-only Type-C registers; no VBUS, current advertisement or charger writes.
 * Datasheet register 0x09 bit5 is CC2. Stock boot logs drive ORIENT high for CC2.
 */
#include <linux/module.h>
#include <linux/power_supply.h>
#include <linux/i2c.h>
#include <linux/of.h>
#include <linux/gpio/driver.h>
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/workqueue.h>
struct q10_typec {
 struct i2c_client *client;
 struct gpio_device *gpio_dev;
 struct gpio_desc *orient;
 struct delayed_work work;
 int old_dir,old_value,last_dir,last_state;
};
static struct i2c_client *board_client;
static int match_chip(struct gpio_chip *gc,const void *unused)
{
 return gc->parent&&gc->ngpio>18&&of_device_is_compatible(gc->parent->of_node,"mediatek,mt6880-pinctrl");
}
static int sample(struct q10_typec *q)
{
 int value=i2c_smbus_read_byte_data(q->client,9),dir,state;
 if(value<0)return value;
 state=(value>>6)&3;dir=(value>>5)&1;
 if(state==1||state==2){
  if(dir!=q->last_dir){
   int ret=gpiod_direction_output(q->orient,dir);if(ret)return ret;
   q->last_dir=dir;
  }
 }
 if(state!=q->last_state){
  struct power_supply *psy=power_supply_get_by_name("q10-rt9467");
  if(psy){
   power_supply_external_power_changed(psy);
   power_supply_put(psy);
  }
  dev_info(&q->client->dev,"Q10 Type-C state=%d CC%d GPIO18=%d (status=%02x)\n",state,dir+1,q->last_dir,value);
  q->last_state=state;
 }
 return value;
}
static void update(struct work_struct *work)
{
 struct q10_typec *q=container_of(to_delayed_work(work),struct q10_typec,work);
 sample(q);schedule_delayed_work(&q->work,msecs_to_jiffies(100));
}
static ssize_t status_show(struct device *dev,struct device_attribute *attr,char *buf)
{
 struct q10_typec *q=dev_get_drvdata(dev);
 int s=i2c_smbus_read_byte_data(q->client,9);
 if(s<0)return s;
 return sysfs_emit(buf,"status=0x%02x\nattached=%d\ncc=%d\norient_gpio=18\norient_level=%d\n",s,(s>>6)&3,((s>>5)&1)+1,gpiod_get_value_cansleep(q->orient));
}
static DEVICE_ATTR_RO(status);
static struct attribute *attrs[]={&dev_attr_status.attr,NULL};
static const struct attribute_group group={.attrs=attrs};
static int probe(struct i2c_client *client)
{
 static const u8 expected[]={0x30,0x32,0x33,0x42,0x53,0x55,0x54,0};
 struct q10_typec *q;struct gpio_chip *gc;int i,ret;
 for(i=0;i<ARRAY_SIZE(expected);i++){
  ret=i2c_smbus_read_byte_data(client,i);if(ret<0)return ret;if(ret!=expected[i])return -ENODEV;
 }
 q=devm_kzalloc(&client->dev,sizeof(*q),GFP_KERNEL);if(!q)return -ENOMEM;
 q->client=client;q->last_dir=q->last_state=-1;
 q->gpio_dev=gpio_device_find(NULL,match_chip);if(!q->gpio_dev)return -ENODEV;
 gc=gpio_device_get_chip(q->gpio_dev);if(!gc){ret=-ENODEV;goto put;}
 q->orient=gpiochip_request_own_desc(gc,18,"q10-sgm7220-orient",GPIO_ACTIVE_HIGH,GPIOD_ASIS);
 if(IS_ERR(q->orient)){ret=PTR_ERR(q->orient);goto put;}
 q->old_dir=gpiod_get_direction(q->orient);q->old_value=gpiod_get_value_cansleep(q->orient);
 i2c_set_clientdata(client,q);INIT_DELAYED_WORK(&q->work,update);
 ret=sample(q);if(ret<0)goto restore;
 ret=devm_device_add_group(&client->dev,&group);if(ret)goto restore;
 schedule_delayed_work(&q->work,msecs_to_jiffies(100));return 0;
restore:
 if(q->old_dir==0)gpiod_direction_output(q->orient,q->old_value);else gpiod_direction_input(q->orient);
 gpiochip_free_own_desc(q->orient);
put:gpio_device_put(q->gpio_dev);return ret;
}
static void remove_client(struct i2c_client *client)
{
 struct q10_typec *q=i2c_get_clientdata(client);
 cancel_delayed_work_sync(&q->work);
 if(q->old_dir==0)gpiod_direction_output(q->orient,q->old_value);else gpiod_direction_input(q->orient);
 gpiochip_free_own_desc(q->orient);gpio_device_put(q->gpio_dev);
}
static const struct i2c_device_id ids[]={{"q10-sgm7220",0},{}};
MODULE_DEVICE_TABLE(i2c,ids);
static struct i2c_driver driver={.driver={.name="q10-sgm7220"},.probe=probe,.remove=remove_client,.id_table=ids};
static int __init start(void)
{
 struct i2c_adapter *a;struct i2c_board_info info={I2C_BOARD_INFO("q10-sgm7220",0x47)};int ret;
 if(!of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand"))return -ENODEV;
 ret=i2c_add_driver(&driver);if(ret)return ret;
 a=i2c_get_adapter(4);if(!a){ret=-EPROBE_DEFER;goto del;}
 board_client=i2c_new_client_device(a,&info);i2c_put_adapter(a);
 if(IS_ERR(board_client)){ret=PTR_ERR(board_client);goto del;}
 if(!board_client->dev.driver){i2c_unregister_device(board_client);ret=-ENODEV;goto del;}
 return 0;
del:i2c_del_driver(&driver);return ret;
}
static void __exit stop(void){i2c_unregister_device(board_client);i2c_del_driver(&driver);}
module_init(start);module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Q10 SGM7220 Type-C orientation using stock GPIO18");
