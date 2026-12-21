// P16-P18 bench diagnostic. No register writes, no persistent module.
#include <linux/module.h>
#include <linux/i2c.h>
static int __init observe(void)
{
 struct i2c_adapter *ad=i2c_get_adapter(4);
 const u8 regs[]={1,2,3,4,6,7,0x12,0x13,0x14,0x42,0x50,0x51};
 int i;union i2c_smbus_data d;
 if(!ad)return -ENODEV;
 for(i=0;i<ARRAY_SIZE(regs);i++)
 if(!i2c_smbus_xfer(ad,0x5b,0,I2C_SMBUS_READ,regs[i],I2C_SMBUS_BYTE_DATA,&d))
 pr_info("q19-observe %02x=%02x\n",regs[i],d.byte);
 i2c_put_adapter(ad);
 return -ECANCELED;
}
module_init(observe);
MODULE_LICENSE("GPL");
