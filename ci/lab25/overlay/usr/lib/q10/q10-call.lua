local json=require('luci.jsonc')
local S={}
local H=dofile('/usr/lib/q10/q10-history.lua')
local function quote(s)return "'"..s:gsub("'","'\\''").."'" end
local function run(c)local f=assert(io.popen(c..' 2>&1'));local o=f:read('*a');f:close();return o end
local CLI='/usr/sbin/q10-cell-cli'
-- Mainland numbers are dialled without the country code; add +86 only when the
-- number is a bare 11-digit mobile or a 0-prefixed landline.
local function normalize(number)
 number=tostring(number or ''):gsub('[%s%-%(%)]','')
 if number:match('^%+[1-9]%d+$') and #number>=5 and #number<=16 then return number end
 if number:match('^100%d%d$') then return number end
 if #number==13 and number:match('^861[3-9]'..string.rep('%d',9)) then return '+'..number end
 if #number==11 and number:match('^1[3-9]'..string.rep('%d',9)) then return '+86'..number end
 if #number>=10 and #number<=12 and number:match('^0[1-9]%d+$') then return '+86'..number end
 error('号码格式无效：可用 100xx 运营商短号、11 位手机号、带 +86 的号码，或 0 开头的固话')
end
function S.dial(a)
 local number=normalize(a.number)
 local raw=run('timeout 40 '..CLI..' --dial_request='..quote(number))
 local busy=raw:upper():match('%f[%a]BUSY%f[%A]')~=nil
 local result=tonumber((raw:match('result:%s*(%d+)')))
 local ok=not busy and not raw:lower():find('error') and (result==0 or (result==nil and (raw:find('OK') or raw:find('final dial number:'))~=nil))
 local saved=pcall(H.add,'call',number,busy and '占线' or ok and '拨出 · 已提交' or '拨出 · 未确认')
 return {ok=ok,busy=busy,saved=saved,number=number,output=busy and '对方忙线' or raw:sub(1,200)}
end
function S.dtmf(a)
 assert(type(a.key)=='string' and a.key:match('^[0-9*#]$'),'无效按键')
 local current=dofile('/usr/lib/q10/q10-call-state.lua').read()
 assert(current.active,'电话尚未接通，按键未发送')
 local raw=run('Q10_MIPC_TIMEOUT=3 '..CLI..' --at_cmd '..quote('AT+VTS='..a.key))
 if raw:match('OK') and not raw:match('ERROR') then return {ok=true} end
 return {error='基带未确认按键，已停止后续按键'}
end
function S.answer()
 local raw=run('timeout 15 '..CLI..' --answer_ringing')
 return {ok=raw:match('result:%s*0')~=nil or raw:match('OK')~=nil,output=raw:sub(1,120)}
end
function S.hangup()
 local raw=run('timeout 20 '..CLI..' --hangup_all')
 return {ok=not raw:lower():find('error') and raw~='',output=raw:sub(1,200)}
end
function S.status()
 local mode=arg[2]
 local current=mode=='radio' and {} or dofile('/usr/lib/q10/q10-call-state.lua').read()
 if mode=='quick' then return current end
 local ims=run('Q10_MIPC_TIMEOUT=3 timeout 4 '..CLI..' --ims_get_status')
 local sample=run('Q10_MIPC_TIMEOUT=3 timeout 4 '..CLI.." --at_cmd 'AT+CIREG?' --at_cmd 'AT+COPS?' --at_cmd 'AT+C5GREG?' --at_cmd 'AT+CEREG?'")
 local cireg=sample:match('[^\r\n]*%+CIREG:[^\r\n]+') or ''
 current.bearer=dofile('/usr/lib/q10/q10-bearer.lua').parse(sample)
 current.ims=ims:gsub('%s+$',''):sub(1,80)
 current.cireg=cireg:gsub('%s+$',''):sub(1,120)
 return current
end
if arg and arg[1] then local m=arg[1]
 local ok,r=pcall(function()
  if m=='dtmf' then return S.dtmf(json.parse(io.read('*a')) or {}) elseif m=='answer' then return S.answer() elseif m=='status' then return S.status() elseif m=='hangup' then return S.hangup() else return S.dial(json.parse(io.read('*a')) or {}) end
 end)
 print(json.stringify(ok and r or {error=tostring(r)}))
end
return S
