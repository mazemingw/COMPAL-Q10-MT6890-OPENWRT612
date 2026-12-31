-- Bounded chunks of the two fixed log files, for an explicit LuCI export.
local json=require('luci.jsonc')
local function chunk(req)
 local part=req and req.part
 if type(part)~='number' or part%1~=0 or part<0 or part>31 then return {error=true} end
 local f=io.open('/proc/device-tree/i2c@11c44000/charger@5b/compatible','rb')
 if not f then return {error=true} end
 local dt=f:read(96)
 f:close()
 if dt~='compal,q10-rt9467-telemetry\0' then return {error=true} end
 local path='/etc/q10/zero-voltage.csv'..(part<16 and '.1' or '')
 f=io.open(path,'rb')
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
