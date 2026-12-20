local json=require("luci.jsonc")
local fs=require("nixio.fs")
local u=require("uci").cursor()
local function config()
 local v=u:get_all("q10power","main") or {}
 return {mode=v.mode or "normal",low=tonumber(v.low) or 50,high=tonumber(v.high) or 80}
end
local function threshold(p)
 local curve={{20,3710},{30,3760},{40,3810},{50,3860},{60,3910},{70,3960},{80,4030},{90,4110},{100,4200}}
 for i=2,#curve do
  local l,h=curve[i-1],curve[i]
  if p<=h[1] then return math.floor(l[2]+(h[2]-l[2])*(p-l[1])/10+0.5) end
 end
end
local function apply(c)
 assert(c.mode=="normal" or c.mode=="window" or c.mode=="direct","供电模式有误")
 if c.mode=="normal" then
  local old=config()
  c.low,c.high=old.low,old.high
  if old.low<20 or old.high>100 or old.high-old.low<10 or old.low%1~=0 or old.high%1~=0 then c.low,c.high=50,80 end
 end
 local lo,hi=tonumber(c.low),tonumber(c.high)
 assert(lo and hi and lo%1==0 and hi%1==0 and lo>=20 and hi<=100 and hi-lo>=10,"范围 20–100%，上下限至少间隔 10%")
 local window=c.mode=="normal" and "0 0 0" or ("%d %d %d"):format(threshold(lo),threshold(hi),c.mode=="direct" and 1 or 0)
 local it=fs.glob("/sys/bus/i2c/devices/*/q10_power/window")
 local path=it and it()
 assert(path,"电源驱动未就绪")
 local f=assert(io.open(path,"w"))
 f:setvbuf("no")
 assert(f:write(window));assert(f:close())
end
local ok,result=pcall(function()
 local v=config()
 if arg[1]=="save" then
  local c=assert(json.parse(io.read("*a")))
  apply(c)
  local saved=pcall(function()
   assert(u:set("q10power","main","supply"))
   for _,k in ipairs({"mode","low","high"}) do assert(u:set("q10power","main",k,tostring(c[k]))) end
   assert(u:commit("q10power"))
  end)
  if not saved then apply(v);error("保存失败，已退回原设置") end
  return config()
 elseif arg[1]=="start" then
  apply(v)
 end
 return v
end)
if not ok then result={error=tostring(result)} end
print(json.stringify(result))
if not ok and arg[1]=="start" then os.exit(1) end
