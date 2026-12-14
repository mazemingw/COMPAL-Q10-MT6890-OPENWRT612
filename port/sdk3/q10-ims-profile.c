/* Repair the stock client's truncated PLMN and use the SDK IMS APN bitmask.
 * No SIM identity is read or printed. Run inside the vendor userspace root.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include "q10-musl-start.h"
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 int automatic=!strcmp(argv[1],"auto");
 int remove_test=!strcmp(argv[1],"--remove-test-profile");
 if(!automatic && !remove_test && ((strlen(argv[1])!=5 && strlen(argv[1])!=6) || strspn(argv[1],"0123456789")!=strlen(argv[1])))return 2;
 void *h=dlopen("/usr/lib/libmipc_msg.so",RTLD_NOW);if(!h)return 3;
 int (*init)(const char*)=dlsym(h,"mipc_init");
 void *(*create)(uint16_t,uint8_t)=dlsym(h,"mipc_msg_init");
 int (*add)(void*,uint16_t,uint16_t,const void*)=dlsym(h,"mipc_msg_add_tlv");
 void (*settimeout)(uint32_t)=dlsym(h,"mipc_msg_set_timeout_once");
 void *(*sync)(void*)=dlsym(h,"mipc_msg_sync_timeout");
 void *(*get)(void*,uint16_t,uint32_t*)=dlsym(h,"mipc_msg_get_val_ptr");
 void (*free_msg)(void*)=dlsym(h,"mipc_msg_deinit");
 void (*deinit)(void)=dlsym(h,"mipc_deinit");
 if(!init||!create||!add||!settimeout||!sync||!get||!free_msg||!deinit)return 4;
 int initialized=init("mipc_wan_cli");if(initialized){fprintf(stderr,"MIPC init: %d\n",initialized);return 5;}
 if(remove_test){
  void *r=create(0x109,0x10);uint32_t id=1;add(r,0x101,4,&id);settimeout(10000);void *c=sync(r);
  uint32_t *result=c?get(c,0,NULL):0;int code=(!result||*result)?7:0;
  printf("REMOVE_OWN_TEST_PROFILE_%s\n",code?"FAILED":"OK");if(c)free_msg(c);free_msg(r);deinit();return code;
 }
 char plmn[7]={0},apn[100]={0},empty[100]={0};
 if(automatic){
  void *sr=create(0x513,0x10);if(!sr){deinit();return 6;}
  settimeout(10000);void *sc=sync(sr);uint32_t ilen=0;
  char *imsi=sc?get(sc,0x8100,&ilen):0;uint8_t *mnc=sc?get(sc,0x101,NULL):0;
  if(!imsi||!mnc||(*mnc!=2&&*mnc!=3)||(ilen&0xffff)<(uint32_t)(3+*mnc)){
   if(sc)free_msg(sc);free_msg(sr);deinit();return 6;
  }
  memcpy(plmn,imsi,3+*mnc);free_msg(sc);free_msg(sr);
 }else memcpy(plmn,argv[1],strlen(argv[1]));
 memcpy(apn,"ims",3);
 void *req=create(0x105,0x10);if(!req){deinit();return 6;}
 uint32_t id=1,bearer=0xffffffff,type=2;uint8_t pdp=3,auth=0,compression=1;
 add(req,0x101,4,&id);add(req,0x102,sizeof(plmn),plmn);add(req,0x103,sizeof(apn),apn);
 add(req,0x104,4,&type);add(req,0x105,1,&pdp);add(req,0x106,1,&pdp);add(req,0x107,1,&auth);
 add(req,0x8108,sizeof(empty),empty);add(req,0x8109,sizeof(empty),empty);
 add(req,0x10a,4,&bearer);add(req,0x10b,1,&compression);
 settimeout(10000);void *cnf=sync(req);uint32_t len=0;uint32_t *result=cnf?get(cnf,0,&len):0;
 int rc=(!result||*result)?7:0;printf("IMS_PROFILE_%s PLMN=%s\n",rc?"FAILED":"OK",plmn);
 if(cnf)free_msg(cnf);free_msg(req);deinit();return rc;
}
