-- Read-only radio decoding. Neighbor cells are never treated as CA carriers.
local json=require('luci.jsonc')
local M={}
local function trim(s) return (tostring(s or ''):gsub('^%s+',''):gsub('%s+$','')) end
local function csv(s)
 local out,part,quote={},'',false
 for i=1,#s do
  local c=s:sub(i,i)
  if c=='"' then quote=not quote elseif c==',' and not quote then out[#out+1]=trim(part);part='' else part=part..c end
 end
 out[#out+1]=trim(part);return out
end
local function lines(s) return (tostring(s or '')..'\n'):gmatch('([^\r\n]+)') end
local function read(path) local f=io.open(path);if not f then return '' end;local s=f:read('*a');f:close();return s end
local lte={
 {1,0,599,2110},{2,600,1199,1930},{3,1200,1949,1805},{4,1950,2399,2110},{5,2400,2649,869},
 {7,2750,3449,2620},{8,3450,3799,925},{12,5010,5179,729},{13,5180,5279,746},
 {17,5730,5849,734},{18,5850,5999,860},{19,6000,6149,875},{20,6150,6449,791},
 {25,8040,8689,1930},{26,8690,9039,859},{28,9210,9659,758},{32,9920,10359,1452},
 {34,36200,36349,2010},{38,37750,38249,2570},{39,38250,38649,1880},{40,38650,39649,2300},
 {41,39650,41589,2496},{42,41590,43589,3400},{43,43590,45589,3600},
 {48,55240,56739,3550},{66,66436,67335,2110},{71,68586,68935,617}}
function M.frequency(rat,n)
 n=tonumber(n);if not n then return nil end
 if rat=='NR' then
  if n>=0 and n<600000 then return n*0.005 end
  if n<=2016666 then return 3000+(n-600000)*0.015 end
  if n<=3279165 then return 24250.08+(n-2016667)*0.06 end
 else for _,b in ipairs(lte) do if n>=b[2] and n<=b[3] then return b[4]+(n-b[2])*0.1 end end end
end
local function band(rat,n)
 if rat=='LTE' then for _,b in ipairs(lte) do if n>=b[2] and n<=b[3] then return b[1] end end;return nil end
 -- ARFCN alone cannot disambiguate overlapping n77/n78; prefer ECSQ/GTCAINFO.
 if n>=499200 and n<=537999 then return 41 end
 if n>=693334 and n<=733333 then return 79 end
 if n>=620000 and n<=653333 then return '77/78' end
 if n>653333 and n<=680000 then return 77 end
 if n>=151600 and n<=160600 then return 28 end
 if n>=361000 and n<=376000 then return 3 end
 if n>=422000 and n<=434000 then return 1 end
end
local function enum_band(value,kind)
 local s=tostring(value);local plain=s:match('^[nNbB](%d+)$')
 if plain then return tonumber(plain),s:match('^[nN]') and 'NR' or 'LTE' end
 local n=tonumber(s);if not n then return nil,kind end
 if s:sub(1,2)=='50' and #s>=3 then return tonumber(s:sub(3)),'NR' end
 if n>=101 and n<=188 then return n-100,'LTE' end
 return n,kind
end
local operators={['46015']='中国广电',['46000']='中国移动',['46002']='中国移动',['46007']='中国移动',
 ['46001']='中国联通',['46006']='中国联通',['46009']='中国联通',['46003']='中国电信',['46005']='中国电信',['46011']='中国电信'}
function M.parse(raw)
 local r={ready=true,source='MediaTek AT',carriers={},neighbors={},sampled_at=os.time()}
 for line in lines(raw.cops) do
  local s=line:match('%+COPS:%s*(.*)')
  if s then local c=csv(s);r.plmn=c[3];r.operator=operators[c[3]] or c[3];r.act=tonumber(c[4]) end
 end
 local technology={[7]='LTE',[10]='LTE',[11]='NR SA',[12]='NR',[13]='NR NSA'}
 r.technology=technology[r.act] or '未注册'
 local signals={}
 for line in lines(raw.ecsq) do
  local s=line:match('%+ECSQ:%s*(.*)')
  if s then
   local f=csv(s);local kind=tonumber(f[8])==32768 and 'NR' or (tonumber(f[8])==4096 and 'LTE' or nil)
   if kind and tonumber(f[7]) and tonumber(f[7])<0 then
    local sig={rsrp=tonumber(f[7])/4,rsrq=tonumber(f[6]) and tonumber(f[6])/4,band=tonumber(f[10])}
    if tonumber(f[9]) and math.abs(tonumber(f[9]))<1000 then sig.sinr=tonumber(f[9])/4;sig.sinr_approx=true end
    signals[kind]=sig
   end
  end
 end
 for line in lines(raw.cesq) do
  local s=line:match('%+CESQ:%s*(.*)')
  if s then local f=csv(s)
   if #f>=9 then
    local nr=signals.NR or {};local sinr=tonumber(f[9]);local q=tonumber(f[7]);local p=tonumber(f[8])
    -- FG360 pp.42-43: 1=-23 dB, each step 0.5 dB. Report bin lower bound.
    if sinr and sinr>=1 and sinr<=126 then nr.sinr=-23+(sinr-1)*0.5;nr.sinr_approx=true end
    if not nr.rsrq and q and q>=1 and q<=125 then nr.rsrq=-43+(q-1)*0.5 end
    if not nr.rsrp and p and p>=1 and p<=126 then nr.rsrp=-157+p end
    signals.NR=nr
   end
  end
 end
 local primary
 for line in lines(raw.ecell) do
  local s=line:match('%+ECELL:%s*(.*)')
  if s then
   local f=csv(s);local count=tonumber(f[1]) or 0
   if count<=64 and #f>=1+15*count then for i=0,count-1 do
    local k=2+15*i;local rat=(tonumber(f[k])==11 or tonumber(f[k])==12) and 'NR' or 'LTE'
    local c={rat=rat,cell_id=f[k+1],tac=f[k+2],pci=tonumber(f[k+5]),arfcn=tonumber(f[k+14])}
    local p,q,sn=tonumber(f[k+6]),tonumber(f[k+7]),tonumber(f[k+11])
    if p and p>=1 and p<=127 then c.rsrp=p-156 end
    if q and q>=1 and q<=127 then c.rsrq=q*0.5-43 end
    if sn and sn>=1 and sn<=127 then c.sinr=sn*0.5-23;c.sinr_approx=true end
    if c.arfcn then c.frequency_mhz=M.frequency(rat,c.arfcn);c.band=band(rat,c.arfcn) end
    if i==0 then primary=c;c.role='PCC';local sig=signals[rat] or {}
     for key,value in pairs(sig) do c[key]=value end
    else r.neighbors[#r.neighbors+1]=c end
   end end
  end
 end
 -- Native MD700 engineering query, recovered from this Q10's ROM_0.
 -- SCC state 1 is configured/inactive; only state 2 is an active carrier.
 for line in lines(raw.edmfapp) do
  local body=line:match('%+EDMFAPP:%s*(.*)')
  if body then
   local f=csv(body);local rat,role
   if f[3] then rat,role=f[3]:match('^(NR)%s+(.*)');if not rat then rat,role=f[3]:match('^(LTE)%s+(.*)') end end
   if rat and role then
    local pcc=role=='PCC';local k=pcc and 4 or 6
    if pcc or tonumber(f[4])==2 then
     local b,pci,n=tonumber(f[k]),tonumber(f[k+1]),tonumber(f[k+2])
     if b and pci and n then r.carriers[#r.carriers+1]={role=role,rat=rat,band=b,pci=pci,arfcn=n,frequency_mhz=M.frequency(rat,n)} end
    end
   end
  end
 end
 local mode
 for line in lines(raw.gtcainfo) do
  if trim(line)=='NR' then mode='NR' elseif trim(line)=='LTE' then mode='LTE' end
  local role,body=line:match('(PCC)%s*:%s*(.*)')
  if not role then role,body=line:match('(SCC%d+)%s*:%s*(.*)') end
  if body then
   local f=csv(body);local offset=role=='PCC' and 0 or 2
   if role=='PCC' or tonumber(f[1])==2 then
    local b,rat=enum_band(f[1+offset],mode);local pci=tonumber(f[2+offset]);local arfcn=tonumber(f[3+offset])
    if b and rat and pci and arfcn then
     r.carriers[#r.carriers+1]={role=role,rat=rat,band=b,pci=pci,arfcn=arfcn,frequency_mhz=M.frequency(rat,arfcn)}
    end
   end
  end
 end
 if #r.carriers>0 then
  r.source=raw.edmfapp and 'MediaTek EDMFAPP + ECSQ/CESQ' or 'FG360 GTCAINFO + MediaTek signal';primary=r.carriers[1]
  for key,value in pairs(signals[primary.rat] or {}) do if key~='band' then primary[key]=value end end
  r.ca_status=#r.carriers>1 and 'CA' or '单载波';r.ca_details_available=true
 else
  if primary then r.carriers[1]=primary end
  r.ca_status='辅载波未报告';r.ca_details_available=false
  -- ECAINFO has bandwidth/count information only; do NOT borrow PCI from neighbors.
  for line in lines(raw.cainfo) do local s=line:match('%+ECAINFO:%s*(.*)');if s then
   local f=csv(s);local count=0
   for i=2,#f do if tonumber(f[i]) and tonumber(f[i])>0 then count=count+1 end end
   if count>1 then r.reported_carrier_count=count;r.ca_status='CA（辅载波标识未报告）' end
  end end
 end
 for line in lines(raw.csq) do
  local n=tonumber(line:match('%+CSQ:%s*(%d+)'))
  if n and n<=31 then r.rssi=-113+2*n;r.rssi_approx=true end
 end
 for line in lines(raw.qos) do
  local kind,body=line:match('%+(C5GQOSRDP):%s*(.*)')
  if not kind then kind,body=line:match('%+(CGEQOSRDP):%s*(.*)') end
  if body then local f=csv(body);local q=tonumber(f[2])
   local cid=tonumber(f[1])
   if cid and q and q>=1 and q<=255 and
      ((raw.active_cid and cid==tonumber(raw.active_cid)) or (not raw.active_cid and q~=5)) then
    if kind=='C5GQOSRDP' then r.fiveqi=r.fiveqi or q else r.qci=r.qci or q end
    if not r.qos or (not r.qos.ambr_dl_mbps and tonumber(f[7])) then
    r.qos={kind=kind=='C5GQOSRDP' and '5QI' or 'QCI',class=q,cid=tonumber(f[1]),ambr_dl_mbps=tonumber(f[7]) and tonumber(f[7])/1000,ambr_ul_mbps=tonumber(f[8]) and tonumber(f[8])/1000}
    end
   end
  end
 end
 r.primary=nil;if primary then r.primary={};for k,v in pairs(primary) do r.primary[k]=v end end
 if primary then
  local bs,ps={},{}
  for _,c in ipairs(r.carriers) do bs[#bs+1]=tostring(c.band or '?');ps[#ps+1]=tostring(c.pci or '?') end
  r.band_pci=table.concat(bs,'+')..'（'..table.concat(ps,'+')..'）'
  r.frequency_mhz=primary.frequency_mhz;r.rsrp=primary.rsrp;r.rsrq=primary.rsrq;r.sinr=primary.sinr;r.sinr_approx=primary.sinr_approx
 end
 return r
end
function M.cpu()
 local s=read('/proc/cpuinfo');local count=0;for _ in s:gmatch('processor%s*:') do count=count+1 end
 local model='MediaTek MT6890'
 if s:match('CPU part%s*:%s*0xd05') then model=model..' / Cortex-A55' end
 if count>0 then model=model..' ×'..count end
 local result={model=model,display_hostname='CAT Q10',device_model='COMPAL CAT Q10'}
 local khz=tonumber(read('/sys/module/q10_rate/parameters/active_khz'))
 if khz and khz>0 then result.current_mhz=khz/1000 end
 local state=trim(read('/tmp/q10/dvfs-status'))
 local pol='/sys/devices/system/cpu/cpufreq/policy0/'
 local pm='/sys/module/q10_dvfs/parameters/'
 local err=tonumber(read(pm..'error'))
 if err and err~=0 then
  state='failed'
  result.dvfs_error=err
 elseif trim(read(pol..'scaling_driver'))=='q10-mcupm' and trim(read(pm..'ready'))=='Y' then
  state='active'
  result.governor=trim(read(pol..'scaling_governor'))
  result.minimum_khz=tonumber(read(pol..'scaling_min_freq'))
  result.maximum_khz=tonumber(read(pol..'scaling_max_freq'))
  result.confirmed=tonumber(read(pm..'confirmed'))
 elseif state=='running' or state=='ready' then state='failed' end
 result.dvfs=state~='' and state or 'waiting'
 local good,fs=pcall(require,'nixio.fs')
 if good then local iter=fs.dir('/sys/class/thermal')
  if iter then for n in iter do local base='/sys/class/thermal/'..n..'/'
   if read(base..'type'):match('cpu_little0') then local t=tonumber(read(base..'temp'));if t and t>=-40000 and t<=150000 then result.temperature_c=t/1000 end end
  end end
 end
 return result
end
local function fastcharge(r)
 if not r.vbus_uv then return '等待有效采样' end
 if r.vbus_uv<4000000 then return '未检测到外部供电' end
 if r.board_verified==1 then return '单板 9 V 输入 · 已实测' end
 if r.board_mode==1 then return '无电池 · 单板供电' end
 if r.fastcharging then return '9 V 快充 · 已实测' end
 if r.vbus_uv>=8100000 and r.vbus_uv<=9900000 then return '已测得 9 V 输入 · 快充尚未确认' end
 if r.ref_fault==1 then return '供电检测异常，请拔线后检查' end
 if r.fast_pending==1 then return '正在确认充电口和输入电压' end
 if r.bypass==1 or r.verifying==1 then return '充电策略暂停' end
 if r.status==4 then return '电池已充满' end
 if r.adc_error~=0 then return '电源采样无效' end
 if r.source_type==2 or r.source_type==5 then return '已识别 USB 数据口，保持 5 V' end
 if r.source_type==3 then return '非标准 USB 口 · 等待协商或保持 5 V' end
 if r.battery_charging_confirmed~=1 then return r.ref_active==1 and '参考版 5 V 供电 · 未确认电池充电' or '未确认电池充电，保持普通供电' end
 if not r.ntc_mc or r.ntc_mc<10000 or r.ntc_mc>40000 or not r.charger_junction_decic or r.charger_junction_decic<0 or r.charger_junction_decic>700 then return '温度未满足快充条件' end
 if r.vbat_uv<3300000 or r.vbat_uv>4250000 then return '电池电压未满足快充条件' end
 local log=trim(read('/tmp/q10/charge-state'))
 if log:find('disabled or changing role',1,true) then return '正在切换 USB 角色或快充已关闭' end
 if log:find('retry budget',1,true) then return '未确认 9 V，保持普通充电' end
 if log:find('skip attached',1,true) then return 'USB 数据接口忙' end
 return r.ref_active==1 and '参考版 5 V 供电 · 等待快充' or '等待专用充电口确认'
end
function M.power()
 local fs=require('nixio.fs');local r={available=false};local it=fs.glob('/sys/bus/i2c/devices/*/q10_power/telemetry')
 if it then for p in it do local s=read(p);for k,v in s:gmatch('([%w_]+)=([%-]?%d+)') do r[k]=tonumber(v) end end end
 if r.vbat_uv and r.vbat_uv>2500000 and r.vbat_uv<5000000 then
  r.available=true;r.voltage_v=r.vbat_uv/1000000;r.charging=r.status==1
  local curve={{4200,100},{4110,90},{4030,80},{3960,70},{3910,60},{3860,50},{3810,40},{3760,30},{3710,20},{3660,10},{3600,5},{3480,2},{3300,0}}
  local mv=(r.estimated_uv or r.vbat_uv)/1000;r.percent=mv>=4200 and 100 or 0
  for i=2,#curve do local a,b=curve[i-1],curve[i];if mv<=a[1] and mv>=b[1] then r.percent=math.floor(b[2]+(mv-b[1])*(a[2]-b[2])/(a[1]-b[1])+0.5);break end end
  r.percent_estimated=true; if r.gauge_soc and r.gauge_soc>=0 and r.gauge_soc<=100 then r.percent=r.gauge_soc;r.percent_estimated=false end
  if r.charging then r.battery_current_a=r.ibat_ua/1000000;r.battery_power_w=r.voltage_v*r.battery_current_a;r.input_voltage_v=r.vbus_uv/1000000;r.input_current_a=r.ibus_ua/1000000;r.input_power_w=r.input_voltage_v*r.input_current_a end
 end
 local zones=fs.dir('/sys/class/thermal');if zones then for n in zones do local base='/sys/class/thermal/'..n..'/'
  if read(base..'type'):match('^battery_temp') then local t=tonumber(read(base..'temp'));if t and t>=-10000 and t<=80000 then r.temperature_c=t/1000 end end
 end end
 if r.ntc_mc and r.ntc_mc>=-25000 and r.ntc_mc<=65000 then r.temperature_c=r.ntc_mc/1000 end
 if not r.temperature_c then r.temperature_note=r.ts_bat_raw and 'NTC 读数超出标定范围或采样失败' or '等待电池 NTC 采样' end
 r.fastcharging=r.available and r.charging and r.fast_verified==1 and r.battery_charging_confirmed==1 and r.adc_error==0 and r.bypass==0 and r.vbus_uv>=8100000 and r.vbus_uv<=9900000
 r.charge_trace=trim(read('/sys/bus/i2c/devices/4-005b/q10_power/port'))
 r.fastcharge_note=fastcharge(r)
 return r
end
function M.collect()
 if not read('/sys/kernel/ccci/boot'):match('md1:4') then return {ready=false,note='等待基带就绪',sampled_at=os.time()} end
 local raw={};local function query(key,command)
  local f=io.popen("Q10_MIPC_TIMEOUT=3 /usr/sbin/q10-cell-cli --at_cmd '"..command.."' 2>/dev/null")
  raw[key]=f and f:read('*a') or '';if f then f:close() end
 end
 query('cops','AT+COPS?');query('ecsq','AT+ECSQ');query('ecell','AT+ECELL');query('cesq','AT+CESQ');query('csq','AT+CSQ')
 query('edmfapp','AT+EDMFAPP=6,4')
 local act=tonumber(raw.cops:match('%+COPS:[^\r\n]*,%s*(%d+)%s*\r?\n'))
 local command=act==11 and 'C5GQOSRDP' or 'CGEQOSRDP'
 -- Never treat another PDP context (in particular IMS) as Internet.
 local call=json.parse(read('/tmp/q10/data-call.json')) or {}
 local cid=tonumber(call.cid)
 if cid and cid>=1 and cid<=255 and cid==math.floor(cid) and tonumber(call.result)==0 then
  raw.active_cid=cid
  query('qos','AT+'..command..'='..cid)
  local alternate=command=='C5GQOSRDP' and 'CGEQOSRDP' or 'C5GQOSRDP'
  query('alt','AT+'..alternate..'='..cid)
  raw.qos=raw.qos..'\n'..raw.alt
 end
 if not raw.edmfapp:find('PCC') and read('/tmp/q10/no-gtcainfo')=='' then
  query('gtcainfo','AT+GTCAINFO?')
  if raw.gtcainfo:find('CME ERROR') or raw.gtcainfo:match('\nERROR') then local f=io.open('/tmp/q10/no-gtcainfo','w');if f then f:write('unsupported');f:close() end end
 end
 return M.parse(raw)
end
if arg and arg[1]=='--collect' then print(json.stringify(M.collect()))
elseif arg and arg[1]=='--cpu' then print(json.stringify(M.cpu()))
elseif arg and arg[1]=='--power' then print(json.stringify(M.power()))
elseif arg and arg[1]=='--parse' then print(json.stringify(M.parse(json.parse(read(arg[2])) or {}))) end
return M
