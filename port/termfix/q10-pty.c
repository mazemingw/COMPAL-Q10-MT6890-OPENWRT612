/* Local PTY adapter. Authenticated q10term RPC is the only UI entry point.
 * Do not grant execution rights to non-administrator roles. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pty.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/random.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DIR "/tmp/q10-pty"
#define HEX "0123456789abcdef"
struct request { int end, n; struct winsize size; unsigned char data[1024]; };
struct response { int end, n, accepted; unsigned char data[8192]; };
static struct sockaddr_un addr = {.sun_family=AF_UNIX};
static long now(void) {
 struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec;
}
static int bounded(const char *name,int max) {
 const char *v=getenv(name);
 if(!v || strlen(v)>4) return 0;
 int n=atoi(v); return n>0 && n<=max ? n : 0;
}
static int connect_local(void) {
 int s=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);
 if(s<0 || connect(s,(void*)&addr,sizeof addr)<0) { if(s>=0) close(s); return -1; }
 return s;
}
static int slot(void) {
 for(int i=0;i<2;++i) {
  char file[64]; snprintf(file,sizeof file,DIR "/lock%d",i);
  int fd=open(file,O_CLOEXEC|O_NOFOLLOW|O_CREAT|O_RDWR,0600);
  if(fd<0) return -1;
  if(flock(fd,LOCK_EX|LOCK_NB)==0) return fd;
  close(fd);
 }
 return -1;
}
static void serve(int listener, struct winsize size,int ready) {
 int m;
 pid_t child=forkpty(&m,NULL,NULL,&size);
 if(child<0) _exit(1);
 if(!child) {
  close(listener); close(ready);
  signal(SIGPIPE,SIG_DFL);
  clearenv();setenv("HOME","/root",1);setenv("USER","root",1);
  setenv("PATH","/usr/sbin:/usr/bin:/sbin:/bin",1);
  setenv("TERM","xterm-256color",1);
  if(chdir("/root")) _exit(1);
  execl("/bin/ash","-ash","-i",NULL);_exit(127);
 }
 if(fcntl(m,F_SETFL,O_NONBLOCK)<0 || write(ready,"1",1)!=1) _exit(1);
 close(ready);
 long start=now(),last=start;
 while(now()-start<900 && now()-last<45) {
  struct pollfd p={listener,POLLIN,0};
  if(poll(&p,1,1000)<=0) {
   if(waitpid(child,NULL,WNOHANG)==child) { child=-1;break; }
   continue;
  }
  int s=accept4(listener,NULL,NULL,SOCK_CLOEXEC);
  if(s<0) continue;
  struct ucred u; socklen_t ul=sizeof u;
  struct request q;struct response r={0};
  p=(struct pollfd){s,POLLIN,0};
  if(getsockopt(s,SOL_SOCKET,SO_PEERCRED,&u,&ul)||u.uid!=0||
     poll(&p,1,1000)<=0||recv(s,&q,sizeof q,0)!=sizeof q||q.n<0||q.n>1024) {
   close(s);continue;
  }
  last=now();
  if(q.end) r.end=1;
  else {
   if(memcmp(&q.size,&size,sizeof size)) {size=q.size;ioctl(m,TIOCSWINSZ,&size);}
   if(q.n) {
    int n=write(m,q.data,q.n);
    if(n>0) r.accepted=n;
    else if(n<0 && errno!=EINTR && errno!=EAGAIN) r.end=1;
   }
   p=(struct pollfd){m,POLLIN,0};
   if(poll(&p,1,q.n?15:0)>0) {
    int n=read(m,r.data,sizeof r.data);
    if(n>0) r.n=n;
    else if(!n || (errno!=EINTR && errno!=EAGAIN)) r.end=1;
   }
  }
  int rc=send(s,&r,sizeof r,MSG_NOSIGNAL);
  close(s);
  if(rc<0 || r.end) break;
 }
 unlink(addr.sun_path);
 if(child>0) { kill(child,SIGHUP);close(m); }
 _exit(0);
}
static void hex(char *out,const unsigned char *b,int n) {
 for(int i=0;i<n;i++){*out++=HEX[b[i]>>4];*out++=HEX[b[i]&15];}
 *out=0;
}
int main(int argc,char **argv) {
 if(argc!=2 || geteuid()!=0) return 1;
 umask(077);signal(SIGPIPE,SIG_IGN);
 if(mkdir(DIR,0700) && errno!=EEXIST) return 1;
 struct stat st;
 if(lstat(DIR,&st)||!S_ISDIR(st.st_mode)||st.st_uid||(st.st_mode&077)) return 1;
 struct request q={0};
 q.end=!strcmp(argv[1],"close");
 q.size.ws_row=bounded("QROWS",500);q.size.ws_col=bounded("QCOLS",1000);
 if(!q.end && (!q.size.ws_row||!q.size.ws_col)) return 2;
 if(!strcmp(argv[1],"open")) {
  unsigned char b[16]; char id[33];
  if(getrandom(b,sizeof b,0)!=sizeof b) return 1;
  hex(id,b,16);
  snprintf(addr.sun_path,sizeof addr.sun_path,DIR "/%s",id);
  if(slot()<0) return 3;
  int l=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0),f[2];
  if(l<0||bind(l,(void*)&addr,sizeof addr)||listen(l,2)||pipe2(f,O_CLOEXEC)) return 1;
  pid_t pid=fork();
  if(pid<0) {unlink(addr.sun_path);return 1;}
  if(!pid) {
   close(f[0]); if(setsid()<0) _exit(1);
   int null=open("/dev/null",O_RDWR);
   if(null<0) _exit(1);
   for(int i=0;i<3;i++) if(dup2(null,i)<0) _exit(1);
   close(null); serve(l,q.size,f[1]);
  }
  close(l); close(f[1]);
  char ok;
  if(read(f[0],&ok,1)!=1) {unlink(addr.sun_path);return 4;}
  printf("{\"id\":\"%s\"}\n",id);return 0;
 }
 if(!q.end && strcmp(argv[1],"io"))return 1;
 const char *id=getenv("QHANDLE"),*in=getenv("QINPUT");
 if(!id||strlen(id)!=32||strspn(id,HEX)!=32)return 2;
 if(in&&*in) {
  size_t n=strlen(in);
  if(n>2048 || n%2 || strspn(in,HEX)!=n)return 2;
  const char *digits=HEX;
  for(size_t i=0;i<n;i+=2) q.data[q.n++]=16*(strchr(digits,in[i])-digits)+(strchr(digits,in[i+1])-digits);
 }
 snprintf(addr.sun_path,sizeof addr.sun_path,DIR "/%s",id);
 int s=connect_local();
 struct response r;
 if(s<0) {puts("{\"end\":1}");return 0;}
 struct pollfd p={s,POLLIN,0};
 if(send(s,&q,sizeof q,MSG_NOSIGNAL)!=sizeof q||poll(&p,1,2000)<=0||
    recv(s,&r,sizeof r,0)!=sizeof r||r.n<0||r.n>8192) return 1;
 char out[16385];hex(out,r.data,r.n);
 printf("{\"end\":%d,\"accepted\":%d,\"out\":\"%s\"}\n",r.end,r.accepted,out);
 return 0;
}
