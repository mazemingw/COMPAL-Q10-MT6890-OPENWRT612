#!/bin/bash
set -euo pipefail
cd /home/ma/q10-kernel612
src=$PWD/port/ppe6
base=$(cat out/p20-r4/last)
echo "ea82f6476e0c876df8df57e27c7a0346a387e9619a125454b34935945f426a6b  $base/images/Q10-P20-LuCI.ubi" | sha256sum -c -
w=$(mktemp -d "$PWD/out/ppe6/build.XXXXXX")
echo "$w"
dst="$w/images";mkdir "$dst"
r="$w/root"; cp -a "$base/root" "$r"
echo "02edd9b1fcb93776ebabc9309fca2e752dc4730e273f0e66f8330d3305f91add  $r/usr/sbin/q10-charge" | sha256sum -c -
echo "fc91340a9c812ff2077773589ee35c25e34f9516109a4fbcd18590a19940eab3  $r/lib/netifd/proto/q10cell.sh" | sha256sum -c -
patch --batch -d "$r" -p1 < "$src/redial.patch"
cmp "$r/lib/netifd/proto/q10cell.sh" out/ppe/lab5-redial/verified.sh
sh -n "$r/lib/netifd/proto/q10cell.sh"
install -m644 "$src/ppe.js" "$r/www/luci-static/resources/view/q10/ppe.js"
install -m644 "$src/ppe.lua" "$r/usr/lib/q10/q10-ppe.lua"
python3 - "$r" <<'PY'
import sys,json
from pathlib import Path
r=Path(sys.argv[1])
f=r/'www/luci-static/resources/view/q10/about.js'
f.write_text(f.read_text().replace('P20 R4','P20 R4 · PPE 诊断 6').replace('充电端口最多','新增 PPE 诊断页，内核版本以该页实际读数为准。拨号失败后等待 30 秒再重试。充电端口最多'))
f=r/'usr/libexec/rpcd/q10'
s=f.read_text().replace('"traffic":{}','"ppe_sample":{},"traffic":{}').replace(' traffic) exec',' ppe_sample) exec lua /usr/lib/q10/q10-ppe.lua;;\n traffic) exec')
assert s.count('ppe_sample')==2
assert json.loads(s.split("list) echo '")[1].split("'")[0])['ppe_sample']=={}
f.write_text(s)
f=r/'usr/share/rpcd/acl.d/luci-app-q10.json'
acl=json.loads(f.read_text())
acl['luci-app-q10']['read']['ubus']['q10'].append('ppe_sample')
f.write_text(json.dumps(acl,ensure_ascii=False,indent=2))
f=r/'usr/share/luci/menu.d/luci-app-q10-ppe.json'
f.write_text(json.dumps({'admin/system/q10-ppe':dict(title='PPE 诊断',order=46,depends={'acl':['luci-app-q10']},action={'type':'view','path':'q10/ppe'})},ensure_ascii=False,indent=2))
PY
sh -n "$r/usr/libexec/rpcd/q10"
(cd "$r/lib/q10"; sha256sum -c SHA256SUMS >/dev/null)
diff -qr --no-dereference "$base/root" "$r" >"$w/changes" || test "$?" = 1
cat "$w/changes"
test "$(wc -l <"$w/changes")" = 7
. "$base/ubi.sh"
cp "$r/usr/libexec/q10-image" "$dst/"
key="$HOME/.local/share/q10-signing/rootfs-ed25519.pem"
cd "$dst"
. "$base/sign.sh"
qemu-aarch64 "$base/root/usr/libexec/q10-image" offline Q10-P20-LuCI.ubi
sha256sum Q10-P20-LuCI.ubi rootfs-p20.ubi
echo "$w" > ../../last
cp Q10-P20-LuCI.ubi ../../Lab6-LuCI.ubi
