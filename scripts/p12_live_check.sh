set -eu
cd /tmp/q12-ui
tar -xf live.tar
sha256sum -c live.sha256 >/dev/null
sh -n usr/libexec/rpcd/q10
sh usr/sbin/q10-ports
sed 's|/usr/lib/q10/q10-radio.lua|/tmp/q12-ui/usr/lib/q10/q10-radio.lua|' test_q10_radio.lua >radio-test.lua
lua radio-test.lua
lua - <<'LUA'
local c=dofile('usr/lib/q10/q10-call-state.lua')
assert(not c.parse('result:0,count:0','OK').active)
assert(c.parse('result:0,count:1 call_id[0]:1,call_state[0]:0,','OK').active)
assert(not c.parse('result:0,count:1 call_id[0]:1,call_state[0]:3,','OK').active)
assert(c.parse('result:0,count:1 call_id[0]:1,call_state[0]:4,','OK').ringing)
assert(c.parse('','+CLCC: 1,1,1,0,0\n+CLCC: 2,0,0,0,0').active)
for _,f in ipairs({'call','call-state','voice','radio','history','sms'}) do assert(loadfile('usr/lib/q10/q10-'..f..'.lua')) end
print('MIPC/CLCC PASS')
LUA

