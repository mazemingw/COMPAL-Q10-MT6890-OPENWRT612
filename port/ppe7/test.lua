local inputs={
 ['/proc/uptime']='300.11 81.22',
 ['/sys/kernel/ccci/boot']='md1:4',
 ['/proc/q10_ppe_status']='stage=2 errno=0 med_ready=1 usb_ifindex=7 binding_enabled=0 med_consumed=5747 lab=6 mdma_ctx=5747 mdma_done=5747 tables=1/1 pit_rd=594 rd=5747 wr=5747',
 ['/proc/q10_ppe_snapshot']='ssr0_wr=11494 ssr0_rd=11494 bat_wr=5746 bat_rd=5747 ul23=829423616',
 ['/tmp/q10/data-call.json']='{"result":1316563,"ifname":"ccmni2","other":"SECRET"}',
 ['/sys/class/net/ccmni2/statistics/rx_bytes']='10019',
 ['ifstatus cellular 2>/dev/null']='{"up":true,"l3_device":"ccmni2","ip":"SECRET"}',
 ['/usr/sbin/q10-radio-status 2>/dev/null']='{"act":11,"sinr":-2,"rsrp":-87,"operator":"SECRET"}'}
local function fake(n)
 if inputs[n] then return {read=function()return inputs[n] end,close=function() end} end
end
local run=assert(loadfile('port/ppe7/ppe.lua'))
local j=require('luci.jsonc')
local log=print
local x
print=function(v)assert(not v:find('SECRET'));x=j.parse(v)end
io.open=fake;io.popen=fake
run()
assert(x.lab==6 and x.ppe==1 and x.rd==5747 and x.pit_rd==594 and x.ssr0_wr==11494 and x.bat_rd==5747)
assert(x.cell_rx_bytes==10019 and x.sinr==-2 and x.result==1316563 and x.up==1 and x.tables=='1/1' and x.md==4)
inputs['/proc/q10_ppe_status']='stage=4 errno=0 med_ready=1 lab=7 wifi_tagged=301 usb_tagged=302 wifi_queued=21 usb_queued=232 wifi_bound=2 usb_bound=3 remaining=88'
inputs['/sys/class/net/uap0/statistics/tx_bytes']='864'
inputs['/sys/class/net/muap0/statistics/tx_bytes']='123'
run()
assert(x.lab==7 and x.wifi_tx_bytes==987 and x.wifi_bound==2 and x.usb_bound==3 and x.remaining==88 and x.usb_queued==232 and x.wifi_queued==21 and x.bat_rd==5747)
inputs['/proc/q10_ppe_status']='stage=2 errno=-110 med_ready=1 lab=5'
run()
assert(x.lab==5 and x.errno==-110 and not x.bat_rd)
inputs['/proc/q10_ppe_status']=nil;inputs['/tmp/q10/data-call.json']='{'
run()
assert(x.ppe==0 and not x.lab and not x.result)
log('ARM64 Lua Lab7 / Lab6 / Lab5 / P20 fixtures OK')
