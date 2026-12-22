// Q10 authenticated LuCI media worker. No network listener, raw audio files or AT input.
// MT6890 SDK SpeechMessengerNormal / SpeechDriverNormal, payload transport.
#define _GNU_SOURCE
#include <stdint.h>
#include <unistd.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <string.h>
#include <time.h>
#include <errno.h>
#include <poll.h>
#include <sys/un.h>
#include <sys/socket.h>
#include <sys/file.h>
#include <sys/stat.h>
#define PATH "/tmp/q10/voice.sock"
static volatile sig_atomic_t done;
static int md=-1,stage,ul,dl,reason;
static long ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000+t.tv_nsec/1000000;}
static void stop(int x){(void)x;done=1;}
typedef struct {int16_t data[5760];unsigned n;} queue;
static queue up,down;
static void take(queue*,int16_t*,unsigned);
/* 16 kHz mono uplink. One 20 ms source frame spans 1280 bytes at 32 kHz.
 * Modem capacity is a ceiling, not necessarily a consumption rate. */
enum { FRAME=320, WARM=4*FRAME, MAX_WARM=7*FRAME };
static int primed,prior,muted,started,ramp;
static unsigned warm=WARM,starves,missing,trimmed,large,slow,maxgap;
static long last_req=-1,credit,stable;
static unsigned quota(unsigned bytes,long now){
 unsigned limit=bytes/4;
 long delta=last_req<0?20:now-last_req;
 last_req=now;
 if(delta>0 && (unsigned long)delta>maxgap)maxgap=delta;
 if(delta>=35)slow++;
 if(limit>FRAME)large++;
 /* Permit catch-up when the modem actually runs on a 40 ms cadence.
  * Never drain the queue just because two slots are available. */
 credit+=delta>0?delta:0;
 if(credit>40)credit=40;
 unsigned count=limit<FRAME?limit:(limit>=2*FRAME && credit>=37?2*FRAME:FRAME);
 credit-=(count+15)/16;
 if(credit<0)credit=0;
 return count;
}
static void silence_up(void){
 up.n=0;primed=prior=started=ramp=0;warm=WARM;muted=1;
}
static void render_ul(int16_t *dst,unsigned frames){
 if(!primed && up.n>=warm){
  primed=started=1;ramp=32;stable=last_req;
 }
 unsigned real=primed?(frames<up.n?frames:up.n):0;
 int16_t in[860];
 take(&up,in,real);
 int tail=real?in[real-1]:prior;
 for(unsigned i=0;i<frames;i++){
  int b=0;
  if(i<real){
   b=in[i];
   if(ramp){b=b*(33-ramp)/32;ramp--;}
  }else if(i-real<32)b=tail*(31-(int)(i-real))/32;
  dst[2*i]=(prior+b)/2;dst[2*i+1]=b;prior=b;
 }
 if(real<frames && started && !muted){
  missing+=frames-real;
  if(primed){
   starves++;
   if(warm<MAX_WARM)warm+=FRAME;
   primed=0;
  }
 }else if(primed && warm>WARM && last_req-stable>=10000){
  warm-=FRAME;stable=last_req;
 }
}
static void take(queue*q,int16_t*dst,unsigned n){
 unsigned k=n<q->n?n:q->n;
 if(dst){memcpy(dst,q->data,k*2);memset(dst+k,0,(n-k)*2);}
 q->n-=k;memmove(q->data,q->data+k,q->n*2);
}
static void push(queue*q,int16_t v){if(q->n==(q==&up?5760u:4096u))take(q,NULL,320);q->data[q->n++]=v;}
static int sendmd(void*p,size_t n){
 ssize_t z=write(md,p,n);
 if(z!=(ssize_t)n){reason=1;return -1;}return 0;
}
static int mail(uint16_t id,uint16_t p){
 uint32_t msg[]={0xffffffffu,((uint32_t)id<<16)|p,5,0};
 return sendmd(msg,sizeof(msg));
}
static int payload(uint16_t id,uint16_t type,const void*data,unsigned n){
 if(n>3434)return -1;
 uint16_t buf[1728]={0,0,n+6,0,5,0,n+6,id,0xa2a2,type,n};
 memcpy(buf+11,data,n);return sendmd(buf,n+22);
}
static void receive_md(const uint16_t*b,int n){
 if(n<16)return;
 int mb=b[0]==65535 && b[1]==65535;
 unsigned id=mb?b[3]:b[7];
 if(id==0xaf20 && stage==0){
  stage=1;mail(0x2f3c,0);
 }else if(id==0xaf3c && stage==1){
  stage=2;mail(0x2f43,1);
 }else if(id==0xaf43 && stage==2){
  // SpeechDriverNormal::BGSoundConfig = (ul_gain << 8) | dl_gain.
  // Inject browser audio only toward the remote party. No local BGS mix.
  stage=3;mail(0x2f45,0xff00);
 }else if(id==0xaf51 && mb && stage==3){
  // BGS target is 32 kHz with MTK_COMBO_MODEM_SUPPORT.
  unsigned bytes=b[2];if(!bytes || bytes>3434 || bytes%4){reason=2;return;}
  bytes=quota(bytes,ms())*4;
  int16_t tmp[1720];render_ul(tmp,bytes/4);
  if(!payload(0x2f51,6,tmp,bytes))ul++;
 }else if(id==0xaf66 && stage>=1){
  if(mb){reason=3;return;} // no guessing shared-memory offsets
  if(n<34 || b[8]!=0x1234 || b[10]+26!=n || b[11]!=b[12]){reason=4;return;}
  unsigned len=b[10],u=b[14],f=b[15],d=b[16];
  if(u+d+8>len || (u|d)&1 || f>3){reason=4;return;}
  const int16_t*p=(const int16_t*)(b+17+u/2);
  const unsigned rate[]={8000,16000,32000,48000};
  unsigned step=rate[f]/16000;
  if(step){
   for(unsigned i=0;i+step<=d/2;i+=step){
    int sum=0;for(unsigned j=0;j<step;j++)sum+=p[i+j];
    push(&down,sum/(int)step);
   }
  }else for(unsigned i=0;i<d/2;i++){
   push(&down,p[i]);push(&down,i+1<d/2?(p[i]+p[i+1])/2:p[i]);
  }
  if(d)dl++;
  mail(0x2f66,0);
 }
}
/* Read the local request incrementally. A partial Lua write must not
 * block the modem poll loop. Keep the session key and audio in RAM only. */
