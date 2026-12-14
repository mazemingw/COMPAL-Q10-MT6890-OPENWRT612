/* SDK MIPC default-Internet activation, independent of the older stock CLI.
 * Diagnostic utility: no profile/NVRAM updates and no shell commands.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <arpa/inet.h>
#include "q10-musl-start.h"
static void *(*get)(void*,uint16_t,uint32_t*);
static unsigned value(void *m,unsigned tag,unsigned def){uint32_t len=0;unsigned char *p=get(m,tag,&len);if(!p)return def;len&=65535;unsigned v=0;for(unsigned i=0;i<len&&i<4;i++)v|=(unsigned)p[i]<<(i*8);return v;}
static void address(void *m,unsigned tag,int family,const char *name){uint32_t len=0;void *p=get(m,tag,&len);char ip[INET6_ADDRSTRLEN];if(p&&(len&65535)>=(family==AF_INET?4:16)&&inet_ntop(family,p,ip,sizeof(ip)))printf(",\"%s\":\"%s\"",name,ip);}
int main(int argc,char **argv){
 int prefer=argc==3&&!strcmp(argv[1],"--prefer");
 int fresh=argc==3&&!strcmp(argv[1],"--fresh");
 const char *apn_arg=argc>1?argv[(prefer||fresh)?2:1]:"";
 int config=argc==2&&!strcmp(argv[1],"--config");
 int filters=argc==2&&!strcmp(argv[1],"--filters");
 int domestic=argc==2&&!strcmp(argv[1],"--domestic");
 int restore=argc==2&&!strcmp(argv[1],"--restore-domestic");
 if((argc!=2&&!prefer&&!fresh)||!apn_arg[0]||strlen(apn_arg)>=100||strspn(apn_arg,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")!=strlen(apn_arg))return 2;
 void *h=dlopen("/usr/lib/libmipc_msg.so",RTLD_NOW);if(!h)return 3;
 int (*init)(const char*)=dlsym(h,"mipc_init");void *(*create)(uint16_t,uint8_t)=dlsym(h,"mipc_msg_init");
 int (*add)(void*,uint16_t,uint16_t,const void*)=dlsym(h,"mipc_msg_add_tlv");void (*timeout)(uint32_t)=dlsym(h,"mipc_msg_set_timeout_once");
 void *(*sync)(void*)=dlsym(h,"mipc_msg_sync_timeout");get=dlsym(h,"mipc_msg_get_val_ptr");
 void (*release)(void*)=dlsym(h,"mipc_msg_deinit");void (*deinit)(void)=dlsym(h,"mipc_deinit");
 if(!init||!create||!add||!timeout||!sync||!get||!release||!deinit)return 3;
 int r=init("mipc_wan_cli");if(r){fprintf(stderr,"MIPC_INIT_FAILED %d\n",r);return 4;}
 if(domestic||restore){
  void *rq=create(0x211,0x10);uint8_t values[]={1,domestic?1:0,2,2,domestic?1:0,0};
  for(unsigned i=0;i<6;i++)add(rq,0x100+i,1,&values[i]);
  timeout(10000);void *cf=sync(rq);unsigned result=cf?value(cf,0,0xffffffff):0xffffffff;
  printf("{\"result\":%u,\"domestic\":%d}\n",result,domestic);
  if(cf)release(cf);release(rq);deinit();return result?5:0;
 }
 if(filters){
  for(uint8_t cid=0;cid<3;cid++){
   void *rq=create(0x209,0x10);add(rq,0x101,1,&cid);timeout(5000);void *cf=sync(rq);
   unsigned result=cf?value(cf,0,0xffffffff):0xffffffff;
   printf("{\"cid\":%u,\"result\":%u,\"count\":%u}\n",cid,result,cf?value(cf,0x101,255):255);
   if(cf)release(cf);release(rq);
  }
  deinit();return 0;
 }
 if(config){
  void *rq=create(0x213,0x10);timeout(10000);void *cf=sync(rq);
  unsigned result=cf?value(cf,0,0xffffffff):0xffffffff;
  printf("{\"result\":%u",result);
  if(!result){static const char *names[]={"mobile_data","data_roaming","volte","ims_test_mode","domestic_roaming","international_roaming"};
   for(unsigned i=0;i<6;i++)printf(",\"%s\":%u",names[i],value(cf,0x100+i,255));}
  puts("}");if(cf)release(cf);release(rq);deinit();return result?5:0;
 }
 void *req=create(0x201,0x10);if(!req){deinit();return 4;}
 char apn[100]={0},empty[128]={0};memcpy(apn,apn_arg,strlen(apn_arg));
 uint32_t type=1,bearer=0xffffffff;uint8_t pdp=3,auth=0,fallback=1;
 add(req,0x101,sizeof(apn),apn);add(req,0x102,4,&type);add(req,0x103,1,&pdp);add(req,0x104,1,&pdp);add(req,0x105,1,&auth);
 add(req,0x8106,65,empty);add(req,0x8107,65,empty);add(req,0x108,1,&fallback);add(req,0x109,4,&bearer);
 if(prefer||fresh){uint8_t reuse=fresh?2:1,iftype=0;add(req,0x10a,1,&reuse);add(req,0x10b,1,&iftype);}
 timeout(30000);void *cnf=sync(req);unsigned result=cnf?value(cnf,0,0xffffffff):0xffffffff;
 printf("{\"result\":%u",result);
 if(result==0){unsigned cid=value(cnf,0x100,255),ifid=value(cnf,0x125,255);printf(",\"cid\":%u,\"ifname\":\"ccmni%u\",\"pdp_type\":%u,\"v4_mask\":32,\"v4_mtu\":1500",cid,ifid,value(cnf,0x102,0));
  uint32_t alen=0;char *actual=get(cnf,0x101,&alen);if(actual&&(alen&65535)<101)printf(",\"apn\":\"%.*s\"",(int)(alen&65535),actual);
  address(cnf,0x8104,AF_INET,"v4_addr");address(cnf,0x810e,AF_INET,"v4_dns1");address(cnf,0x810f,AF_INET,"v4_dns2");
  address(cnf,0x8109,AF_INET6,"v6_addr");address(cnf,0x8113,AF_INET6,"v6_dns1");address(cnf,0x8114,AF_INET6,"v6_dns2");
 }
 puts("}");if(cnf)release(cnf);release(req);deinit();return result?5:0;
}
