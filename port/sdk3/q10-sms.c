/* One explicitly requested SMS per invocation; SDK MIPC SMS_SEND_REQ (0x605).
 * PDU is binary, including SMSC; TPDU length excludes the SMSC header.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include "q10-musl-start.h"
static int nibble(char c){if(c>='0'&&c<='9')return c-'0';if(c>='A'&&c<='F')return c-'A'+10;if(c>='a'&&c<='f')return c-'a'+10;return -1;}
int main(int argc,char **argv){
 if(argc!=3||strcmp(argv[1],"--send-pdu")){fprintf(stderr,"usage: q10-sms --send-pdu HEX\n");return 2;}
 size_t n=strlen(argv[2]);if(n<6||n>512||(n&1))return 2;
 unsigned char pdu[256];for(size_t i=0;i<n/2;i++){int a=nibble(argv[2][2*i]),b=nibble(argv[2][2*i+1]);if(a<0||b<0)return 2;pdu[i]=(a<<4)|b;}
 size_t bytes=n/2,sca=1+pdu[0];if(sca>=bytes||bytes-sca>255)return 2;
 void *h=dlopen("/usr/lib/libmipc_msg.so",RTLD_NOW);if(!h){fprintf(stderr,"%s\n",dlerror());return 3;}
 int (*init)(const char*)=dlsym(h,"mipc_init");void *(*create)(uint16_t,uint8_t)=dlsym(h,"mipc_msg_init");
 int (*add)(void*,uint16_t,uint16_t,const void*)=dlsym(h,"mipc_msg_add_tlv");void (*timeout)(uint32_t)=dlsym(h,"mipc_msg_set_timeout_once");
 void *(*sync)(void*)=dlsym(h,"mipc_msg_sync_timeout");void *(*get)(void*,uint16_t,uint32_t*)=dlsym(h,"mipc_msg_get_val_ptr");
 void (*release)(void*)=dlsym(h,"mipc_msg_deinit");void (*deinit)(void)=dlsym(h,"mipc_deinit");
 if(!init||!create||!add||!timeout||!sync||!get||!release||!deinit)return 3;
 int r=init("mipc_wan_cli");if(r){fprintf(stderr,"MIPC_INIT_FAILED %d\n",r);return 4;}
 void *req=create(0x605,0x10);if(!req){deinit();return 4;}
 uint8_t format=0,tpdu=bytes-sca;add(req,0x100,1,&format);add(req,0x8101,bytes,pdu);add(req,0x102,1,&tpdu);
 timeout(30000);void *cnf=sync(req);uint32_t len=0,*result=cnf?get(cnf,0,&len):NULL;
 int rc=5;if(result){uint8_t *mr=get(cnf,0x103,NULL);printf("SMS_RESULT=%u",*result);if(mr)printf(" MR=%u",*mr);puts("");rc=*result?6:0;}else puts("SMS_RESULT_UNKNOWN_NO_RETRY");
 if(cnf)release(cnf);release(req);deinit();return rc;
}
