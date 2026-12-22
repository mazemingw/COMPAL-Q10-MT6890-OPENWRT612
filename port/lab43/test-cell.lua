-- Run the installed Lua module against controlled telemetry under QEMU.
local sample
local realopen=io.open
io.open=function(path,...)
 if path=='mock-telemetry' then
  return {read=function()return sample end,close=function()end}
 end
 if path:sub(1,5)=='/sys/' or path:sub(1,5)=='/tmp/' then return nil end
 return realopen(path,...)
end
package.loaded['nixio.fs']={dir=function()end,glob=function()return string.gmatch('mock-telemetry','.+') end}
package.loaded['luci.jsonc']={}
local m=dofile(arg[1])
local t={available=true,cell_50e=1,eta_mode=2,eta_limit=100,eta_min=85,ibat_ua=1800000}
m.eta(t);assert(t.time_label=='预计充满' and t.time_text=='约 1 小时 25 分钟')
t.eta_limit=80;m.eta(t);assert(t.time_label=='预计充至 80%')
t.eta_mode=1;t.eta_min=120;m.eta(t);assert(t.time_label=='预计可用' and t.time_text=='约 2 小时')
t.eta_mode=3;m.eta(t);assert(t.time_text:find('直供中'))
t.eta_mode=4;m.eta(t);assert(t.time_text=='已充满')
print('PASS ARM64 ETA labels')
local base='vbat_uv=3980000\ncell_50e=1\nstatus=2\nvbus_uv=0\ncv_mv=4150\n'
sample=base..'soc_50e=49\n'
local r=m.power()
assert(r.available and r.percent==49 and r.percent_estimated and r.voltage_v==3.98 and r.cv_mv==4150)
sample=base
assert(not m.power().available)
sample=base..'soc_50e=0\n'
assert(m.power().percent==0)
sample=base..'soc_50e=99\ngauge_soc=62\n'
assert(m.power().percent==62 and not m.power().percent_estimated)
sample=base..'board_mode=1\nsoc_50e=52\n'
assert(not m.power().available)
sample=base..'cv_fault=1\n'
assert(m.power().fastcharge_note:find('校验失败'))
print('PASS ARM64 50E telemetry, zero, missing, gauge, batteryless, fault')
