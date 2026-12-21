static int update(struct q10_power *q,u8 reg,u8 mask,u8 val)
{
 int old=rd(q,reg);
 if(old<0)return old;
 return i2c_smbus_write_byte_data(q->client,reg,(old&~mask)|(val&mask));
}
static ssize_t source_show(struct device *dev,struct device_attribute *a,char *buf)
{
 struct q10_power *q=dev_get_drvdata(dev);
 int dp,pg;
 mutex_lock(&q->lock);dp=rd(q,0x13);pg=rd(q,0x50);mutex_unlock(&q->lock);
 if(dp<0||pg<0)return -EIO;
 return sysfs_emit(buf,"%d\n",(pg&0x80)?(dp&7):0);
}
static DEVICE_ATTR_RO(source);
