set -eu
cd /tmp/q12-ui
chmod 755 test-history
sed 's|/usr/sbin/q10-history|/tmp/q12-ui/test-history|' q10-history.lua >test.lua
lua - <<'LUA'
local H=dofile('test.lua')
assert(#H.hash('hello')==64)
local q=H.hash('SAMPLE')
local a={{kind='received',number='123',time='2026',text='中文测试\n"&',ref=q}}
H.db('save',a);H.db('save',a)
local x=H.db('list','received').items
assert(#x==1 and x[1].text==a[1].text)
H.db('delete',{kind='received',id=x[1].id})
H.db('save',a)
assert(#H.db('list','received').items==0)
assert(H.add('call','10010','模拟').ok)
assert(H.db('list','call').items[1].number=='10010')
print('SQLITE ARM64 PASS')
LUA
ls -l test.db
