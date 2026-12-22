-- Local authenticated rpcd transport. One owner per call. No public media port.
local n=require('nixio')
local json=require('luci.jsonc')
local function exchange()
 local a=json.parse(io.read('*a')) or {}
 assert(type(a.token)=='string' and #a.token==32 and a.token:match('^%x+$'),'无效会话')
 assert(a.op=='open' or a.op=='frame' or a.op=='mute' or a.op=='close','无效操作')
 assert(type(a.pcm)=='string' and #a.pcm<=8536 and a.pcm:match('^[A-Za-z0-9+/=]*$'),'数据格式错误')
 local pcm=a.pcm=='' and '' or n.bin.b64decode(a.pcm)
 assert(pcm and #pcm<=6400 and #pcm%2==0,'PCM 帧错误')
 if a.op=='open' then
  local call=dofile('/usr/lib/q10/q10-call-state.lua').read()
  assert(call.active,'基带尚未确认通话接通，请稍后重试')
  local child=n.fork()
  assert(child,'无法启动语音')
  if child==0 then
   n.setsid()
   local dev=n.open('/dev/null','w')
   n.dup(dev,n.stdout);n.dup(dev,n.stderr)
   local reader,writer=n.pipe()
   writer:write(a.token);writer:close()
   n.dup(reader,n.stdin)
   n.exec('/usr/sbin/q10-voice')
   os.exit(1)
  end
 end
 local s=n.socket('unix','stream')
 s:setopt('socket','rcvtimeo',1)
 s:setopt('socket','sndtimeo',1)
 local ok=false
 for i=1,(a.op=='open' and 20 or 1) do
  if s:connect('/tmp/q10/voice.sock') then ok=true;break end
  n.nanosleep(0,25000000)
 end
 assert(ok,'语音桥未运行，请检查基带音频端口')
 local req=a.token..(a.op=='close' and 'X' or a.op=='mute' and 'M' or 'F')..string.char(#pcm%256,math.floor(#pcm/256))..pcm
 local i=1
 while i<=#req do local z=s:write(req:sub(i));assert(z and z>0,'语音发送中断');i=i+z end
 local function read(k)
  local b=''
  while #b<k do local z=s:read(math.min(2048,k-#b));assert(z and #z>0,'会话已结束或正在另一页面使用');b=b..z end
  return b
 end
 local h=read(52)
 local function word(j)local a,b,c,d=h:byte(j,j+3);return a+b*256+c*65536+d*16777216 end
 local size=word(17);assert(size<=6400)
 local data=read(size);s:close()
 return {stage=word(1),ul=word(5),dl=word(9),reason=word(13),queued_ms=word(21),target_ms=word(25),
  underruns=word(29),gap_ms=word(33),dropped_ms=word(37),large_requests=word(41),
  slow_requests=word(45),max_request_ms=word(49),pcm=size>0 and n.bin.b64encode(data) or ''}
end
local ok,r=pcall(exchange)
print(json.stringify(ok and r or {error=tostring(r):gsub('^.-:%d+: ','')}))
