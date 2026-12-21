-- FG360 SDK mipc-wan-cli.c nw_get_rat(), MIPC_NW_SET_NR_REQ.
local codes={auto=21,mixed=19,sa=15,nsa=19,lte=3,wcdma=1,gsm=0}
local function getrat()
 local raw=at('AT+ERAT?'):match('%+ERAT:%s*([^\n]+)')
 if not raw then return {} end
 local n,lock=raw:gsub('%s+',''):match('^%d+,%d+,(%d+),%d+,(%d+)')
 local opt=tonumber(at('AT+E5GOPT?'):match('%+E5GOPT:%s*(%d+)'))
 n=tonumber(n)
 local k=({[21]='auto',[19]='mixed',[3]='lte',[15]='sa',[1]='wcdma',[0]='gsm'})[n]
 if n==19 and opt==5 then k='nsa' end
 return {mode=k,raw=raw,code=n,opt=opt,locked=lock=='1'}
end
local function setmode(n)
 local f=assert(io.popen('Q10_MIPC_TIMEOUT=10 /usr/sbin/q10-cell-cli --nw_set_rat '..n))
 local v=f:read('*a');f:close()
 assert(v:find('nw_set_rat success',1,true),'基带未确认制式切换')
end
function C.rat(a)
 local n=codes[a.mode];assert(n,'制式无效')
 local before=getrat()
 assert(before.mode and not before.locked,'原设置未知或已锁定，未修改')
 local nr=a.mode=='nsa' and 5 or 7
 local change=n>=15 and before.opt~=nr
 if change then assert(({[1]=true,[3]=true,[5]=true,[7]=true})[before.opt],'无法读取原 NR 选项') end
 local ok,val=pcall(function()
  if change then send('AT+E5GOPT='..nr) end
  if before.code~=n then setmode(n) end
  for i=1,3 do
   os.execute('sleep 1')
   local now=getrat()
   if now.mode==a.mode and (not change or now.opt==nr) then
    return {rat=now,ok=true,message='基带已确认设置，请等待重新驻网'}
   end
  end
  error('回读不一致')
 end)
 if ok then return val end
 if change then pcall(send,'AT+E5GOPT='..before.opt) end
 if before.code~=n then pcall(setmode,before.code) end
 local final=getrat()
 return {rat=final,ok=false,error=tostring(val)..((final.code==before.code and final.opt==before.opt) and '，已恢复原设置' or '，请核对设置并恢复自动')}
end
