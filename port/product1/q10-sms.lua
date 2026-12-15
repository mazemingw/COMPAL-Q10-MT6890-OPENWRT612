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
 local header=0;local part
 if math.floor(fo/64)%2==1 then header=(data[1] or 0)+1;assert(header<=#data,'UDH 截断');local k=2
  while k<header do local id,len=data[k],data[k+1];assert(len and k+1+len<=header,'UDH 长度异常')
   if id==0 and len==3 then part={ref=data[k+2],total=data[k+3],seq=data[k+4]}
   elseif id==8 and len==4 then part={ref=data[k+2]*256+data[k+3],total=data[k+4],seq=data[k+5]} end;k=k+2+len
  end
 end
 local coding=math.floor(dcs/4)%4;if dcs>=0xe0 and dcs<0xf0 then coding=2 elseif dcs>=0xc0 and dcs<0xe0 then coding=0 end
 local body
 if coding==2 then assert(udl<=#data,'短信数据截断');body=ucs(data,header+1)
 elseif coding==0 then local skip=math.ceil(header*8/7);assert(udl>=skip,'短信长度异常');body=gsm7(data,udl-skip,skip*7)
 else body='[二进制短信] '..hex:sub(p*2-1) end
 return {number=number,text=body,time=stamp,direction=kind==0 and 'received' or 'sent',part=part}
end
-- Accept a plain 11-digit mainland mobile number and add +86 automatically,
-- so the UI never has to force the country prefix on the user.
local function normalize(number)
 number=tostring(number or ''):gsub('[%s%-%(%)]','')
 if number:match('^%+[1-9]%d+$') and #number>=5 and #number<=16 then return number end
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
 local digits=number:sub(2);local padded=digits..(#digits%2==1 and 'F' or '');local addr=padded:gsub('(..)',function(v)return v:sub(2,2)..v:sub(1,1) end)
 return string.format('000100%02X91',#digits)..addr..string.format('0008%02X',#out*2)..table.concat(out)
end
local H=dofile('/usr/lib/q10/q10-history.lua')
local function sim()
 local raw=run('/usr/sbin/q10-cell-cli --at_cmd AT+ICCID --at_cmd AT+CPMS?')
 local card=raw:match('%+ICCID:%s*"?(%d+)')
 if not card or #card<18 or not raw:match('%+CPMS:%s*"SM"') then return end
 return H.hash(card)
end
function S.remove(a)
 local key=sim()
 assert(key and type(a.proofs)=='string' and #a.proofs<1800,'无法核实当前 SIM')
 local parts=json.parse(a.proofs)
 assert(type(parts)=='table' and #parts>=1 and #parts<=20,'无效短信分段')
 local seen={}
 local function match(m)
  assert(type(m.id)=='number' and m.id>=0 and m.id<=65535 and m.id==math.floor(m.id),'无效索引')
  local raw=run('/usr/sbin/q10-cell-cli --at_cmd AT+CMGF=0 --at_cmd AT+CMGR='..m.id..',1')
  local hex=raw:match('%+CMGR:[^\n]*\r?\n%s*(%x+)')
  assert(hex and H.hash(key..':'..m.id..':'..hex:upper())==m.hash,'卡或短信已变化，请刷新后重试')
 end
 for _,m in ipairs(parts) do
  match(m);assert(not seen[m.id],'重复分段');seen[m.id]=true
 end
 for _,m in ipairs(parts) do
  assert(sim()==key,'SIM 已更换，已停止')
  match(m)
  local out=run('/usr/sbin/q10-cell-cli --at_cmd AT+CMGD='..m.id..',0')
  assert(out:match('OK') and not out:match('ERROR'),'删除未完全确认，请刷新收件箱')
 end
 os.remove('/tmp/q10/phone.json')
 return {ok=true}
end
function S.inbox()
 local key=sim()
 local raw=key and run("/usr/sbin/q10-cell-cli --at_cmd AT+CMGF=0 --at_cmd AT+CMGL=4") or ''
 local ready=key and not raw:find('ERROR') and raw:find('OK')
 if not ready then raw='' end
 local messages,groups={},{}
 for index,status,hex in raw:gmatch('%+CMGL:%s*(%d+),%s*(%d+),[^\n]*\r?\n%s*([%x]+)') do
  local ok,m=pcall(S.decode,hex)
  if ok then m.id=tonumber(index);m.status=tonumber(status)
   local proof={id=m.id,hash=H.hash(key..':'..m.id..':'..hex:upper())}
   m.proofs={proof}
   if m.part and m.part.total>1 and m.part.total<=20 then local key=m.number..':'..m.part.ref..':'..m.part.total
    local g=groups[key];if not g then g=m;g.fragments={};g.ids={};g.proofs={};groups[key]=g;messages[#messages+1]=g end
    g.proofs[#g.proofs+1]=proof
    g.fragments[m.part.seq]=m.text;g.ids[#g.ids+1]=m.id
   else messages[#messages+1]=m end
  else messages[#messages+1]={id=tonumber(index),number='解析失败',text=tostring(m),time=''} end
 end
 for _,g in pairs(groups) do local parts={};g.complete=true;for n=1,g.part.total do parts[n]=g.fragments[n] or '[缺少分段]';if not g.fragments[n] then g.complete=false end end;g.text=table.concat(parts);g.fragments=nil end
 table.sort(messages,function(a,b)return (a.id or 0)>(b.id or 0) end)
 local rows={}
 for i=#messages,1,-1 do
  local m=messages[i]
  if m.direction=='received' and m.complete~=false then
   local digests={};for _,proof in ipairs(m.proofs) do digests[#digests+1]=proof.hash end
   rows[#rows+1]={number=m.number,time=m.time,text=m.text,kind='received',ref=H.hash(table.concat(digests,','))}
  end
 end
 local old='/etc/q10/sms-sent.json'
 local f=io.open(old);local olddata
 if f then
  olddata=json.parse(f:read('*a'));f:close()
  if type(olddata)=='table' then
   for i=#olddata,1,-1 do local m=olddata[i];m.kind='sent';m.ref='old'..H.hash(i..(m.time or '')..(m.text or ''));rows[#rows+1]=m end
  end
 end
 if #rows>0 then H.db('save',rows) end
 if type(olddata)=='table' then os.rename(old,old..'.migrated') end
 return {messages=messages,sent=H.db('list','sent').items,archive=H.db('list','received').items,storage='SIM',note=ready and '读取后标为已读。删除卡上短信会保留本机副本。' or 'SIM 收件箱不可用，可查看本机记录。'}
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
 local method=arg[1];local ok,result=pcall(function()if method=='inbox' then return S.inbox() elseif method=='remove' then return S.remove(json.parse(io.read('*a')) or {}) elseif method=='send' then return S.send(json.parse(io.read('*a')) or {}) else error('未知操作') end end)
 print(json.stringify(ok and result or {error=tostring(result)}))
end
return S
