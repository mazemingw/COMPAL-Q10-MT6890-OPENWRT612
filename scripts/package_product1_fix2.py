"""Release the complete, device-specific PRODUCT1 image on frozen layout v1."""
from pathlib import Path
import copy,csv,hashlib,json,shutil,xml.etree.ElementTree as E,zipfile
R=Path(__file__).resolve().parents[1];base=Path('C:/q10-openwrt-base1-20261213');dest=Path('C:/q10-openwrt-product1-fix2-20261213')
assert not dest.exists(),'New releases must use a new destination.'
layout=json.loads((R/'layouts/compal-cat-q10-nand-v1.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
def xml(t,p):E.indent(t);E.ElementTree(t).write(p,encoding='utf-8',xml_declaration=True)
rootfs=R/'out/product1-fix2/rootfs.ubi'
assert sha(rootfs)=='c0c62f1a9551c627097cf306b12bc675c99d649e8082ee4f73c0ce8c90839430'
boot=R/'out/product1-fix2-signed/boot-q10-product1-fix2-signed.img'
assert sha(boot)==json.loads((R/'out/product1-fix2-signed/packing-verification.json').read_text())['candidate_sha256']
for n in ['images','audit']:(dest/n).mkdir(parents=True)
tree=E.parse(base/'scatter-full.xml').getroot();parts=tree.findall('./storage_type/partition_index');rows=[]
for p,item in zip(parts[:-1],layout['partitions']):
 name=p.findtext('partition_name');assert (name,int(p.findtext('physical_start_addr'),16),int(p.findtext('partition_size'),16))==(item['name'],item['offset'],item['bytes'])
 source=base/p.findtext('file_name');filename=source.name
 if name in ['boot_a','boot_b']:source=boot;filename=boot.name
 if name=='rootfs_a':source=rootfs;filename='rootfs-a-product1-fix2-478MiB.img'
 target=dest/'images'/filename
 if not target.exists():
  shutil.copyfile(source,target)
  if name=='rootfs_a':
   with target.open('wb') as f,rootfs.open('rb') as g:
    shutil.copyfileobj(g,f,1048576)
    count=item['bytes']-f.tell();assert count>=0
    ff=b'\xff'*1048576
    while count:
     n=min(count,len(ff));f.write(ff[:n]);count-=n
 assert target.stat().st_size<=item['bytes']
 p.find('file_name').text=str(target.relative_to(dest));p.find('is_download').text='true'
 rows.append(dict(index=item['index'],name=name,offset=hex(item['offset']),bytes=item['bytes'],file=target.relative_to(dest).as_posix()))
assert len(rows)==44 and len(parts)==45
for name in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:shutil.copyfile(base/name,dest/name)
shutil.copyfile(R/'layouts/compal-cat-q10-nand-v1.json',dest/'layout-v1.json')
for mode,count in [('full',44),('update',3)]:
 t=copy.deepcopy(tree)
 if mode=='update':
  for p in t.findall('./storage_type/partition_index'):
   if p.findtext('partition_name') not in ['boot_a','boot_b','rootfs_a']:p.find('is_download').text='false';p.find('file_name').text='NONE'
 xml(t,dest/('scatter-'+mode+'.xml'))
 selected=[p for p in t.findall('./storage_type/partition_index') if p.findtext('is_download')=='true'];assert len(selected)==count
 for p in selected:assert (dest/p.findtext('file_name')).is_file() and not Path(p.findtext('file_name')).is_absolute()
 f=E.parse(base/'flash-full.xml').getroot();f.find('dagent').text=str(dest/'DA_Q10_FULL_RECOVERY.bin');f.find('scatter').text=str(dest/('scatter-'+mode+'.xml'));xml(f,dest/('flash-'+mode+'.xml'))
with (dest/'partitions-v1.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for folder,names in [('product1-fix2',['config','kernelrelease','qemu-placement-test.json','qemu-bridge-test.json','qemu-bridge.log','userspace-check.json']),('product1-fix2-signed',['packing-verification.json'])]:
 for name in names:shutil.copyfile(R/'out'/folder/name,dest/'audit'/name)
features=['补齐 BRIDGE_VLAN_FILTERING，修复网桥创建及 WPA 握手；修复 BusyBox 不支持小数 sleep 的等待逻辑','修复 kmodloader 当前版本模块目录、配套签名监管数据库、原生信道切换；移除 ASU 在线固件检测','中文 LuCI / Asia-Shanghai / COMPAL CAT Q10','Design / Argon','NXP 双频 AP：netifd 与 LuCI 配置；默认 5GHz 149/VHT80，2.4GHz 1/HT20，CN','cellular APN / 重拨 / AT / 基带状态页面','CPU PLL 实时只读来源','Passwall 26.12.1 + Xray / OpenClash 0.48.002 + Mihomo 1.19.35','WireGuard 内核内置 + wireguard-tools + LuCI 协议','EasyTier 2.6.4 核心/CLI/配置页/procd服务','frpc/frps 0.66.0 + LuCI 配置','TUN / nft TProxy / socket / iptables-nft / ipset / IPv6 原生接口与 DHCPv6','状态页过滤基带内部绑定挂载']
for name in ['ipv6-wan.json','download-provenance.json','recovered-live.txt','fix1-channel-and-network.txt','fix1-post-reboot.txt','fix2-auth-live.json','fix2-live-stations.txt']:
 shutil.copyfile(R/'evidence/product1'/name,dest/'audit'/name)
files={p.relative_to(dest).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted((dest/'images').iterdir())}
files['DA_Q10_FULL_RECOVERY.bin']={'bytes':(dest/'DA_Q10_FULL_RECOVERY.bin').stat().st_size,'sha256':sha(dest/'DA_Q10_FULL_RECOVERY.bin')}
report={'release':'Q10-PRODUCT1-FIX2-20261213','layout_id':layout['id'],'partition_count':44,'root_mtd':43,'root_partition_bytes':501219328,'kernel':'6.12.118-q10-openwrt-product1','features':features,'contains_private_device_data':True,'device_flash_written':False,'hardware_validation':'PRODUCT1 kernel and repaired native wireless/cellular run on Q10; USB, dual-band AP, IPv4/IPv6, CPU PLL, WireGuard/TUN verified. FIX2 enables BRIDGE_VLAN_FILTERING and fixes the bridge EOPNOTSUPP/WPA failure. The user confirmed both APs connect and provide Internet in the live temporary standalone layout. New bridged hardware boot is pending; QEMU netifd-style bridge creation passed.','ipv6':'Live Broadnet WAN IPv6 verified: public /64 and default route after fixing control-plane firewall, 3/3 Cloudflare IPv6 ping replies. Native cellular6 is up and LAN has a public /64 assignment. LAN client end-to-end IPv6 is not yet verified.','cpu_frequency':'Actual CPU PLL rate read through kernel clock framework; CPU divider/governor frequency not claimed.','proxy_and_mesh_defaults':'disabled; user must supply peers/subscriptions','files':files}
(dest/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(dest/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()),encoding='utf-8')
(dest/'刷机说明.txt').write_text('''COMPAL CAT Q10 PRODUCT1 FIX2 / 2026-12-13

当前重排布局已经正常运行：使用 flash-update.xml，Download Only。
只选中 boot_a、boot_b、rootfs_a 三项；不格式化，不再次重排。
本次内核 ABI 已更新，必须把上述内核与 rootfs 配套刷入。
rootfs 更新会重新写入系统和设置，刷前如需保留个人设置请另存配置备份。
先点下载等待，再让设备进入 MTK 下载端口。保持原电池和 TTL 日志。

完整底包：flash-full.xml，44 项全部选中，供完整恢复使用。
已有有效 PMT 使用 Firmware Upgrade；按指定范围格式化、无 PMT 时用 Download Only。
手动格式化仅 0x0 + 0x3ff00000，最后 1 MiB 为 BBT 保留区。
包含本机原始引导、基带、身份及校准数据，仅用于这台 Q10。

USB 后台/SSH：192.168.77.1；Wi-Fi 后台：192.168.78.1 或 192.168.79.1。
修正模块目录和监管数据库配对，禁用 ASU 在线升级弹窗/入口。
FIX2 追加 BRIDGE_VLAN_FILTERING 与可靠停止等待，修复网桥 DOWN 导致的认证失败。
root 密码 password；双频热点密码 12345678；APN cbnet；国家 CN。
界面默认简体中文、Design，系统设置中可切换 Argon，时区 Asia/Shanghai。
网络→无线：可设置开关、频道、频宽、SSID、WPA2 密码；默认双频加入同一个 LAN。
网络→接口→cellular：APN、认证、IPv4/IPv6；WireGuard 在添加接口中选择。
状态→Q10 基带状态：SIM、注册、信号、IP、CPU PLL、重新拨号及 AT。
服务→Passwall / OpenClash / EasyTier / FRP 客户端 / FRP 服务端。
核心程序与所需内核功能已集成；未提供订阅或对端，相关服务默认关闭。
EasyTier 的 TOML 配置可在其页面编辑，再启用并保存应用。

已完成编译、目标 ARM64 程序运行、配置/语法、模块 ABI、启动地址及签名检查。
PRODUCT1 内核已上板；修复后原生双频、蜂窝 IPv4/IPv6、WireGuard/TUN 已实测。
FIX2 新内核已补齐网桥 VLAN 支持，QEMU 已验证 netifd 所需网桥属性可创建并 UP；实际桥接 Wi-Fi 仍需本次刷入验证。
当前设备临时以双独立接口运行，用户确认两个热点均可连接并上网。
CPU 显示真实 PLL 读数，尚未证明 CPU 分频后的实时核心频率。
已实测广电 WAN 公网 IPv6：修复控制报文防火墙后，收到 /64 与默认路由，公网 ping 3/3 成功。
原生 cellular6 已连接，LAN 已分配公网 /64；LAN 客户端端到端 IPv6 仍待验证，未宣称获得独立 PD。
本次更新保持 v1 的全部 44 分区地址与大小不变，系统使用直接 UBIFS 根。
''',encoding='utf-8-sig')
with zipfile.ZipFile(dest.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p in sorted(dest.rglob('*')):
  if p.is_file():z.write(p,dest.name+'/'+p.relative_to(dest).as_posix())
print(json.dumps({'directory':str(dest),'zip':str(dest.with_suffix('.zip')),'zip_MiB':round(dest.with_suffix('.zip').stat().st_size/1048576,1),'update_partitions':['boot_a','boot_b','rootfs_a'],'features':features},ensure_ascii=False,indent=2))
