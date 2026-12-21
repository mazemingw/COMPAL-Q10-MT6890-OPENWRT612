-- One serialized AT transaction. Do not log the PLMN, cell identity or dialled number.
local M={}
function M.parse(text)
 local function reg(name)
  local s=text:match('%+'..name..':%s*%d+%s*,%s*(%d+)')
  return tonumber(s)
 end
 local line=text:match('%+COPS:%s*([^\r\n]+)') or ''
 local act=tonumber((line:match('^%d+,%s*%d+,%s*"[^"]*",%s*(%d+)')))
 return {act=act,nr=reg('C5GREG'),eps=reg('CEREG'),ims=reg('CIREG')}
end
return M
