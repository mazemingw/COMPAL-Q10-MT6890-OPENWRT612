// Q10 NAND v1: only attach the two read-only vendor partitions.
// Private copies go to tmpfs, never back to NAND.
#define _GNU_SOURCE
#include <sys/mount.h>
#include <sys/ioctl.h>
#include <sys/statfs.h>
#include <linux/magic.h>
#include <mtd/ubi-user.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <sys/wait.h>
#include <sys/stat.h>

static int attr(const char *path, const char *key, char *buf) {
 char p[128]; snprintf(p,sizeof p,"%s/%s",path,key);
 FILE *f=fopen(p,"r"); if(!f)return -1;
 int ok=fscanf(f,"%63s",buf); fclose(f); return ok==1?0:-1;
}
static int number(const char *path,const char *key) {
 char b[64],*e; if(attr(path,key,b))return -1;
 long v=strtol(b,&e,0); return *e||v<0||v>0x7fffffff?-1:(int)v;
}
static int check(int n,const char *name,int size){
 char path[64],b[64]; snprintf(path,sizeof path,"/sys/class/mtd/mtd%d",n);
 int flags=number(path,"flags");
 return attr(path,"name",b)||strcmp(b,name)||number(path,"size")!=size||
     flags<0||(n!=43&&(flags&0x400));
}
static int raw(int n,const char *name,int size){
 char path[128];snprintf(path,sizeof path,"/dev/mtd%d",n);
 int in=open(path,O_RDONLY|O_CLOEXEC);if(in<0)return -1;
 snprintf(path,sizeof path,"root/dev/block/%s",name);
 int out=open(path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);
 if(out<0){close(in);return -1;}
 char buf[65536];int nonempty=0;
 while(size>0){
  ssize_t k=read(in,buf,sizeof buf);
  if(k<=0||k>size||write(out,buf,k)!=k)break;
  if(!nonempty)for(int i=0;i<k;i++)if(buf[i]!=0xff&&buf[i]!=0){nonempty=1;break;}
  size-=k;
 }
 close(in);return close(out)||size||(!nonempty&&n==14);
}
static int volume(int id,const char *name,const char *target){
 char source[80];snprintf(source,sizeof source,"ubi%d:%s",id,name);
 if(mount(source,".factory","ubifs",MS_RDONLY|MS_NOATIME|MS_NODEV|MS_NOSUID|MS_NOEXEC,NULL)){
  perror(source);return -1;
 }
 pid_t p=fork(); int status=0;
 if(!p){execl("/bin/cp","cp","-a",".factory/.",target,(char*)NULL);_exit(127);}
 int failed=p<0||waitpid(p,&status,0)!=p||!WIFEXITED(status)||WEXITSTATUS(status);
 if(umount(".factory")){perror("umount");return -1;}
 return failed;
}
static int load(int n){
 int fd=open("/dev/ubi_ctrl",O_RDWR|O_CLOEXEC);if(fd<0){perror("ubi_ctrl");return -1;}
 struct ubi_attach_req req={.ubi_num=UBI_DEV_NUM_AUTO,.mtd_num=n,.vid_hdr_offset=4096,.disable_fm=1};
 if(ioctl(fd,UBI_IOCATT,&req)<0){perror("UBI_IOCATT");close(fd);return -1;}
 int id=req.ubi_num;
 char path[64];snprintf(path,sizeof path,"/sys/class/ubi/ubi%d",id);
 if(id==0||number(path,"mtd_num")!=n){close(fd);return -1;}
 int failed=number(path,"ro_mode")!=1;
 if(!failed){
  if(n==10)failed=volume(id,"protect1","root/mnt/vendor/protect_f")||
    volume(id,"protect2","root/mnt/vendor/protect_s")||volume(id,"nvcfg","root/mnt/vendor/nvcfg");
  else failed=volume(id,"nvdata","root/mnt/vendor/nvdata");
 }
 if(ioctl(fd,UBI_IOCDET,&id)){perror("UBI_IOCDET");failed=1;}
 close(fd);return failed;
}
int main(void){
 struct statfs st;umask(077);
 if(statfs(".",&st)||st.f_type!=TMPFS_MAGIC||access("root/dev/block/by-name",F_OK)||
    check(43,"rootfs_a",0x1de00000)||check(10,"protect",0x4700000)||check(11,"nvdata",0x2c00000)||
    check(14,"nvram",0x2000000)||check(2,"proinfo",0x100000)||check(4,"para",0x100000)){
  fprintf(stderr,"Q10_FACTORY_LAYOUT_OR_RO_CHECK_FAILED\n");return 1;
 }
 if(mkdir(".factory",0700))return 2;
 if(load(10)){fprintf(stderr,"Q10_PROTECT_READ_FAILED\n");return 3;}
 if(load(11)){fprintf(stderr,"Q10_NVDATA_READ_FAILED\n");return 4;}
 if(rmdir(".factory")||raw(14,"nvram",0x2000000)||raw(2,"proinfo",0x100000)||raw(4,"para",0x100000)){
  fprintf(stderr,"Q10_RAW_READ_FAILED\n");return 5;
 }
 puts("Q10_FACTORY_READ_ONLY_OK");return 0;
}
