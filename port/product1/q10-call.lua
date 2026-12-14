local json=require('luci.jsonc')
local S={}
local function quote(s)return "'"..s:gsub("'","'\\''").."'" end
local function run(c)local f=assert(io.popen(c..' 2>&1'));local o=f:read('*a');f:close();return o end
local CLI='/usr/sbin/q10-cell-cli'
-- Mainland numbers are dialled without the country code; add +86 only when the
-- number is a bare 11-digit mobile or a 0-prefixed landline.
local function normalize(number)
 number=tostring(number or ''):gsub('[%s%-%(%)]','')
 if number:match('^%+[1-9]%d+$') and #number>=5 and #number<=16 then return number end
 if #number==13 and number:match('^861[3-9]'..string.rep('%d',9)) then return '+'..number end
 if #number==11 and number:match('^1[3-9]'..string.rep('%d',9)) then return '+86'..number end
 if #number>=10 and #number<=12 and number:match('^0[1-9]%d+$') then return '+86'..number end
 error('号码格式无效：可用 11 位手机号、带 +86 的号码，或 0 开头的固话')
end
function S.dial(a)
 local number=normalize(a.number)
 local raw=run('timeout 40 '..CLI..' --dial_request='..quote(number))
 return {ok=not raw:find('ERROR') and not raw:find('error'),number=number,output=raw:sub(1,200)}
end
function S.hangup()
 local raw=run('timeout 20 '..CLI..' --hangup_all')
 return {ok=true,output=raw:sub(1,200)}
end
function S.status()
 local call=run('timeout 20 '..CLI..' --get_call_status')
 local clcc=run('timeout 20 '..CLI.." --at_cmd 'AT+CLCC'")
 local ims=run('timeout 20 '..CLI..' --ims_get_status')
 local cireg=run('timeout 20 '..CLI.." --at_cmd 'AT+CIREG?'")
 local active=false
 for _,st in ipairs{'0','1'} do
  if clcc:find('%+CLCC: %d+,%d+,'..st..',') then active=true end
 end
 return {status=call:gsub('%s+$',''):sub(1,200),clcc=clcc:sub(1,400),ims=ims:gsub('%s+$',''):sub(1,80),
  cireg=(cireg:gsub('%s+$',''):sub(1,120)),active=active}
end
if arg and arg[1] then local m=arg[1]
 local ok,r=pcall(function()
  if m=='status' then return S.status() elseif m=='hangup' then return S.hangup() else return S.dial(json.parse(io.read('*a')) or {}) end
 end)
 print(json.stringify(ok and r or {error=tostring(r)}))
end
return S
