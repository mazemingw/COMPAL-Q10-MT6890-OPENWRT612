/* Read-only modem interface. A baseline can be recorded once, from two
 * fresh matching CGSN reads and an explicitly confirmed preview. */
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>
#include <time.h>
#define DB "/etc/q10/identity.sqlite3"
static int valid(const char *p){
 return strlen(p)==15 && strspn(p,"0123456789")==15 && strcmp(p,"000000000000000");
}
static char *trim(char *s){
 while(isspace((unsigned char)*s))s++;
 size_t n=strlen(s);
 while(n && isspace((unsigned char)s[n-1]))s[--n]=0;
 return s;
}
static int query(char dst[16]){
 FILE *f=popen("Q10_MIPC_TIMEOUT=5 /usr/sbin/q10-cell-cli --at_cmd 'AT+CGSN' 2>/dev/null","r");
 if(!f)return 0;
 char buf[512];int found=0,bad=0,ok=0;
 while(fgets(buf,sizeof buf,f)){
  if(!strchr(buf,'\n')&&!feof(f)){bad=1;continue;}
  char *p=trim(buf);
  if(!strncmp(p,"AT response:",12))p=trim(p+12);
  if(!strncmp(p,"+CGSN:",6))p=trim(p+6);
  if(!*p||!strcmp(p,"AT+CGSN"))continue;
  if(!strcmp(p,"OK")){ok=1;continue;}
  if(strstr(p,"ERROR")){bad=1;continue;}
  size_t n=strlen(p);
  if(n==17 && p[0]=='"'&&p[16]=='"'){p[16]=0;p++;}
  if(!valid(p)){bad=1;continue;}
  if(found && strcmp(p,dst))bad=1;
  memcpy(dst,p,16);found=1;
 }
 if(ferror(f))bad=1;
 return pclose(f)==0 && found && !bad && ok;
}
static int dbrow(int save,const char *now,char base[16],sqlite3_int64 *ts){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;struct stat st;
 int ret=-1;
 if(lstat(DB,&st)<0){
  if(errno!=ENOENT)return -1;
  if(!save)return 0;
 }else if(!S_ISREG(st.st_mode)||st.st_uid!=geteuid()||(st.st_mode&077))return -1;
 int flags=save?(SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE):SQLITE_OPEN_READONLY;
 if(sqlite3_open_v2(DB,&db,flags|SQLITE_OPEN_NOFOLLOW,NULL)!=SQLITE_OK)goto done;
 sqlite3_busy_timeout(db,2000);
 if(save){
  if(sqlite3_exec(db,"BEGIN IMMEDIATE; CREATE TABLE IF NOT EXISTS baseline(id INTEGER PRIMARY KEY CHECK(id=1),imei TEXT NOT NULL CHECK(length(imei)=15),saved INTEGER NOT NULL)",NULL,NULL,NULL))goto done;
  if(sqlite3_prepare_v2(db,"INSERT OR IGNORE INTO baseline VALUES(1,?,?)",-1,&q,NULL))goto done;
  sqlite3_bind_text(q,1,now,15,SQLITE_TRANSIENT);
  sqlite3_bind_int64(q,2,time(NULL));
  if(sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_exec(db,"COMMIT",NULL,NULL,NULL))goto done;
 }
 if(sqlite3_prepare_v2(db,"SELECT imei,saved FROM baseline WHERE id=1",-1,&q,NULL))goto done;
 int rc=sqlite3_step(q);
 if(rc==SQLITE_DONE)ret=0;
 if(rc==SQLITE_ROW){
  const unsigned char *value=sqlite3_column_text(q,0);
  if(!value||sqlite3_column_bytes(q,0)!=15||!valid((const char*)value))goto done;
  memcpy(base,value,16);*ts=sqlite3_column_int64(q,1);ret=1;
 }
done:
 sqlite3_finalize(q);
 if(db)sqlite3_close(db);
 return ret;
}
int main(int argc,char **argv){
 umask(077);
 if(argc!=2)return 1;
 int save=!strcmp(argv[1],"capture"),verify=!strcmp(argv[1],"verify");
 if(!save&&!verify&&strcmp(argv[1],"status"))return 1;
 char cur[16]={0},second[16]={0},expected[64]={0},base[16]={0};
 sqlite3_int64 ts=0;
 if(save&&(!fgets(expected,sizeof expected,stdin)||!valid(trim(expected)))){puts("{\"error\":\"confirm\"}");return 0;}
 int good=query(cur);
 if(good&&(save||verify))good=query(second)&&!strcmp(cur,second);
 if(save&&good&&strcmp(cur,trim(expected))){puts("{\"error\":\"changed\"}");return 0;}
 int have=dbrow(save&&good,cur,base,&ts);
 const char *result=have<0?"db_error":!good?"unavailable":!have?"empty":strcmp(cur,base)?"different":"match";
 printf("{\"current\":\"%s\",\"original\":\"%s\",\"saved\":%lld,\"result\":\"%s\"}\n",good?cur:"",base,(long long)ts,result);
 return 0;
}
