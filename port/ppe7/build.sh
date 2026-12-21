#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/ppe7
base=$(cat out/ppe6/last)
echo "9f97efc90d0bba65febcc349ab09b247ae81ee87bc7ba1f8c0f58646b06c4248  $base/images/Q10-P20-LuCI.ubi" | sha256sum -c -
w=$(mktemp -d "$PWD/out/ppe7/build.XXXXXX")
echo "$w"
dst="$w/images";mkdir "$dst"
r="$w/root"; cp -a "$base/root" "$r"
echo "02edd9b1fcb93776ebabc9309fca2e752dc4730e273f0e66f8330d3305f91add  $r/usr/sbin/q10-charge" | sha256sum -c -
install -m644 "$src/ppe.js" "$r/www/luci-static/resources/view/q10/ppe.js"
install -m644 "$src/ppe.lua" "$r/usr/lib/q10/q10-ppe.lua"
install -m755 "$src/ppe-control" "$r/usr/libexec/q10-ppe-control"
python3 - "$r" <<'PY'
import sys,json
from pathlib import Path
r=Path(sys.argv[1])
f=r/'www/luci-static/resources/view/q10/about.js'
f.write_text(f.read_text().replace('PPE 诊断 6','PPE Lab7').replace('新增 PPE 诊断页','新增 USB 和 Wi-Fi 双路径 PPE 限时测试'))
f=r/'usr/libexec/rpcd/q10'
s=f.read_text().replace('"ppe_sample":{}','"ppe_sample":{},"ppe_start":{},"ppe_pause":{}').replace(' ppe_sample) exec',' ppe_start) exec /usr/libexec/q10-ppe-control start;;\n ppe_pause) exec /usr/libexec/q10-ppe-control pause;;\n ppe_sample) exec')
assert s.count('ppe_start')==s.count('ppe_pause')==2
assert json.loads(s.split("list) echo '")[1].split("'")[0])['ppe_start']=={}
f.write_text(s)
f=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
acl=json.loads(f.read_text())
acl['luci-app-q10']['write']['ubus']['q10']+=['ppe_start','ppe_pause']
f.write_text(json.dumps(acl,ensure_ascii=False,indent=2))
f=r/'www/luci-static/resources/view/q10/flow.js'
s=f.read_text().replace("const summary=E('p')","const shortcut=E('a',{href:L.url('admin/system/q10-ppe')},['打开 PPE 诊断与限时测试 →']);\n const summary=E('p')").replace('[await m.render(),','[shortcut,await m.render(),')
i=s.index("ppe.textContent='MTK PPE")
s=s[:i]+"ppe.textContent='这里显示 fw4 流表状态。Lab7 的独立 PPE 回包计数请查看 PPE 诊断。';"+s[s.index('\n',i):]
assert 'shortcut,await' in s
f.write_text(s)
PY
sh -n "$r/usr/libexec/rpcd/q10"
sh -n "$r/usr/libexec/q10-ppe-control"
(cd "$r/lib/q10"; sha256sum -c SHA256SUMS >/dev/null)
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"
test "$(wc -l <"$w/changes")" = 7
. "$(cat out/p20-r4/last)/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
cd "$dst"
. "$(cat /home/ma/q10-kernel612/out/p20-r4/last)/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > ../../last
cp Q10-P20-LuCI.ubi ../../Lab7-LuCI.ubi
