// SPDX-License-Identifier: GPL-2.0-only
// Lab91 ordinary DT only. Never write to power sysfs.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#ifndef PREFIX
#define PREFIX ""
#endif
#define DT PREFIX "/proc/device-tree/i2c@11c44000/charger@5b/compatible"
#define TELE PREFIX "/sys/bus/i2c/devices/4-005b/q10_power/telemetry"
#define DIR PREFIX "/etc/q10"
#define LOG DIR "/zero-voltage.csv"
#define MARK PREFIX "/tmp/q10-zero-started"
#define CAP (512*1024)
#define NA INT_MIN
static volatile sig_atomic_t stop;
static void finish(int sig) { (void)sig; stop=1; }

static int field(const char *s,const char *key)
{
 size_t n=strlen(key);
 while (*s) {
  if (!strncmp(s,key,n) && s[n]=='=') {
   char *end;
   errno=0;
   long v=strtol(s+n+1,&end,10);
   if (errno || end==s+n+1 || *end!='\n' || v<=INT_MIN || v>INT_MAX) return NA;
   return (int)v;
  }
  s=strchr(s,'\n');
  if (!s) break;
  s++;
 }
 return NA;
}

static int read_file(const char *name,char *buf,size_t n)
{
 int fd=open(name,O_RDONLY|O_CLOEXEC);
 if (fd<0) return -1;
 ssize_t len=read(fd,buf,n-1);
 close(fd);
 if (len<=0) return -1;
 buf[len]=0;
 return len;
}

static int sync_dir(void)
{
 int fd=open(DIR,O_RDONLY|O_DIRECTORY);
 if (fd<0) return -1;
 int rc=fsync(fd);
 close(fd);
 return rc;
}

static int append(const char *line)
{
 static const char header[]="boot_id,unix_s,uptime_s,event,soc_50e,vbat_uv,estimated_uv,rest_uv,vbus_uv,ibus_ua,ibat_ua,status,ntc_mc,batadc_raw\n";
 int fd=open(LOG,O_RDWR|O_APPEND|O_CREAT|O_NOFOLLOW|O_NONBLOCK,0600);
 if (fd<0) return -1;
 struct stat st;
 int rc=-1;
 if (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_nlink!=1) goto out;
 if (st.st_size+(off_t)strlen(line)>CAP) {
  close(fd);
  if (rename(LOG,LOG ".1") || sync_dir()) return -1;
  fd=open(LOG,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
  if (fd<0) return -1;
  st.st_size=0;
 } else if (st.st_size) {
  // Drop only an incomplete final row after a power cut.
  char tail[512];
  size_t n=st.st_size>(off_t)sizeof tail?sizeof tail:(size_t)st.st_size;
  if (pread(fd,tail,n,st.st_size-n)!=(ssize_t)n) goto out;
  size_t end=n;
  while (end && tail[end-1]!='\n') end--;
  if (end!=n) {
   if (!end && st.st_size>(off_t)n) goto out;
   st.st_size-=n-end;
   if (ftruncate(fd,st.st_size)) goto out;
  }
 }
 if (!st.st_size && write(fd,header,sizeof header-1)!=sizeof header-1) goto out;
 size_t len=strlen(line);
 if (write(fd,line,len)!=(ssize_t)len || fsync(fd)) goto out;
 rc=st.st_size?0:sync_dir();
out:
 if (close(fd)) rc=-1;
 return rc;
}

static bool active;
static char boot[64];
static int sample(bool last)
{
 char buf[4096],line[512];
 if (read_file(TELE,buf,sizeof buf)<0 || field(buf,"board_mode")!=0 ||
     field(buf,"cell_50e")!=1 || field(buf,"adc_error")!=0) return 0;
 int v=field(buf,"vbat_uv"),soc=field(buf,"soc_50e");
 if (v<=2500000 || v>=5000000 || (!active && soc!=0)) return 0;
 bool first=!active;
 if (first) {
  active=true;
  int fd=open(MARK,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
  if (fd>=0) close(fd);
 }
 struct timespec uptime;
 if (clock_gettime(CLOCK_BOOTTIME,&uptime)) return -1;
 char percent[5]="";
 if (soc>=0 && soc<=100) snprintf(percent,sizeof percent,"%d",soc);
 int n=snprintf(line,sizeof line,"%s,%lld,%lld,%s,%s,%d",boot,
  (long long)time(NULL),(long long)uptime.tv_sec,last?"stop":first?"zero":"sample",
  percent,v);
 const char *key[]={"estimated_uv","rest_uv","vbus_uv","ibus_ua","ibat_ua",
                    "status","ntc_mc","batadc_raw"};
 for (size_t i=0;i<sizeof key/sizeof *key;i++) {
  if (n<0 || n>(int)sizeof line-16) return -1;
  int x=field(buf,key[i]);
  line[n++]=',';
  if (x!=NA) n+=snprintf(line+n,sizeof line-n,"%d",x);
 }
 line[n++]='\n';
 line[n]=0;
 return append(line);
}

int main(void)
{
 static const char normal[]="compal,q10-rt9467-telemetry";
 char dt[96];
 if (read_file(DT,dt,sizeof dt)!=sizeof normal || memcmp(dt,normal,sizeof normal)) return 0;
 if (read_file(PREFIX "/proc/sys/kernel/random/boot_id",boot,sizeof boot)<0) return 1;
 boot[strcspn(boot,"\r\n")]=0;
 active=access(MARK,F_OK)==0;
 struct sigaction sa={.sa_handler=finish};
 sigemptyset(&sa.sa_mask);
 sigaction(SIGTERM,&sa,NULL);
 sigaction(SIGINT,&sa,NULL);
 bool error=false;
 while (!stop) {
  int rc=sample(false);
  if (rc && !error) fprintf(stderr,"q10-zero: persistent voltage log unavailable\n");
  error=rc!=0;
  if (!stop) sleep(5);
 }
 if (active) sample(true);
 return 0;
}
