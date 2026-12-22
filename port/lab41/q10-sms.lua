local json=require('luci.jsonc')
local fs=require('nixio.fs')
local S={}
local function quote(s)return "'"..s:gsub("'","'\\''").."'" end
local function run(s)local f=assert(io.popen(s..' 2>&1'));local out=f:read('*a');f:close();return out end
local function utf(cp)
 if cp<128 then return string.char(cp) elseif cp<2048 then return string.char(192+math.floor(cp/64),128+cp%64)
 elseif cp<65536 then return string.char(224+math.floor(cp/4096),128+math.floor(cp/64)%64,128+cp%64)
 else return string.char(240+math.floor(cp/262144),128+math.floor(cp/4096)%64,128+math.floor(cp/64)%64,128+cp%64) end
end
local gsm={};do local text='@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\27ÆæßÉ !"#¤%&\'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà'
 local i=0;for c in text:gmatch('[%z\1-\127\194-\244][\128-\191]*') do gsm[i]=c;i=i+1 end
end
local ext={[10]='\f',[20]='^',[40]='{',[41]='}',[47]='\\',[60]='[',[61]='~',[62]=']',[64]='|',[101]='€'}
local function gsm7(bytes,count,bit)
 local out,escape={},false;bit=bit or 0
 for i=0,count-1 do local k=bit+i*7;local p=math.floor(k/8)+1;local shift=k%8
  local v=math.floor(((bytes[p] or 0)+(bytes[p+1] or 0)*256)/2^shift)%128
  if escape then out[#out+1]=ext[v] or '�';escape=false elseif v==27 then escape=true else out[#out+1]=gsm[v] or '�' end
 end;return table.concat(out)
end
local function ucs(bytes,first)
 local out={};local i=first
 while i<#bytes do local cp=bytes[i]*256+bytes[i+1];i=i+2
  if cp>=0xd800 and cp<=0xdbff and i<#bytes then local low=bytes[i]*256+bytes[i+1];if low>=0xdc00 and low<=0xdfff then cp=0x10000+(cp-0xd800)*1024+low-0xdc00;i=i+2 end end
  out[#out+1]=(cp>=0xd800 and cp<=0xdfff) and '�' or utf(cp)
 end;return table.concat(out)
end
local function bcd(v)return (v%16)*10+math.floor(v/16) end
function S.decode(hex)
 assert(type(hex)=='string' and #hex%2==0 and hex:match('^%x+$'),'无效 PDU')
 local b={};for h in hex:gmatch('%x%x') do b[#b+1]=tonumber(h,16) end
 local p=2+b[1];local fo=assert(b[p]);p=p+1;local kind=fo%4
 assert(kind==0 or kind==1,'状态报告/不支持的 PDU 类型')
 if kind==1 then p=p+1 end
 local count,toa=b[p],b[p+1];p=p+2;assert(count and count<=30,'地址长度异常')
 local address={};local size=math.ceil(count/2)
 for i=0,size-1 do address[#address+1]=string.format('%X%X',b[p+i]%16,math.floor(b[p+i]/16)) end
 local number=table.concat(address):sub(1,count)
 if math.floor(toa/16)%8==5 then local a={};for i=0,size-1 do a[#a+1]=b[p+i] end;number=gsm7(a,math.floor(count*4/7)) elseif math.floor(toa/16)%8==1 then number='+'..number end
 p=p+size;local dcs=assert(b[p+1]);p=p+2
 local stamp=''
 if kind==0 then assert(b[p+6],'时间字段截断');stamp=string.format('20%02d-%02d-%02d %02d:%02d:%02d',bcd(b[p]),bcd(b[p+1]),bcd(b[p+2]),bcd(b[p+3]),bcd(b[p+4]),bcd(b[p+5]));p=p+7
 else local vp=math.floor(fo/8)%4;p=p+(vp==2 and 1 or ((vp==1 or vp==3) and 7 or 0)) end
 local udl=assert(b[p]);p=p+1;local data={};for i=p,#b do data[#data+1]=b[i] end
 local header=0;local part;local supported=(#data<=140 and (dcs~=8 or udl<=140))
 if math.floor(fo/64)%2==1 then header=(data[1] or 0)+1;assert(header<=#data,'UDH 截断');local k=2
  while k<header do local id,len=data[k],data[k+1];assert(len and k+1+len<=header,'UDH 长度异常')
   if part then supported=false end
   if id==0 and len==3 then part={ref=data[k+2],total=data[k+3],seq=data[k+4]}
   elseif id==8 and len==4 then part={ref=data[k+2]*256+data[k+3],total=data[k+4],seq=data[k+5]} else supported=false end;k=k+2+len
  end
  if k~=header+1 or not part then supported=false end
 end
 local coding=math.floor(dcs/4)%4;if dcs>=0xe0 and dcs<0xf0 then coding=2 elseif dcs>=0xc0 and dcs<0xe0 then coding=0 end
 local body
 if coding==2 then assert(udl==#data and udl>=header and (udl-header)%2==0,'短信数据截断');body=ucs(data,header+1)
 elseif coding==0 then local skip=math.ceil(header*8/7);assert(udl>=skip and math.ceil(udl*7/8)==#data,'短信长度异常');body=gsm7(data,udl-skip,skip*7)
 else body='[二进制短信] '..hex:sub(p*2-1) end
 supported=supported and (dcs==0 or dcs==8 or (dcs>=16 and dcs<=27 and (coding==0 or coding==2))) and #number>0 and #body>0 and not body:find('�',1,true) and not body:find('%z')
 return {safe=supported,dcs=dcs,number=number,text=body,time=stamp,direction=kind==0 and 'received' or 'sent',part=part}
end
-- Accept a plain 11-digit mainland mobile number and add +86 automatically,
-- so the UI never has to force the country prefix on the user.
local function normalize(number)
 number=tostring(number or ''):gsub('[%s%-%(%)]','')
 if number:match('^%+[1-9]%d+$') and #number>=5 and #number<=16 then return number end
 if #number>=3 and #number<=9 and number:match('^%d+$') then return number end
 if #number==13 and number:match('^861[3-9]'..string.rep('%d',9)) then return '+'..number end
 if #number==11 and number:match('^1[3-9]'..string.rep('%d',9)) then return '+86'..number end
 if #number>=10 and #number<=12 and number:match('^0[1-9]%d+$') then return '+86'..number end
 error('号码格式无效：可用 11 位手机号、带 +86 的号码，或 0 开头的固话')
end
function S.encode(number,text)
 number=normalize(number)
 assert(type(text)=='string' and #text>0 and #text<=210,'短信内容为空或过长')
 local out={};local i=1
 while i<=#text do local a=text:byte(i);local cp
  if a<128 then cp=a;i=i+1
  elseif a>=194 and a<=239 then local n=a<224 and 2 or 3;local b,c=text:byte(i+1,i+2);assert(b and b>=128 and b<=191,'无效 UTF-8')
   if n==2 then cp=(a-192)*64+b-128 else assert(c and c>=128 and c<=191,'无效 UTF-8');cp=(a-224)*4096+(b-128)*64+c-128;assert(cp>=2048,'无效 UTF-8') end;i=i+n
  else error('暂支持最多 70 个 UCS2 字符，不支持表情符号') end
  assert(cp<0xd800 or cp>0xdfff,'无效 Unicode');out[#out+1]=string.format('%04X',cp)
 end
 assert(#out<=70,'单条短信最多 70 个字符')
 local international=number:sub(1,1)=='+'
 local digits=international and number:sub(2) or number;local padded=digits..(#digits%2==1 and 'F' or '');local addr=padded:gsub('(..)',function(v)return v:sub(2,2)..v:sub(1,1) end)
 return string.format('000100%02X%02X',#digits,international and 0x91 or 0x81)..addr..string.format('0008%02X',#out*2)..table.concat(out)
end
local H=dofile('/usr/lib/q10/q10-history.lua')
-- Only the write-authorized sync RPC holds BOTH the inbox and modem locks.
-- The vendor client is run directly here to avoid recursively taking mipc.lock.
local function at(cmd)
 local raw=run('timeout 5 chroot /tmp/q10-cell/root /usr/bin/mipc_wan_cli '..cmd)
 local _,expected=cmd:gsub('%-%-at_cmd','')
 local _,confirmed=raw:gsub('%f[%a]OK%f[%A]','')
 assert(not raw:find('ERROR',1,true) and confirmed==expected,'SIM 通信未确认')
 return raw
end
local function sim()
 local raw=at('--at_cmd AT+ICCID --at_cmd AT+CPMS?')
 local card=raw:match('%+ICCID:%s*"?(%d+)')
 assert(card and #card>=18 and raw:match('%+CPMS:%s*"SM"'),'未确认 SIM 存储区')
 return H.hash(card)
end
local function check(key,m)
 assert(sim()==key,'SIM 已更换')
 local raw=at('--at_cmd AT+CMGF=0 --at_cmd AT+CMGR='..m.id..',1')
 local status,hex=raw:match('%+CMGR:%s*(%d+),[^\n]*\r?\n%s*(%x+)')
 assert((status=='0' or status=='1') and hex and hex:upper()==m.pdu,'原件变化，停止清理')
end
local function transfer(key,g)
 assert(not g.bad and #g.parts==g.total,'短信分段不全')
 local body,hashes={},{}
 for n=1,g.total do
  local m=assert(g.parts[n])
  assert(m.safe and m.status<=1 and m.direction=='received')
  hashes[n]=H.hash(key..':'..m.id..':'..m.pdu)
  body[n]=m.text
 end
 local row={number=g.parts[1].number,time=g.parts[1].time,text=table.concat(body),kind='received',ref=H.hash(table.concat(hashes,','))}
 assert(H.db('save',{row}).ok)
 assert(H.db('verify',row).ok)
 -- Check the entire set before touching the first slot, then re-read each slot.
 if g.total>1 then for _,m in ipairs(g.parts) do check(key,m) end end
 for _,m in ipairs(g.parts) do
  check(key,m)
  at('--at_cmd AT+CMGD='..m.id..',0')
 end
end
local function migrate()
 local path='/etc/q10/sms-sent.json'
 local old=io.open(path)
 if not old then return end
 local data=old:read('*a');old:close()
 local rows=json.parse(data)
 assert(type(rows)=='table','旧记录读取失败')
 for i,m in ipairs(rows) do m.kind='sent';m.ref='old'..H.hash(i..(m.time or '')..(m.text or '')) end
 if #rows>0 then assert(H.db('save',rows).ok) end
 os.rename(path,path..'.migrated')
end
function S.sync()
 migrate()
 local key=sim()
 local raw=at('--at_cmd AT+CMGF=0 --at_cmd AT+CMGL=4,1')
 local groups,order,seen={},{},{}
 local held,done,more=0,0,false
 local matched=0
 for index,status,hex in raw:gmatch('%+CMGL:%s*(%d+),%s*(%d+),[^\n]*\r?\n%s*([%x]+)') do
  matched=matched+1
  local id=tonumber(index)
  assert(id>=0 and id<=65535 and not seen[id],'SIM 索引异常')
  seen[id]=true
  local ok,m=pcall(S.decode,hex)
  if not ok then held=held+1
  elseif m.direction=='received' then
   local part=m.part or {total=1,seq=1}
   local k=m.part and table.concat({m.number,m.dcs,part.ref,part.total},':') or 'slot'..id
   if not groups[k] then
    groups[k]={total=part.total,parts={}}
    order[#order+1]=groups[k]
   end
   local g=groups[k]
   if part.total>20 or part.total<1 or part.seq<1 or part.seq>part.total or g.parts[part.seq] or not m.safe or tonumber(status)>1 then
    g.bad=true
   else
    m.id=id;m.status=tonumber(status);m.pdu=hex:upper()
    g.parts[part.seq]=m
   end
  end
 end
 local _,headers=raw:gsub('%+CMGL:','')
 assert(matched==headers and sim()==key,'SIM 列表不完整或卡已更换')
 local budget=6
 for _,g in ipairs(order) do
  local complete=not g.bad and #g.parts==g.total
  if complete then for n=1,g.total do if not g.parts[n] then complete=false end end end
  if not complete then held=held+1
  elseif budget<=0 then more=true
  else
   budget=budget-g.total
   local ok=pcall(transfer,key,g)
   if ok then done=done+1
   else
    os.remove('/tmp/q10/phone.json')
    return {done=done,held=held+1,error='同步已停止，请检查 SIM、存储空间和本地记录。未确认归档的原件不会删除。'}
   end
  end
 end
 os.remove('/tmp/q10/phone.json')
 return {ok=true,done=done,held=held,more=more}
end
function S.page(a)
 local before=a.before or 0
 assert(type(before)=='number' and before>=0 and before==math.floor(before))
 return H.db('page',{before=before})
end
function S.send(a)
 local number=normalize(a.number)
 local pdu=S.encode(number,a.text)
 local raw=run('flock -w 10 /var/lock/q10-mipc.lock timeout 40 chroot /tmp/q10-cell/root /bin/sh -c '..quote('exec -a /usr/bin/mipc_wan_cli /usr/libexec/q10/sms --send-pdu '..pdu))
 local code=raw:match('SMS_RESULT=(%d+)');assert(code=='0','短信未确认发送成功，请勿立即重复发送：'..raw:sub(1,180))
 local saved=pcall(H.add,'sent',number,a.text)
 return {ok=true,message=saved and '已提交至模组' or '已提交，未能保存历史记录，请勿重发',reference=tonumber(raw:match('MR=(%d+)'))}
end
if arg and arg[1] then
 local method=arg[1];local ok,result=pcall(function()if method=='page' then return S.page(json.parse(io.read('*a')) or {}) elseif method=='sync' then return S.sync() elseif method=='send' then return S.send(json.parse(io.read('*a')) or {}) else error('未知操作') end end)
 print(json.stringify(ok and result or {error=tostring(result)}))
end
return S
