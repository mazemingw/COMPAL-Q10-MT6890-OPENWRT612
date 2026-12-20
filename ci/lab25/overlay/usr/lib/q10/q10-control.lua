-- MD700 controls adapted from this device's backed-up q10lockctl.
local json=require('luci.jsonc')
local C={}
local path='/etc/q10/radio-control.json'
local function read() local f=io.open(path);if not f then return {} end;local r=json.parse(f:read('*a'));f:close();return r or {} end
local function save(t) local f=assert(io.open(path..'.new','w'));f:write(json.stringify(t));f:close();assert(os.rename(path..'.new',path)) end
local function quote(s) return "'"..s:gsub("'","'\\''").."'" end
local function at(command)
 local f=assert(io.popen('Q10_MIPC_TIMEOUT=5 /usr/sbin/q10-cell-cli --at_cmd '..quote(command)..' 2>&1'))
 local s=f:read('*a');f:close();return (s:gsub('\r',''):gsub('^AT response:',''))
end
local function send(command) local s=at(command);assert(s:match('OK%s*$') and not s:find('ERROR'),s);return s end
local function masks(s)
 local body=s:match('%+EPBSEH:%s*([^\n]+)');assert(body,'未读取到基带频段掩码：'..s)
 local r={};for v in body:gmatch('"([%x]+)"') do r[#r+1]=v:upper() end
 assert(#r>=4 and #r[1]==8 and #r[2]==8 and #r[3]==16 and #r[4]==24,'基带掩码长度异常');return r
end
local function bits(hex)
 -- OpenWrt's patched Lua base-16 conversion saturates above signed 32-bit.
 -- Decode nibbles, preserving word order without ever parsing a whole u32.
 local r={};for k=0,#hex/8-1 do for nib=0,7 do local pos=k*8+8-nib;local n=tonumber(hex:sub(pos,pos),16)
  for b=0,3 do if math.floor(n/2^b)%2==1 then r[#r+1]=k*32+nib*4+b+1 end end
 end
 end;return r
end
local function encode(s,cap,words)
 assert(type(s)=='string' and #s<=300 and s:match('^%d[%d,]*$'),'请选择至少一个频段')
 local allowed={};for _,b in ipairs(bits(cap)) do allowed[b]=true end
 local values={};for k=1,words*8 do values[k]=0 end;local seen={}
 for v in s:gmatch('%d+') do local b=tonumber(v);assert(allowed[b],'不支持的频段 '..b)
  if not seen[b] then local word=math.floor((b-1)/32);local within=(b-1)%32;local k=word*8+8-math.floor(within/4);values[k]=values[k]+2^(within%4);seen[b]=true end
 end
 local digits='0123456789ABCDEF';local r={};for k=1,words*8 do r[k]=digits:sub(values[k]+1,values[k]+1) end;return table.concat(r)
end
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

function C.status()
 local cap=masks(at('AT+EPBSEH=?'));local cur=masks(at('AT+EPBSEH?'))
 local cell=at('AT+EMMCHLCK?'):match('%+EMMCHLCK:%s*([^\n]+)')
 return {rat=getrat(),supported={lte=bits(cap[3]),nr=bits(cap[4])},current={lte=bits(cur[3]),nr=bits(cur[4])},cell=cell or '未报告',saved=read()}
end
local function setbands(m)
 send('AT+EPBSEH="'..table.concat(m,'","',1,4)..'"')
 local after=masks(at('AT+EPBSEH?'));for i=1,4 do assert(after[i]==m[i]:upper(),'频段写入后的回读不匹配') end
end
function C.bands(a)
 local cfg=read();local cap=masks(at('AT+EPBSEH=?'));local cur=masks(at('AT+EPBSEH?'))
 if not cfg.baseline then cfg.baseline={cur[1],cur[2],cur[3],cur[4]} end
 local target={cur[1],cur[2],encode(a.lte,cap[3],2),encode(a.nr,cap[4],3)}
 setbands(target);cfg.bands=target;save(cfg)
 return {ok=true,message='频段已写入并回读匹配',current={lte=bits(target[3]),nr=bits(target[4])}}
end
function C.reset_bands()
 local cfg=read();assert(cfg.baseline,'尚未修改过频段，无需恢复');setbands(cfg.baseline);cfg.bands=nil;save(cfg)
 return {ok=true,message='已恢复修改前的频段'}
end
function C.cell(a)
 local rat,pci,n=tonumber(a.rat),tonumber(a.pci),tonumber(a.arfcn)
 assert((rat==7 or rat==11) and pci and pci%1==0 and pci>=0 and pci<=(rat==11 and 1007 or 503),'PCI / RAT 不正确')
 assert(n and n%1==0 and n>=0 and n<=(rat==11 and 3279165 or 262143),'ARFCN 不正确')
 send(string.format('AT+EMMCHLCK=1,%d,0,%d,%d,0',rat,n,pci))
 local cfg=read();cfg.cell={rat=rat,pci=pci,arfcn=n};save(cfg)
 return {ok=true,message='基带已接受锁定指令；请核对服务小区是否已切换到目标 PCI / ARFCN',target=cfg.cell}
end
function C.reset_cell()
 send('AT+EMMCHLCK=0');local cfg=read();cfg.cell=nil;save(cfg);return {ok=true,message='已解除小区锁定'}
end
function C.restore()
 local cfg=read();if cfg.bands then setbands(cfg.bands) end
 if cfg.cell then C.cell(cfg.cell) end
 return {ok=true}
end
if arg and arg[1] then
 local method=arg[1];local a=json.parse(io.read('*a') or '') or {}
 local okay,result=pcall(function() assert(C[method],'未知操作');return C[method](a) end)
 if okay and method~='status' and method~='restore' then
  os.execute('/usr/sbin/q10-control-redial >/tmp/q10/control-redial.log 2>&1 </dev/null &')
  result.redial_requested=true
 end
 if not okay then result={ok=false,error=tostring(result)} end
 print(json.stringify(result));if not okay and method=='restore' then os.exit(1) end
end
return C
