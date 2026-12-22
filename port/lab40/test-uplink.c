// Use the real worker with local socket pairs in place of the modem and Lua.
#define _GNU_SOURCE
#include <time.h>
static long sim_ms;
static int sim_clock(clockid_t id,struct timespec *t){
 (void)id;t->tv_sec=sim_ms/1000;t->tv_nsec=(sim_ms%1000)*1000000;return 0;
}
#define clock_gettime sim_clock
#define main q10_worker_main
#include "voice.c"
#undef main
#include <assert.h>
static uint32_t word(void){uint32_t v=0;assert(fread(&v,4,1,stdin)==1);return v;}
int main(void){
 int f[2],l[2];assert(!socketpair(AF_UNIX,SOCK_DGRAM,0,f));md=f[0];
 assert(!socketpair(AF_UNIX,SOCK_STREAM,0,l));
 puts("rate stall phase block start_ms holes missing_ms maxgap_ms queuedrops_ms extra");
 char key[32]={0};char data[6500]={0};uint16_t packet[1728];
 while(1){
  int c=getchar();if(c==EOF)break;ungetc(c,stdin);
  int rate=word(),stall=word(),phase=word(),block=word(),extra=word(),seq=0;
  last_req=-1;warm=WARM;credit=missing=starves=muted=started=ramp=0;
  up.n=down.n=ul=dl=primed=prior=reason=0;stage=3;
  int start=-1,holes=0,missing=0,gap=0,longest=0,discard=0;
  uint32_t arrival=word();
  for(int t=phase;t<30000;t+=block){
   while(arrival<=t*1000u){
    unsigned bytes=word();assert(bytes<=6400);
    assert(fread(data+35,1,bytes,stdin)==bytes);
    data[32]='F'; data[33]=bytes;data[34]=bytes>>8;
    unsigned expected=up.n+bytes/2;
    assert(write(l[0],data,35+bytes)==35+bytes);
    struct request rx={.fd=l[1]};assert(client(&rx,key)==1);
    char resp[52];assert(recv(l[0],resp,52,MSG_WAITALL)==52);
    discard+=expected-up.n;arrival=word();
   }
   sim_ms=t;int count=block*16;
   int cap=extra && ++seq%extra==0?2*count:count;
   uint16_t m[8]={65535,65535,cap*4,0xaf51};
   receive_md(m,16);assert(!reason);
   int received=read(f[1],packet,sizeof packet);
   if(block==40 && t==phase)assert(received==22+320*4);
   else assert(received==22+count*4);
   assert(packet[7]==0x2f51);count=(received-22)/4;
   // Odd samples contain the exact original input after 2x interpolation.
   for(int i=0;i<count;i++){
    if(packet[12+2*i]){
     if(start<0)start=t;
     if(gap>=16){holes++;missing+=gap;if(gap>longest)longest=gap;}
     gap=0;
    }else if(start>=0)gap++;
   }
  }
  while(arrival!=0xffffffffu){unsigned n=word();assert(n<=6400&&fread(data+35,1,n,stdin)==n);arrival=word();}
  discard+=word();assert(start>=0);
  printf("%d %d %d %d %d %d %.2f %.2f %.2f %d\n",rate,stall,phase,block,start,holes,missing/16.,longest/16.,discard/16.,extra);
  if(!stall)assert(!holes && !discard);
 }
 struct request rx={.fd=l[1]};memset(data,0,35);data[32]='M';
 assert(write(l[0],data,12)==12);assert(!client(&rx,key));
 assert(write(l[0],data+12,23)==23);assert(client(&rx,key)==1);
 assert(!up.n && !prior && !primed && muted);
 int16_t silence[640];render_ul(silence,320);
 for(int i=0;i<640;i++)assert(!silence[i]);
 data[0]='!';rx.used=0;assert(write(l[0],data,35)==35);assert(client(&rx,key)==-1);
 puts("PASS partial RPC, mute flush, bad session, continuous tone, 10/20/40ms cadence and variable capacity");
 return 0;
}
