from pathlib import Path
import hashlib,sys,re
root=Path(sys.argv[1])
def edit(path,a,b):
 p=root/path
 s=p.read_text()
 assert s.count(a)==1,(path,a)
 p.write_text(s.replace(a,b))
edit('usr/libexec/rpcd/q10','system_lab Lab9','system_lab Lab10')
edit('etc/init.d/q10-services',' procd_open_instance simwatch',''' procd_open_instance coremark
 procd_set_param command /usr/sbin/q10-bench auto
 procd_close_instance
 procd_open_instance simwatch''')
v=Path('www/luci-static/resources/view')
p=root/v/'status/include/10_system.js'
s=p.read_text()
s=s.replace("var startBench=rpc.declare({object:'q10',method:'bench_run',expect:{}});",'')
s=s[:s.index('var bench=data[6]')]+s[s.index("var table=E('table'"):]
s=s.replace('var fields=[',"""const result=data[6]||{};
const score=result.state==='done' && result.threads===4 && Number.isFinite(result.score) && result.score>0
 ? Math.round(result.score) : result.state==='failed'?'测试失败':result.state==='running'?'测试中':result.state==='pending'?'待测':'—';
const model=(cpu.model||'MediaTek MT6890')+' （cpumark：'+score+'）';
var fields=[""").replace("'处理器型号',cpu.model||'MediaTek MT6890',","'处理器型号',model,")
assert "'处理器型号',model," in s and 'bench_run' not in s and '开始测试' not in s and 'cpumark：' in s
p.write_text(s)
edit(v/'q10/about.js','P20-Lab9','P20-Lab10')
edit(v/'q10/about.js',"q.panel('本版更新',","""q.panel('本版更新',[E('div',{},'开机后自动进行四线程 CoreMark 测试，分数在处理器型号后显示。LuCI 按固件版本和资源内容更新缓存。')]),
  q.panel('Lab9 更新',""")
edit(v/'q10/overview.js','Q10-USB-Lab9-','Q10-USB-Lab10-')
