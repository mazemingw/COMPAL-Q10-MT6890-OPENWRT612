/* MT6330 AUXADC BATADC from Q10 DTS. SDK MT6330_AUXADC_RQST0 bit 0,
 * MT6330_AUXADC_ADC22_L / ADC22_H (AP) ready bit 7. No regulator writes. */
#include <linux/of.h>
#include <linux/spmi.h>
static int batadc_sample(void)
{
 struct device_node *np; struct spmi_device *s;
 u8 id[2],v[2],start=1,req;int n,ret;
 np=of_find_compatible_node(NULL,NULL,"compal,q10-mt6330-rf");
 if(!np)return -ENODEV;
 s=spmi_find_device_by_of_node(np);of_node_put(np);
 if(!s)return -ENODEV;
 ret=spmi_ext_register_readl(s,0xa,id,2);
 if(ret||id[0]!=0x30||id[1]!=0x30){ret=-ENODEV;goto out;}
 ret=spmi_ext_register_readl(s,0x1108,&req,1);
 if(ret||req){ret=-EBUSY;goto out;}
 ret=spmi_ext_register_writel(s,0x1108,&start,1);
 if(ret)goto out;
 usleep_range(1300,1600);
 for(n=0;n<20;n++){
  ret=spmi_ext_register_readl(s,0x10b0,v,2);
  if(ret)goto out;
  if(v[1]&128){ret=v[0]|((v[1]&127)<<8);goto out;}
  usleep_range(1000,1200);
 }
 ret=-ETIMEDOUT;
out:
 put_device(&s->dev);
 return ret;
}