struct request {
 int fd;
 long until;
 unsigned used;
 unsigned char buf[35+6400];
};
static int client(struct request *c,const char*key){
 unsigned char *h=c->buf;
 ssize_t z=recv(c->fd,h+c->used,sizeof(c->buf)-c->used,MSG_DONTWAIT);
 if(z<0 && (errno==EAGAIN || errno==EINTR))return 0;
 if(z<=0)return -1;
 c->used+=z;
 if(c->used<35)return 0;
 if(memcmp(h,key,32) || (h[32]!='F' && h[32]!='M' && h[32]!='X'))return -1;
 unsigned n=h[33]+256*h[34];
 if(n>6400 || n%2 || c->used>35+n || (h[32]!='F' && n))return -1;
 if(c->used<35+n)return 0;
 if(h[32]=='X'){silence_up();done=1;}
 if(h[32]=='M')silence_up();
 if(n){
  muted=0;
  for(unsigned i=0;i<n;i+=2){
   if(up.n==5760)trimmed+=FRAME;
   push(&up,(int16_t)(h[35+i]|(h[36+i]<<8)));
  }
 }
 unsigned k=down.n>3200?3200:down.n;
 uint32_t response[13+1600]={stage,ul,dl,reason,k*2,up.n/16,warm/16,starves,
                            missing/16,trimmed/16,large,slow,maxgap};
 take(&down,(int16_t*)(response+13),k);
 size_t len=52+k*2;
 return send(c->fd,response,len,MSG_DONTWAIT|MSG_NOSIGNAL)==(ssize_t)len?1:-1;
}
static int selftest(void){
 int f[2];if(socketpair(AF_UNIX,SOCK_DGRAM,0,f))return 1;
 md=f[0];uint16_t m[32]={65535,65535,0,0xaf20};
 receive_md(m,16);m[3]=0xaf3c;receive_md(m,16);m[3]=0xaf43;receive_md(m,16);
 for(int i=0;i<WARM;i++){push(&up,320);}m[3]=0xaf51;m[2]=4;receive_md(m,16);
 uint16_t b[32];for(int i=0;i<4;i++){if(read(f[1],b,sizeof b)<16)return 2;if(i==2&&(b[3]!=0x2f45||b[2]!=0xff00))return 7;}
 if(b[7]!=0x2f51||b[11]!=5||b[12]!=10)return 3;
 uint16_t d[21]={[7]=0xaf66,[8]=0x1234,[10]=16,[14]=4,[15]=1,[16]=4,[17]=17,[18]=19,[19]=481,[20]=513};
 receive_md(d,sizeof d);
 if(ul!=1||dl!=1||down.n!=2||down.data[0]!=481||down.data[1]!=513)return 4;
 puts("Q10_VOICE_PAYLOAD_SELFTEST_PASS");return 0;
}
int main(int argc,char**argv){
 if(argc==2&&!strcmp(argv[1],"--selftest"))return selftest();
 if(argc!=1)return 1;
 char key[32];if(fread(key,1,sizeof key,stdin)!=32)return 1;
 umask(077);signal(SIGPIPE,SIG_IGN);signal(SIGTERM,stop);signal(SIGINT,stop);
 int lock=open("/tmp/q10/voice.lock",O_CREAT|O_RDWR,0600);
 if(lock<0||flock(lock,LOCK_EX|LOCK_NB))return 2;
 int s=socket(AF_UNIX,SOCK_STREAM,0);
 struct sockaddr_un addr={.sun_family=AF_UNIX,.sun_path=PATH};
 unlink(PATH);
 if(bind(s,(void*)&addr,sizeof addr)||listen(s,2))return 3;
 md=open("/dev/ccci_aud",O_RDWR|O_NONBLOCK|O_CLOEXEC);
 if(md<0){perror("ccci_aud");unlink(PATH);return 4;}
 // 128-byte sph_info_t, normal voice, BT off, 32k, modem default parameters.
 uint8_t info[128]={[2]=2};
 if(payload(0x2f20,25,info,sizeof info)){unlink(PATH);return 5;}
 long start=ms(),last=start;
 struct request rx={.fd=-1};
 while(!done&&ms()-last<2400){
  struct pollfd f[]={{rx.fd<0?s:-1,POLLIN,0},{md,POLLIN,0},{rx.fd,POLLIN,0}};
  if(poll(f,3,rx.fd<0?100:20)<0){if(errno==EINTR)continue;break;}
  if(f[1].revents&(POLLERR|POLLHUP|POLLNVAL))break;
  if(f[1].revents&POLLIN){
   uint16_t b[1728];int n=read(md,b,sizeof b);
   if(n>0)receive_md(b,n);else if(!n||errno!=EAGAIN)break;
  }
  if(ms()-start>5000&&(!ul||!dl)&&!reason)reason=5;
  if(f[0].revents&POLLIN){
   rx.fd=accept4(s,NULL,NULL,SOCK_CLOEXEC|SOCK_NONBLOCK);
   rx.used=0;rx.until=ms()+120;
  }
  if(rx.fd>=0){
   int rc=f[2].revents?client(&rx,key):0;
   if(rc>0){last=ms();if(reason)done=1;}
   if(rc || ms()>=rx.until){close(rx.fd);rx.fd=-1;}
  }
 }
 if(rx.fd>=0)close(rx.fd);
 if(stage>=2)mail(0x2f44,0);
 if(stage>=1)mail(0x2f3d,0);
 mail(0x2f21,0);
 fprintf(stderr,"stage=%d ul=%d dl=%d reason=%d\n",stage,ul,dl,reason);
 close(md);unlink(PATH);return 0;
}
