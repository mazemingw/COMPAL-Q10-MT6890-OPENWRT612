from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[1];root=R/'out/product2-root/root';out=R/'out/product2-kernel'
release=(out/'kernelrelease').read_text().strip();assert release=='6.12.118-q10-openwrt-product2'
config=(out/'config').read_text()
for symbol in ['TUN','BRIDGE_VLAN_FILTERING','I2C','I2C_MT65XX','THERMAL','THERMAL_OF','POWER_SUPPLY','WIREGUARD','UBIFS_FS']:
 assert 'CONFIG_'+symbol+'=y' in config,symbol
for p in out.glob('*.ko'):
 assert subprocess.check_output(['modinfo','-F','vermagic',str(p)]).decode().startswith(release+' '),p
 assert (root/'lib/modules'/release/p.name).is_file(),p
def run(path,*args):return subprocess.check_output(['qemu-aarch64','-L',str(root),str(root/path),*args],timeout=20).decode()
for source in ['q10-radio.lua','q10-control.lua']:
 run('usr/bin/lua','-e','assert(loadfile('+json.dumps(str(root/'usr/lib/q10'/source))+'));os.exit(0)')
for path in ['usr/libexec/rpcd/q10','usr/sbin/q10-control','usr/sbin/q10-cell-cli','usr/sbin/q10-autostart','etc/init.d/q10-hardware']:
 run('bin/busybox','sh','-n',str(root/path))
# These gates precede hardware access and previously rejected the new ABI.
# Evaluate their actual case patterns with the candidate release, without
# executing any driver/modem operations in their case bodies.
import re
gates=[]
for p in (root/'usr/sbin').glob('q10-*'):
 try:s=p.read_text()
 except UnicodeDecodeError:continue
 if 'uname -r' not in s:continue
 assert not re.search(r'-q10-openwrt-product(?!2\b)\d+',s),p
 for body in re.findall(r'case\s+"\$\(uname -r\)"\s+in\s+(.*?)esac',s,re.S):
  patterns=re.findall(r'(\*[^\n;]*?)\)',body)
  allowed=[v.strip() for v in patterns if 'q10-openwrt-' in v]
  assert allowed,p
  probe='case '+release+' in '+'|'.join(allowed)+') exit 0;; *) exit 9;; esac'
  run('bin/busybox','sh','-c',probe);gates.append(p.name)
assert 'q10-usb-up' in gates and 'q10-wifi-probe' in gates
for name in ['network','wireless','system','luci']:
 s=run('sbin/uci','-c',str(root/'etc/config'),'show',name)
 if name=='network':assert "cellular.apn='cbnet'" in s
 if name=='wireless':assert "ssid='CAT-Q10-5G'" in s and "ssid='CAT-Q10-2.4G'" in s
 if name=='luci':assert "lang='zh_cn'" in s
subprocess.run(['openssl','cms','-verify','-binary','-inform','DER','-in',str(root/'lib/firmware/regulatory.db.p7s'),'-content',str(root/'lib/firmware/regulatory.db'),'-noverify','-out','/dev/null'],check=True,stderr=subprocess.PIPE)
files={}
for p in sorted((R/'port/product1').iterdir()):
 if p.is_file() and p.suffix in ['.js','.lua']:files[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps({'kernel':release,'kernel_features':True,'module_abi':True,'syntax_and_defaults':True,'regdb_signature':True,'source_hashes':files,'live_decoder_and_qos':'passed on original product1 kernel','new_hardware_drivers':'compiled; physical Product2 boot still required'},ensure_ascii=False,indent=2))
