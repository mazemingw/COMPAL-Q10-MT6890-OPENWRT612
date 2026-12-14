"""Focused UI1 root checks; radio decoding and UI were tested on the real Q10."""
from pathlib import Path
import hashlib, json, subprocess
R = Path(__file__).resolve().parents[1]
root = R / 'out/product1-root/root'
checks = {}
def run(path, *args):
    return subprocess.check_output(['qemu-aarch64', '-L', str(root), str(root/path), *args], timeout=20).decode()
for source, target in {
    'q10-radio.lua':'usr/lib/q10/q10-radio.lua',
    'q10-radio-status':'usr/sbin/q10-radio-status',
    'q10-cell-cli':'usr/sbin/q10-cell-cli',
    'q10-rpc':'usr/libexec/rpcd/q10',
    '10_system.js':'www/luci-static/resources/view/status/include/10_system.js',
    '15_q10_radio.js':'www/luci-static/resources/view/status/include/15_q10_radio.js',
    'q10-at.js':'www/luci-static/resources/view/q10/at.js',
    'at-presets.json':'usr/share/q10/at-presets.json',
    'q10-overview.js':'www/luci-static/resources/view/q10/overview.js',
}.items():
    payload=(root/target).read_bytes()
    assert payload == (R/'port/product1'/source).read_bytes(), target
    checks[target] = hashlib.sha256(payload).hexdigest()
for target in ['usr/sbin/q10-radio-status','usr/sbin/q10-cell-cli','usr/libexec/rpcd/q10']:
    assert (root/target).stat().st_mode & 0o111
    run('bin/busybox', 'sh', '-n', str(root/target))
# Parse Lua without executing host paths or issuing modem commands.
run('usr/bin/lua', '-e', 'assert(loadfile('+json.dumps(str(root/'usr/lib/q10/q10-radio.lua'))+'));os.exit(0)')
wireless=run('sbin/uci','-c',str(root/'etc/config'),'show','wireless')
for expected in ["ssid='CAT-Q10-5G'", "ssid='CAT-Q10-2.4G'", "key='12345678'", "htmode='VHT80'", "country='CN'"]:
    assert expected in wireless, expected
system=run('sbin/uci','-c',str(root/'etc/config'),'show','system')
assert "hostname='CAT-Q10'" in system and "pretty_hostname='CAT Q10'" in system
assert "zonename='Asia/Shanghai'" in system
assert (root/'lib/modules/6.12.118-q10-openwrt-product1/moal.ko').is_file()
presets=json.loads((root/'usr/share/q10/at-presets.json').read_text())
menu=json.loads((root/'usr/share/luci/menu.d/luci-app-q10.json').read_text())
assert menu['admin/services/q10-at']['action']['path']=='q10/at'
acl=json.loads((root/'usr/share/rpcd/acl.d/luci-app-q10.json').read_text())
assert set(['cpu','radio','presets']) <= set(acl['luci-app-q10']['read']['ubus']['q10'])
assert 'at' in acl['luci-app-q10']['write']['ubus']['q10']
assert len(presets['commands'])==25
checks.update(preset_count=len(presets['commands']),defaults=True,shell_syntax=True,lua_syntax=True,
    live_evidence='evidence/product1/ui1-radio-check.txt; real browser overview and AT+COPS? query passed',
    ca_limitation='Native firmware rejects GTCAINFO; active SCC identifiers are unavailable. Never infer CA from neighbors.',
    cpu_frequency='Omitted unless genuine scaling_cur_freq is available; PLL is not used as core frequency.')
print(json.dumps(checks,ensure_ascii=False,indent=2))
