-- All AT responses and the store in this file are simulated.
local path=arg[1]
arg=nil
local slots,deleted,rows,calls,swap,different,fail,readonly,errors
local prefix='000004912143000862211210203000'
local one=prefix..'024F60'
local two=prefix..'02597D'
local head='004004912143000862211210203000080500030902'
local a=head..'014F60'
local b=head..'02597D'
local function setup(messages)
 slots=messages;deleted=0;rows={};calls=0
 swap=false;different=false;fail=false;readonly=false;errors=false
end
local h={}
function h.hash(s) return s end
function h.db(op,data)
 if op=='save' then
  if fail then error('disk full') end
  rows[data[1].ref]=data[1];return {ok=true}
 end
 assert(op=='verify')
 return {ok=not readonly and rows[data.ref].text==data.text}
end
dofile=function(p) assert(p=='/usr/lib/q10/q10-history.lua');return h end
local function modem(cmd)
 assert(cmd:match('^timeout 5 chroot'))
 if cmd:find('ICCID') then
  calls=calls+1
  return '+ICCID: '..(swap and calls>2 and '0000000000000000002' or '0000000000000000001')..'\r\nOK\r\n+CPMS: "SM",1,50\r\nOK\r\n'
 elseif cmd:find('CMGL=4,1') then
  local x='OK\r\n'
  for i,p in ipairs(slots) do x=x..'+CMGL: '..i..',0,,18\r\n'..p..'\r\n' end
  return x..'OK\r\n'
 elseif cmd:find('CMGR=') then
  local id=tonumber(cmd:match('CMGR=(%d+)'))
  return 'OK\r\n+CMGR: 1,,18\r\n'..(different==id and two or slots[id])..'\r\nOK\r\n'
 elseif cmd:find('CMGD=') then
  assert(next(rows),'deletion before commit')
  assert(cmd:find('CMGD=%d+,0 '))
  if errors then return 'ERROR\r\n' end
  deleted=deleted+1;return 'OK\r\n'
 else error(cmd) end
end
io.popen=function(cmd)
 local s=modem(cmd)
 return {read=function()return s end,close=function()end}
end
os.remove=function()end
local S=assert(loadfile(path))()
setup({one});local r=S.sync();assert(r.done==1 and deleted==1)
setup({b,a});r=S.sync();assert(r.done==1 and deleted==2);local _,row=next(rows);assert(row.text=='你好')
for _,bad in ipairs({{a},{a,a,b},{'ABCD'},{one:sub(1,-3)},{prefix:gsub('0008','0004')..'020102'}}) do
 setup(bad); r=S.sync();assert(deleted==0 and r.held==1)
end
setup({one});swap=true;assert(S.sync().error and deleted==0)
setup({one});fail=true;assert(S.sync().error and deleted==0)
setup({one});readonly=true;assert(S.sync().error and deleted==0)
setup({a,b});different=2;assert(S.sync().error and deleted==0)
setup({one});errors=true;assert(S.sync().error and deleted==0)
assert(S.encode('10086','好'):match('^00010005810180F6'))
assert(S.encode('13800000000','你好'):match('4F60597D$'))
print('PASS PDU, ordered assembly, truncation, duplicate, missing part, changed slot, SIM swap, DB failure and delete failure')
