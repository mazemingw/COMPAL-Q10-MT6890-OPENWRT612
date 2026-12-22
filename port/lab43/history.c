/* Q10 private local history. No arbitrary SQL interface or network listener.
 * Input: JSON via stdin. Output: one JSON object. */
#include <sqlite3.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#ifndef DB_PATH
#define DB_PATH "/etc/q10/history.sqlite3"
#endif
static sqlite3 *db;
static void die(void){ if(db) sqlite3_close_v2(db); puts("{\"error\":\"SQLite history unavailable\"}");exit(1); }
static void run(const char *sql) {if(sqlite3_exec(db,sql,NULL,NULL,NULL)!=SQLITE_OK)die();}
static void query(const char *sql,const char *data,int print){
 sqlite3_stmt *st=NULL;
 if(sqlite3_prepare_v2(db,sql,-1,&st,NULL)!=SQLITE_OK)die();
 if(sqlite3_bind_text(st,1,data,-1,SQLITE_STATIC)!=SQLITE_OK)die();
 int rc=sqlite3_step(st);
 if(print){
  if(rc!=SQLITE_ROW||!sqlite3_column_text(st,0))die();
  puts((const char*)sqlite3_column_text(st,0));rc=sqlite3_step(st);
 }
 if(rc!=SQLITE_DONE||sqlite3_finalize(st)!=SQLITE_OK)die();
}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 umask(077);
 char *buf=calloc(1,524289);
 if(!buf || fread(buf,1,524288,stdin)>=524288 || ferror(stdin))die();
 if(sqlite3_open_v2(DB_PATH,&db,SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE|SQLITE_OPEN_NOFOLLOW,NULL)!=SQLITE_OK)die();
 sqlite3_busy_timeout(db,2500);
 run("PRAGMA trusted_schema=OFF;PRAGMA synchronous=FULL;CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY,kind TEXT NOT NULL CHECK(kind IN ('received','sent','call')),number TEXT,stamp TEXT,body TEXT,ref TEXT UNIQUE,removed INTEGER NOT NULL DEFAULT 0);");
 const char *op=argv[1];
 if(!strcmp(op,"save")){
  run("BEGIN IMMEDIATE");
  query("INSERT INTO history(kind,number,stamp,body,ref) SELECT value->>'$.kind',value->>'$.number',value->>'$.time',value->>'$.text',value->>'$.ref' FROM json_each(?1) WHERE true ON CONFLICT(ref) DO NOTHING",buf,0);
  if(sqlite3_changes(db))run("DELETE FROM history WHERE kind='call' AND id <= (SELECT id FROM history WHERE kind='call' ORDER BY id DESC LIMIT 1 OFFSET 2000)");
  run("COMMIT"); puts("{\"ok\":true}");
 }else if(!strcmp(op,"verify")){
#ifndef Q10_TEST_DB
  struct statfs st;
  if(statfs(DB_PATH,&st)!=0 || (unsigned long)st.f_type!=0x24051905UL)die(); /* UBIFS */
#endif
  /* Verify after COMMIT on a newly opened handle, including the actual body. */
  query("SELECT json_object('ok',1) FROM history WHERE kind='received' AND removed=0 AND ref=json_extract(?1,'$.ref') AND typeof(ref)='text' AND length(ref)=64 AND number=json_extract(?1,'$.number') AND stamp=json_extract(?1,'$.time') AND body=json_extract(?1,'$.text') AND length(body)>0",buf,1);
 }else if(!strcmp(op,"page")){
  query("SELECT json_object('items',json_group_array(json_object('id',id,'kind',kind,'time',stamp,'number',number,'text',body,'removed',removed))) FROM (SELECT * FROM history WHERE kind IN ('received','sent') AND body IS NOT NULL AND removed IN (0,1) AND (json_extract(?1,'$.before')=0 OR id<json_extract(?1,'$.before')) ORDER BY id DESC LIMIT 32)",buf,1);
 }else if(!strcmp(op,"restore")){
  query("UPDATE history SET removed=0 WHERE id=json_extract(?1,'$.id') AND kind=json_extract(?1,'$.kind') AND kind IN ('received','sent') AND removed=1 AND body IS NOT NULL",buf,0);
  puts(sqlite3_changes(db)?"{\"ok\":true}":"{\"error\":\"短信不可恢复\"}");
 }else if(!strcmp(op,"purge")){
  query("UPDATE history SET number=NULL,body=NULL,stamp=NULL,removed=2 WHERE id=json_extract(?1,'$.id') AND kind=json_extract(?1,'$.kind') AND kind IN ('received','sent') AND removed=1 AND body IS NOT NULL",buf,0);
  puts(sqlite3_changes(db)?"{\"ok\":true}":"{\"error\":\"短信已发生变化\"}");
 }else if(!strcmp(op,"list")){
  query("SELECT json_object('items',json_group_array(json_object('id',id,'kind',kind,'time',stamp,'number',number,'text',body))) FROM (SELECT * FROM history WHERE kind=?1 AND removed=0 ORDER BY id DESC LIMIT 100)",buf,1);
 }else if(!strcmp(op,"delete")){
  query("UPDATE history SET removed=1,number=CASE WHEN kind='call' THEN NULL ELSE number END,stamp=CASE WHEN kind='call' THEN NULL ELSE stamp END,body=CASE WHEN kind='call' THEN NULL ELSE body END WHERE id=json_extract(?1,'$.id') AND kind=json_extract(?1,'$.kind') AND removed=0",buf,0);
  puts(sqlite3_changes(db)?"{\"ok\":true}":"{\"error\":\"记录不存在\"}");
 }else die();
 free(buf);sqlite3_close(db);return 0;
}
