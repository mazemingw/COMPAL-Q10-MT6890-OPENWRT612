// SPDX-License-Identifier: GPL-2.0-only
/* Read ownership first; attach only Q10 user_data carrying q10_overlay. */
#define _GNU_SOURCE
#include <sys/types.h>
#include <sys/stat.h>
#include <sys/ioctl.h>
#include <sys/sysmacros.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <mtd/mtd-user.h>
#include <mtd/ubi-user.h>
static uint32_t be32(const unsigned char *p){return (uint32_t)p[0]<<24|(uint32_t)p[1]<<16|(uint32_t)p[2]<<8|p[3];}
static uint32_t crc(const unsigned char *p,size_t n){uint32_t c=~0U;while(n--){c^=*p++;for(int j=0;j<8;j++)c=(c>>1)^((0U-(c&1))&0xedb88320);}return c;}
static int read_at(int fd,void *p,size_t n,off_t at){return pread(fd,p,n,at)==(ssize_t)n?0:-1;}
static int owned(int fd,int image)
{
 unsigned char ec[64],vid[64],record[172];
 for(int block=0;block<16;block++){
  loff_t at=(loff_t)block*262144;
  if(!image){int bad=ioctl(fd,MEMGETBADBLOCK,&at);if(bad<0)return 0;if(bad)continue;}
  if(read_at(fd,ec,64,at)||be32(ec)!=0x55424923||ec[4]!=1||be32(ec+60)!=crc(ec,60))continue;
  if(be32(ec+16)!=4096||be32(ec+20)!=8192)continue;
  if(read_at(fd,vid,64,at+4096)||be32(vid)!=0x55424921||vid[4]!=1||be32(vid+60)!=crc(vid,60))continue;
  if(be32(vid+8)!=0x7fffefffU||be32(vid+12)>1)continue;
  if(read_at(fd,record,172,at+8192)||be32(record+168)!=crc(record,168))continue;
  if(record[12]!=1||record[13]!=0||record[14]!=0||record[15]!=11||(record[144]&~1U))continue;
  if(memcmp(record+16,"q10_overlay",11)||record[27]!=0)continue;
  if(be32(record)<17||be32(record)>878||be32(record+4)!=1||be32(record+8)!=0)continue;
  return 1;
 }
 return 0;
}
static int node(const char *sys,const char *path)
{
 FILE *f=fopen(sys,"r");unsigned int ma,mi;struct stat st;
 if(!f)return -1;
 int n=fscanf(f,"%u:%u",&ma,&mi);fclose(f);if(n!=2)return -1;
 if(!stat(path,&st))return S_ISCHR(st.st_mode)&&major(st.st_rdev)==ma&&minor(st.st_rdev)==mi?0:-1;
 return mknod(path,S_IFCHR|0600,makedev(ma,mi));
}
int main(int argc,char **argv)
{
 int fd,image,yes;struct mtd_info_user info;
 if(argc!=3)return 2;
 image=!strcmp(argv[1],"inspect-image");
 if(image){fd=open(argv[2],O_RDONLY);if(fd<0)return 3;yes=owned(fd,1);close(fd);return yes?0:4;}
 if(strcmp(argv[2],"/dev/mtd45")||node("/sys/class/mtd/mtd45/dev","/dev/mtd45"))return 5;
 FILE *name=fopen("/sys/class/mtd/mtd45/name","r");char part[32]={0};
 if(!name)return 5;
 if(!fgets(part,sizeof(part),name)){fclose(name);return 5;}fclose(name);
 if(strcmp(part,"user_data\n"))return 5;
 fd=open(argv[2],O_RDONLY);if(fd<0)return 6;
 if(ioctl(fd,MEMGETINFO,&info)||info.size!=0xde00000||info.erasesize!=262144||info.writesize!=4096){close(fd);return 7;}
 yes=owned(fd,0);close(fd);if(!yes)return 8;
 if(!strcmp(argv[1],"inspect")){puts("Q10_OWNED_OVERLAY_IMAGE");return 0;}
 if(strcmp(argv[1],"attach")&&strcmp(argv[1],"detach"))return 2;
 if(node("/sys/class/misc/ubi_ctrl/dev","/dev/ubi_ctrl"))return 9;
 fd=open("/dev/ubi_ctrl",O_RDWR);if(fd<0)return 9;
 if(!strcmp(argv[1],"detach")){int number=0;int r=ioctl(fd,UBI_IOCDET,&number);close(fd);return r?11:0;}
 struct ubi_attach_req request={.ubi_num=0,.mtd_num=45,.vid_hdr_offset=4096};
 int ret=ioctl(fd,UBI_IOCATT,&request);close(fd);
 if(ret){perror("UBI attach user_data");return 10;}
 puts("Q10_OWNED_OVERLAY_ATTACHED");return 0;
}
