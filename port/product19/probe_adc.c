#include <linux/module.h>
#include <linux/delay.h>
#include "batadc.h"
static int __init probe(void){
 int i;
 for(i=0;i<3;i++){
  int x=batadc_sample();
  pr_info("Q19 BATADC raw %d\n",x);
  msleep(100);
 }
 return -ECANCELED;
}
module_init(probe);
MODULE_LICENSE("GPL");
