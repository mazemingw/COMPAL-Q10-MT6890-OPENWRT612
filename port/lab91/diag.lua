-- Bounded chunks of the two fixed log files, for an explicit LuCI export.
local json=require('luci.jsonc')
local function chunk(req)
 local part=req and req.part
 if part==32 then
  local file=io.open('/etc/q10/lab91-diag/start','r')
  local start=file and tonumber(file:read(32)) or nil
  if file then file:close() end
  local sec=os.time()
  local remaining=0
  if start and start>=1735689600 and sec>=start then remaining=math.max(0,start+86400-sec) end
  return {remaining=remaining,waiting=(not start or sec<1735689600 or sec<start)}
 end
 if type(part)~='number' or part%1~=0 or part<0 or part>31 then return {error=true} end
 local path='/etc/q10/lab91-diag/power.csv'..(part<16 and '.1' or '')
 local f=io.open(path,'rb')
 if not f then return {data='',size=0} end
 local size=f:seek('end')
 if not size or size>524288 or not f:seek('set',part%16*32768) then
  f:close()
  return {error=true}
 end
 local data=f:read(32768) or ''
 f:close()
 return {data=data,size=size}
end
print(json.stringify(chunk(json.parse(io.read('*l') or '{}'))))
