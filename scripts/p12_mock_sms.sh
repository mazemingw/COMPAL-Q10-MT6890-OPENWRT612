set -eu
cd /tmp/q12-ui
# Substitute both the database and every shell call before using the module.
sed -e "s|/usr/lib/q10/q10-history.lua|/tmp/q12-ui/test.lua|" -e 's/^local function run(s).*/local run=mock/' q12-sms.lua >sms-test.lua
grep -q '^local run=mock$' sms-test.lua
! grep -q 'io.popen' sms-test.lua
lua - <<'LUA'
local original='000004812143000862211512345600044F60597D'
local value=original
local deleted=false
function mock(cmd)
 if cmd:find('ICCID') then return '+ICCID: 00000000000000000000\r\nOK\r\n+CPMS: "SM",1,10\r\nOK' end
 if cmd:find('CMGL') then return '+CMGL: 1,0,,20\r\n'..original..'\r\nOK\r\n' end
 if cmd:find('CMGR=1,1') then return '+CMGR: 0,,20\r\n'..value..'\r\nOK' end
 if cmd:find('CMGD=1,0') then deleted=true;return 'OK' end
 error('unexpected mock')
end
local s=dofile('sms-test.lua')
local m=s.inbox().messages[1]
assert(m.text=='你好',m.text)
local params={proofs=require('luci.jsonc').stringify(m.proofs)}
value='01'
assert(not pcall(s.remove,params) and not deleted)
value=original
assert(s.remove(params).ok and deleted)
print('MOCK ONLY: Chinese SIM archive, replaced-slot rejection and targeted deletion PASS')
LUA
