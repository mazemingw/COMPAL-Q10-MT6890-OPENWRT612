// SPDX-License-Identifier: GPL-2.0-only
/* One eraseblock program/read/restore on the original unmounted user_data. */
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <mtd/mtd-user.h>
#define BLOCK 262144
static int erase(int fd,off_t at){struct erase_info_user e={.start=at,.length=BLOCK};return ioctl(fd,MEMERASE,&e);}
int main(void)
{
 char name[32]={0};FILE *n=fopen("/sys/class/mtd/mtd45/name","r");if(!n)return 2;
 if(!fgets(name,sizeof(name),n))return 2;fclose(n);if(strcmp(name,"user_data\n"))return 2;
 if(access("/sys/class/ubi/ubi0",F_OK)==0)return 3;
 int fd=open("/dev/mtd45",O_RDWR);struct mtd_info_user info;
 if(fd<0||ioctl(fd,MEMGETINFO,&info)||info.size!=0xde00000||info.erasesize!=BLOCK||info.writesize!=4096)return 4;
 loff_t at=info.size-BLOCK;
 if(ioctl(fd,MEMGETBADBLOCK,&at)!=0)return 5;
 unsigned char *orig=malloc(BLOCK),*trial=malloc(BLOCK),*readback=malloc(BLOCK);
 if(!orig||!trial||!readback||pread(fd,orig,BLOCK,at)!=BLOCK)return 6;
 int saved=open("/tmp/q10-nand-write-original.bin",O_CREAT|O_TRUNC|O_WRONLY,0600);
 if(saved<0||write(saved,orig,BLOCK)!=BLOCK||fsync(saved))return 7;close(saved);
 for(unsigned int i=0;i<BLOCK;i++)trial[i]=(unsigned char)((i*73U)^(i>>8)^0xa5U);
 printf("Q10_WRITE_TRIAL offset=%llx length=%x\n",(unsigned long long)at,BLOCK);fflush(stdout);
 int pass=0;
 if(erase(fd,at)){perror("initial erase");return 8;}
 if(pwrite(fd,trial,BLOCK,at)!=BLOCK)perror("program");
 else if(pread(fd,readback,BLOCK,at)!=BLOCK)perror("read trial");
 else if(memcmp(trial,readback,BLOCK))puts("PROGRAM_COMPARE_FAILED");
 else {puts("Q10_NAND_PROGRAM_READ_PASS");pass=1;}
 if(erase(fd,at)){perror("restore erase");return 9;}
 int blank=1;for(unsigned int i=0;i<BLOCK;i++)if(orig[i]!=255){blank=0;break;}
 if(!blank&&pwrite(fd,orig,BLOCK,at)!=BLOCK){perror("restore program");return 10;}
 if(pread(fd,readback,BLOCK,at)!=BLOCK||memcmp(orig,readback,BLOCK)){puts("RESTORE_COMPARE_FAILED");return 11;}
 puts("Q10_NAND_ORIGINAL_RESTORED");close(fd);return pass?0:12;
}
