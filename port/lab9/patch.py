from pathlib import Path
import sys,hashlib,json
r=Path(sys.argv[1])
src=Path(__file__).parent
def edit(path,a,b):
 p=r/path
 s=p.read_text()
 assert s.count(a)==1,(path,a)
 p.write_text(s.replace(a,b))
edit('lib/q10/SHA256SUMS','6016a005672d08f655644adb51d5cfab49f584e37a46a9ec7a3f0aa8b8c0fcfb  mtu3.ko',hashlib.sha256((r/'lib/q10/mtu3.ko').read_bytes()).hexdigest()+'  mtu3.ko')
edit('usr/libexec/rpcd/q10','system_lab Lab8','system_lab Lab9')
lua='usr/lib/q10/q10-radio.lua'
edit(lua,'function M.power()',(src/'charge.lua').read_text()+'function M.power()')
edit(lua,' return r\nend\nfunction M.collect()', ' r.fastcharge_note=fastcharge(r)\n return r\nend\nfunction M.collect()')
v='www/luci-static/resources/view/'
edit(v+'status/include/16_q10_battery.js'," row('充电策略',"," row('快充状态',r.fastcharge_note||'等待检测');\n row('充电策略',")
edit(v+'q10/power.js',"   live.textContent=a.join", "   if(r.fastcharge_note)a.push('快充状态　'+r.fastcharge_note);\n   live.textContent=a.join")
edit(v+'q10/power.js',"未识别为专用充电口，请检查线材并重新插入。","等待确认专用充电口。")
edit(v+'q10/about.js','P20-Lab8','P20-Lab9')
edit(v+'q10/about.js',"q.panel('本版更新',", """q.panel('本版更新',[E('div',{},'确认拔线和外部供电消失后，清理 USB 网卡残留连接。重新接入充电器后复检充电口。电池和充电策略页显示快充状态及等待原因。')]),
  q.panel('Lab8 更新',""")
edit(v+'q10/overview.js','Q10-USB-R5-','Q10-USB-Lab9-')
