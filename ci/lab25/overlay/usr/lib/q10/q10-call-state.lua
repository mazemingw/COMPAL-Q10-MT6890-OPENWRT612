-- SDK call_dial.c reports the same states as 3GPP CLCC. Only parse real entries.
local M={}
function M.parse(mipc,at)
 local result={active=false,ringing=false}
 local function accept(s,num)
  if not s or s<0 or s>5 then return end
  if s==4 or s==5 then result.ringing=true;result.incoming_number=num or result.incoming_number end
  if s==0 then result.active=true end
  if not result.state or s==0 or (result.state~=0 and (s==4 or s==5)) then
   result.state=s;result.number=num
  end
 end
 for s,tail in at:gmatch('%+CLCC:%s*%d+%s*,%s*%d+%s*,%s*(%d+)([^\r\n]*)') do
  accept(tonumber(s),tail:match('"([+%d]+)"'))
 end
 local count=tonumber((mipc:match('result:%s*0%s*,%s*count:%s*(%d+)')))
 if count and count>0 then
  for i,s in mipc:gmatch('call_state%[(%d+)%]%s*:%s*(%d+)') do
   if tonumber(i)<count and tonumber(s)~=result.state then accept(tonumber(s)) end
  end
 end
 return result
end
function M.read()
 local function get(opt)
  local f=io.popen('Q10_MIPC_TIMEOUT=3 /usr/sbin/q10-cell-cli '..opt..' 2>/dev/null')
  if not f then return '' end
  local out=f:read('*a');f:close();return out or ''
 end
 return M.parse(get('--get_call_status'),get('--at_cmd AT+CLCC'))
end
return M
