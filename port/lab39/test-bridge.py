"""Exercise the actual ARM64 Lua, nixio, jsonc and worker protocol on a private socket."""
import base64,json,os,subprocess,tempfile,time
from pathlib import Path
src=Path(__file__).resolve().parent
root=Path(Path('out/lab39/last').read_text().strip())/'root'
env=dict(os.environ,LUA_CPATH=str(root/'usr/lib/lua/?.so'),LUA_PATH=str(root/'usr/lib/lua/?.lua'))
with tempfile.TemporaryDirectory() as name:
 d=Path(name)
 lua=d/'voice.lua'
 lua.write_text((root/'usr/lib/q10/q10-voice.lua').read_text().replace('/tmp/q10/voice.sock',str(d/'v.sock')))
 (d/'driver.c').write_text(r"""
#define main saved_main
#include "voice.c"
#undef main
#include <assert.h>
int main(int argc,char**argv){
 int s=socket(AF_UNIX,SOCK_STREAM,0);
 struct sockaddr_un a={.sun_family=AF_UNIX};
 strcpy(a.sun_path,argv[1]);assert(!bind(s,(void*)&a,sizeof a)&&!listen(s,1));
 for(int i=0;i<4;i++){
  struct request c={.fd=accept(s,NULL,NULL)};assert(c.fd>=0);
  for(int j=0;j<3200;j++)push(&down,j);
  int rc;
  while(!(rc=client(&c,"0123456789abcdef0123456789abcdef")))usleep(500);
  assert(rc>0);
  if(i==0)assert(up.n==3200 && up.data[1]==1);
  if(i==1)assert(muted && !up.n);
  if(i==2)assert(!muted && up.n==320);
  if(i==3)assert(done);
  close(c.fd);
 }
}
""")
 subprocess.run(['aarch64-linux-gnu-gcc','-O2','-static','-I',src,d/'driver.c','-o',d/'driver'],check=True)
 proc=subprocess.Popen(['qemu-aarch64',d/'driver',d/'v.sock'])
 try:
  for _ in range(100):
   if (d/'v.sock').exists():break
   time.sleep(.01)
  payload=b''.join(i.to_bytes(2,'little') for i in range(3200))
  for op,n in [('frame',6400),('mute',0),('frame',640),('close',0)]:
   req=dict(op=op,token='0123456789abcdef'*2,pcm=base64.b64encode(payload[:n]).decode())
   raw=subprocess.check_output(['qemu-aarch64','-L',root,root/'usr/bin/lua',lua],input=json.dumps(req).encode(),env=env,timeout=4)
   result=json.loads(raw);assert not result.get('error'),result.get('error')
   assert result['queued_ms']==n//32 and result['target_ms']==80
   assert base64.b64decode(result['pcm'])==payload
  assert proc.wait(3)==0
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
 print('PASS ARM64 Lua and C voice bridge, 6400-byte duplex, mute, resume, close')
