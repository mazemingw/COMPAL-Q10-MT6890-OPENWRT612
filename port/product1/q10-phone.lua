local json=require('luci.jsonc')
local function read(p)local f=io.open(p);if not f then return '' end;local s=f:read('*a');f:close();return s end
local radio=json.parse(read('/tmp/q10/radio.json')) or {}
local f=io.popen('Q10_MIPC_TIMEOUT=5 q10-cell-cli --at_cmd AT+CIREG? 2>/dev/null')
local raw=f and f:read('*a') or '';if f then f:close() end
local registered,cap=raw:match('%+CIREG:%s*%d+,%s*(%d+),%s*(%x+)')
local ims={registered=registered=='1',voice=false,sms=false}
cap=tonumber(cap or '0',16) or 0;ims.voice=cap%2==1;ims.sms=math.floor(cap/4)%2==1
local power=assert(loadfile('/usr/lib/q10/q10-radio.lua'))().power()
print(json.stringify({ready=true,technology=radio.technology,rsrp=radio.rsrp,ims=ims,battery={available=power.available,percent=power.percent,estimated=power.percent_estimated,charging=power.charging,voltage_v=power.voltage_v},sampled_at=os.time()}))
