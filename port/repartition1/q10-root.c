// SPDX-License-Identifier: GPL-2.0-only
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <linux/watchdog.h>
#include <mtd/ubi-user.h>
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"watchdog-stop")) {
  int fd=open("/dev/watchdog",O_WRONLY);if(fd<0){perror("watchdog");return 3;}
  int option=WDIOS_DISABLECARD,ret=ioctl(fd,WDIOC_SETOPTIONS,&option);
  if(ret)perror("watchdog disable");
  if(write(fd,"V",1)!=1)perror("watchdog magic close");
  close(fd);return ret?4:0;
 }
 if(strcmp(argv[1],"attach"))return 2;
 char name[32]={0};unsigned long long bytes=0;
 FILE *f=fopen("/sys/class/mtd/mtd43/name","r");if(!f)return 5;
 if(!fgets(name,sizeof(name),f)){fclose(f);return 5;}fclose(f);
 f=fopen("/sys/class/mtd/mtd43/size","r");if(!f)return 5;
 int count=fscanf(f,"%llu",&bytes);fclose(f);
 if(strcmp(name,"rootfs_a\n")||count!=1||bytes!=501219328ULL)return 6;
 int fd=open("/dev/ubi_ctrl",O_RDWR);if(fd<0){perror("ubi_ctrl");return 7;}
 struct ubi_attach_req req={.ubi_num=0,.mtd_num=43,.vid_hdr_offset=4096};
 int ret=ioctl(fd,UBI_IOCATT,&req);if(ret)perror("attach rootfs_a");close(fd);
 return ret?8:0;
}
