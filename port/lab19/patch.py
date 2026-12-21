from pathlib import Path
import json,sys,shutil
r=Path(sys.argv[1])
src=Path(__file__).resolve().parent
def edit(path,key,val):
 f=r/path
 s=f.read_text()
 assert s.count(key)==1,(path,key)
 f.write_text(s.replace(key,val))
v=Path('www/luci-static/resources/view/q10')
for name,f in [('ppe.js',v/'ppe.js'),('ppe.lua','usr/lib/q10/q10-ppe.lua'),('ppe-control','usr/libexec/q10-ppe-control')]:
 assert not (r/f).exists()
 shutil.copyfile(src/name,r/f)
 (r/f).chmod(0o755 if name=='ppe-control' else 0o644)
edit(v/'about.js','P20-Lab18','P20-Lab19')
edit(v/'about.js','四核自动调频，','新增系统 → PPE 诊断，可分开验证 USB 和 Wi-Fi 的 IPv4 下行回包。实验绑定默认关闭。四核自动调频，')
rpc='usr/libexec/rpcd/q10'
for f in (rpc,'usr/sbin/q10-ports'): edit(f,'system_lab Lab18','system_lab Lab19')
edit(rpc,'"traffic":{}','"ppe_sample":{},"ppe_start":{},"ppe_pause":{},"traffic":{}')
edit(rpc,' traffic) exec',""" ppe_sample) exec lua /usr/lib/q10/q10-ppe.lua;;
 ppe_start) exec /usr/libexec/q10-ppe-control start;;
 ppe_pause) exec /usr/libexec/q10-ppe-control pause;;
 traffic) exec""")
assert json.loads((r/rpc).read_text().split("list) echo '")[1].split("'")[0])['ppe_start']=={}
f=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
acl=json.loads(f.read_text())
acl['luci-app-q10']['read']['ubus']['q10'].append('ppe_sample')
acl['luci-app-q10']['write']['ubus']['q10']+=['ppe_start','ppe_pause']
f.write_text(json.dumps(acl,ensure_ascii=False,indent=2))
f=r/'usr/share/luci/menu.d/luci-app-q10-ppe.json'
f.write_text(json.dumps({'admin/system/q10-ppe':dict(title='PPE 诊断',order=46,depends={'acl':['luci-app-q10']},action={'type':'view','path':'q10/ppe'})},ensure_ascii=False,indent=2))
f=v/'flow.js'
edit(f,"const summary=E('p')","const shortcut=E('a',{href:L.url('admin/system/q10-ppe')},['打开 PPE 诊断与限时测试 →']);\n const summary=E('p')")
edit(f,'[await m.render(),','[shortcut,await m.render(),')
edit(f,next(x for x in (r/f).read_text().splitlines() if "ppe.textContent='MTK PPE" in x)," ppe.textContent='这里统计 fw4 流量卸载。Lab19 的基带 PPE 绑定与硬件回包请查看「PPE 诊断」。';")
