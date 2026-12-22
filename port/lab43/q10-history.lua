local n=require('nixio')
local json=require('luci.jsonc')
local M={}
local function pipe(program,opt,data)
 local i,w=n.pipe();local r,o=n.pipe()
 local pid=assert(n.fork())
 if pid==0 then
  w:close();r:close()
  n.dup(i,n.stdin);n.dup(o,n.stdout);i:close();o:close()
  if opt then n.exec(program,opt) else n.exec(program) end
  os.exit(127)
 end
 i:close();o:close()
 local pos=1
 while pos<=#data do
  local len=w:write(data:sub(pos,pos+4095))
  if not len or len<=0 then break end
  pos=pos+len
 end
 w:close()
 local out={}
 while true do local chunk=r:read(4096);if not chunk or #chunk==0 then break end;out[#out+1]=chunk end
 r:close();n.waitpid(pid)
 assert(pos>#data,"写入本机历史记录失败")
 return table.concat(out)
end
function M.hash(data)
 local h=pipe('/bin/busybox','sha256sum',data):match('^(%x+)')
 assert(h and #h==64,'无法校验短信')
 return h
end
function M.db(op,a)
 local result=pipe('/usr/sbin/q10-history',op,type(a)=='string' and a or json.stringify(a))
 local obj=json.parse(result) or {}
 if obj.error or (not obj.ok and not obj.items) then error(obj.error or '本机历史记录不可用') end
 return obj
end
function M.add(kind,number,text)
 return M.db('save',{{kind=kind,number=number,text=text,time=os.date('%Y-%m-%d %H:%M:%S')}})
end
if arg and arg[1]=='records' then
 local ok,result=pcall(function()
  local a=json.parse(io.read('*a')) or {}
  assert(a.kind=='call' or a.kind=='received' or a.kind=='sent','无效分类')
  if a.op=='delete' or (a.kind~='call' and (a.op=='restore' or a.op=='purge')) then
   assert(type(a.id)=='number' and a.id>0 and a.id==math.floor(a.id),'无效记录')
   return M.db(a.op,a)
  end
  assert(a.op=='list','无效操作')
  return M.db('list',a.kind)
 end)
 print(json.stringify(ok and result or {error=tostring(result)}))
end
return M
