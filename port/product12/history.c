/* Q10 private local history. No arbitrary SQL interface or network listener.
 * Input: JSON via stdin. Output: one JSON object. */
#include <sqlite3.h>
#include <sys/stat.h>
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
 run("PRAGMA trusted_schema=OFF;CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY,kind TEXT NOT NULL CHECK(kind IN ('received','sent','call')),number TEXT,stamp TEXT,body TEXT,ref TEXT UNIQUE,removed INTEGER NOT NULL DEFAULT 0);");
 const char *op=argv[1];
 if(!strcmp(op,"save")){
  run("BEGIN IMMEDIATE");
  query("INSERT INTO history(kind,number,stamp,body,ref) SELECT value->>'$.kind',value->>'$.number',value->>'$.time',value->>'$.text',value->>'$.ref' FROM json_each(?1) WHERE true ON CONFLICT(ref) DO NOTHING",buf,0);
  if(sqlite3_changes(db))run("DELETE FROM history WHERE id <= (SELECT id FROM history ORDER BY id DESC LIMIT 1 OFFSET 2000)");
  run("COMMIT"); puts("{\"ok\":true}");
 }else if(!strcmp(op,"list")){
  query("SELECT json_object('items',json_group_array(json_object('id',id,'kind',kind,'time',stamp,'number',number,'text',body))) FROM (SELECT * FROM history WHERE kind=?1 AND removed=0 ORDER BY id DESC LIMIT 100)",buf,1);
 }else if(!strcmp(op,"delete")){
  query("UPDATE history SET number=NULL,stamp=NULL,body=NULL,removed=1 WHERE id=json_extract(?1,'$.id') AND kind=json_extract(?1,'$.kind') AND removed=0",buf,0);
  puts(sqlite3_changes(db)?"{\"ok\":true}":"{\"error\":\"记录不存在\"}");
 }else die();
 free(buf);sqlite3_close(db);return 0;
}
