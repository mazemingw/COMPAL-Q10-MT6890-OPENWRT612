#include <linux/vmalloc.h>
// QEMU only. No write operations. Treat image tail as erased NAND.
#include <linux/module.h>
#include <linux/mtd/mtd.h>
#include <linux/fs.h>
static struct mtd_info chip[44];
static char label[44][20];
static int rd(struct mtd_info *m,loff_t from,size_t len,size_t *done,u_char *buf)
{
 ssize_t n=0;
 memset(buf,0xff,len);
 if(m->priv)memcpy(buf,(char*)m->priv+from,len);
 if(n<0)return n;
 *done=len;
 return 0;
}
static int wr(struct mtd_info*m,loff_t to,size_t n,size_t*ret,const u_char*p){
 memcpy((char*)m->priv+to,p,n);*ret=n;return 0;}
static int deny(struct mtd_info *m,struct erase_info *e){if(!m->priv)return -EROFS;memset((char*)m->priv+e->addr,0xff,e->len);return 0;}
static int bad(struct mtd_info *m,loff_t ofs){return 0;}
static int __init loadmock(void){
 int i;
 for(i=0;i<44;i++){
  struct mtd_info *m=chip+i;
  const char *f=NULL;
  m->type=MTD_NANDFLASH;
  m->flags=MTD_CAP_NANDFLASH & ~MTD_WRITEABLE;
  m->size=1048576;
  m->writesize=4096;m->erasesize=262144;m->writebufsize=4096;
  snprintf(label[i],20,"dummy%d",i);m->name=label[i];
  m->_erase=deny;m->_read=rd;m->_block_isbad=bad;m->owner=THIS_MODULE;
  switch(i){
  case 2:f="proinfo";break;
  case 4:f="para";break;
  case 10:f="protect";m->size=0x4700000;break;
  case 11:f="nvdata";m->size=0x2c00000;break;
  case 14:f="nvram";m->size=0x2000000;break;
  case 43:f="rootfs_a";m->size=0x1de00000;break;
  }
  if(i==43){
   m->name=f;m->flags=MTD_CAP_NANDFLASH;m->_write=wr;
   m->priv=vmalloc(m->size);if(!m->priv)return -ENOMEM;
   memset(m->priv,0xff,m->size);
   struct file *src=filp_open("/raw",O_RDONLY,0);loff_t pos=0;
   if(IS_ERR(src)||kernel_read(src,m->priv,i_size_read(file_inode(src)),&pos)<0)return -EINVAL;
   filp_close(src,NULL);
  }
  if(mtd_device_register(m,NULL,0))return -EINVAL;
 }
 return 0;
}
module_init(loadmock);
MODULE_LICENSE("GPL");
