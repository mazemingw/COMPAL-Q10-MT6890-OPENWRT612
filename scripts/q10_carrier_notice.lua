-- Show only network/account notices from the four operator service numbers.
-- No sending; unrelated personal messages are not printed or saved.
local json=require('luci.jsonc')
local inbox=require('q10-sms').inbox()
local out={}
for _,m in ipairs(inbox.messages or {}) do
 local n=(m.number or ''):gsub('^%+86','')
 if n=='10099' or n=='10086' or n=='10010' or n=='10001' then
  for _,word in ipairs({'欠费','流量','停机','限速','余额','上网'}) do
   if (m.text or ''):find(word,1,true) then out[#out+1]={time=m.time,text=m.text};break end
  end
 end
 if #out>=8 then break end
end
print(json.stringify({carrier_notices=out}))
