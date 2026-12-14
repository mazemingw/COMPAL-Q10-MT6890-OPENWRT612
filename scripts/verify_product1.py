"""Focused release checks: usable executables, config, prerequisites, shell syntax."""
from pathlib import Path
import json,subprocess,re
R=Path(__file__).resolve().parents[1];root=R/'out/product1-root/root';out=R/'out/product1-kernel';checks={}
def run(path,*args):
 p=subprocess.run(['qemu-aarch64','-L',str(root),str(root/path),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=40)
 assert p.returncode==0,(path,p.stdout.decode(errors='replace')[-2000:]);return p.stdout.decode(errors='replace')[:1200]
for path,args in [('usr/bin/wg',['--version']),('usr/bin/frpc',['--version']),('usr/bin/frps',['--version']),('usr/bin/easytier-core',['--version']),('usr/bin/easytier-cli',['--version']),('etc/openclash/core/clash_meta',['-v']),('usr/bin/xray',['version']),('usr/libexec/timeout-coreutils',['--version']),('usr/libexec/ip-full',['-V'])]:checks[path]=run(path,*args)
# Syntax-check the shell integration with the target BusyBox, without executing it.
for path in ['usr/sbin/q10-autostart','usr/sbin/q10-cell-cli','usr/libexec/rpcd/q10','lib/netifd/proto/q10cell.sh','lib/netifd/wireless/mac80211.sh','etc/init.d/easytier','etc/init.d/q10-hardware']:
 run('bin/busybox','sh','-n',str(root/path))
checks['shell_syntax']=True
config=(out/'config').read_text()
for feature in 'BRIDGE_VLAN_FILTERING WIREGUARD TUN NFT_TPROXY NFT_SOCKET NF_CT_NETLINK NETLINK_DIAG NF_FLOW_TABLE NFT_FLOW_OFFLOAD IPV6 IPV6_MULTIPLE_TABLES'.split():assert f'CONFIG_{feature}=y' in config,feature
checks['kernel_features']=True
for name in ['network','wireless','system','dhcp','firewall','luci']:
 checks['uci_'+name]=run('sbin/uci','-c',str(root/'etc/config'),'show',name)
assert "luci.main.lang='zh_cn'" in checks['uci_luci']
assert "wireless.radio0.htmode='VHT80'" in checks['uci_wireless']
assert '127.0.0.1:18080' not in (root/'etc/apk/repositories.d/distfeeds.list').read_text()
assert (root/'www/luci-static/design/css/style.css').exists() or list((root/'www/luci-static/design').glob('**/*.css'))
assert list((root/'www/luci-static/argon').glob('**/*.css'))
db=(root/'lib/apk/db/installed').read_text();names=re.findall(r'^P:(.*)$',db,re.M)
for name in ['luci-theme-design','luci-theme-argon','luci-app-passwall','luci-app-openclash','luci-proto-wireguard','wireguard-tools','frpc','frps','luci-app-frpc','luci-app-frps','wifi-scripts','luci-i18n-base-zh-cn','dnsmasq-full']:
 assert name in names,name
assert not any(n=='kernel' or n.startswith('kmod-') for n in names)
checks['installed_packages']=len(names);checks['modules_abi']='6.12.118-q10-openwrt-product1'
module_dir=root/'lib/modules'/checks['modules_abi']
assert module_dir.is_dir(), 'kmodloader requires the exact running-kernel directory'
for p in out.glob('*.ko'):
 assert (module_dir/p.name).resolve()==(root/'lib/q10'/p.name).resolve()
 assert (module_dir/p.name).is_file()
 result=subprocess.run(['modinfo','-F','vermagic',str(p)],capture_output=True,text=True,check=True)
 assert result.stdout.startswith(checks['modules_abi']+' '),p
subprocess.run(['openssl','cms','-verify','-binary','-inform','DER','-in',str(root/'lib/firmware/regulatory.db.p7s'),'-content',str(root/'lib/firmware/regulatory.db'),'-noverify','-out','/dev/null'],check=True,stderr=subprocess.PIPE)
assert not (root/'www/luci-static/resources/view/status/include/11_upgrades.js').exists()
assert not (root/'usr/share/luci/menu.d/luci-app-attendedsysupgrade.json').exists()
checks['kmodloader_module_directory']=True
checks['regulatory_db_detached_signature']=True
checks['stock_online_firmware_check_removed']=True
checks['scope']='Build and target userspace checks; new kernel WiFi/modem hardware validation requires flashing.'
print(json.dumps(checks,ensure_ascii=False,indent=2))
