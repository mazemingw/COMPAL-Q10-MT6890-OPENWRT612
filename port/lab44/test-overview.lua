-- Prepend the patched q10-radio.lua as a local module named radio.
local function ca(raw)
 return radio.parse({edmfapp=raw}).carriers
end
local c=ca([[+EDMFAPP: 6,4,"NR PCC",78,191,633984,11,11,2,2,3,4,32,3,18,20,-18,0,0,6,13515,401,11,11
+EDMFAPP: 6,4,"NR SCC 1",2,0,78,191,627264,11,255,3,255,1,255,96,255,4,255,255,0,0,255,3038,0,11,255
+EDMFAPP: 6,4,"NR SCC 2",1,0,41,123,504990,4,4]])
assert(#c==2 and c[1].dl_bw_mhz==100 and c[2].dl_bw_mhz==100 and c[2].pci==191)
c=ca([[+EDMFAPP: 6,4,"LTE PCC",3,10,1500,0
+EDMFAPP: 6,4,"LTE SCC 1",2,0,3,10,1600,5
+EDMFAPP: 6,4,"NR SCC 2",2,0,41,123,504990,255
+EDMFAPP: 6,4,"NR SCC 3",2,0,78,191,627264]])
assert(#c==4 and c[1].dl_bw_mhz==1.4 and c[2].dl_bw_mhz==20 and not c[3].dl_bw_mhz and not c[4].dl_bw_mhz)
local cpu=radio.cpu()
assert(cpu.total_ticks>0 and cpu.total_ticks>=cpu.idle_ticks and cpu.idle_ticks>0)
print("PASS active and inactive SCC, BW enum, missing values, CPU counters")
