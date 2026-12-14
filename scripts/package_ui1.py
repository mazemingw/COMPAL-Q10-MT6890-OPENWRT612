"""Package the live-verified dashboard on the unchanged FIX2 kernel/layout."""
from pathlib import Path
import copy,csv,hashlib,json,shutil,xml.etree.ElementTree as E,zipfile
R=Path(__file__).resolve().parents[1]
base=Path('C:/q10-openwrt-product1-fix2-20261213')
dest=Path('C:/q10-openwrt-ui1-20261213')
assert not dest.exists(), 'Never overwrite an existing release'
layout=json.loads((R/'layouts/compal-cat-q10-nand-v1.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
def xml(tree,path):
 E.indent(tree);E.ElementTree(tree).write(path,encoding='utf-8',xml_declaration=True)
rootfs=R/'out/ui1/rootfs.ubi'
assert sha(rootfs)==(R/'out/ui1/SHA256SUMS').read_text().split()[0]
boot=R/'out/product1-fix2-signed/boot-q10-product1-fix2-signed.img'
assert sha(boot)=='3d6e0e42c8804ba488a2d05a89c19a253317527ad90e67c0139134b4be6074a6'
tree=E.parse(base/'scatter-full.xml').getroot()
parts=tree.findall('./storage_type/partition_index')
assert len(parts)==45 and len(layout['partitions'])==44
for name in ['images','audit']:(dest/name).mkdir(parents=True)
rows=[]
for part,item in zip(parts[:-1],layout['partitions']):
 name=part.findtext('partition_name')
 assert (name,int(part.findtext('physical_start_addr'),16),int(part.findtext('partition_size'),16))==(item['name'],item['offset'],item['bytes'])
 source=base/part.findtext('file_name');filename=source.name
 if name in ['boot_a','boot_b']:source=boot;filename=boot.name
 if name=='rootfs_a':source=rootfs;filename='rootfs-a-ui1-478MiB.img'
 target=dest/'images'/filename
 if not target.exists():
  shutil.copyfile(source,target)
  if name=='rootfs_a':
   count=item['bytes']-target.stat().st_size;assert count>=0
   with target.open('ab') as f:
    ff=b'\xff'*1048576
    while count:
     n=min(count,len(ff));f.write(ff[:n]);count-=n
 assert target.stat().st_size<=item['bytes']
 part.find('file_name').text=target.relative_to(dest).as_posix()
 part.find('is_download').text='true'
 rows.append(dict(index=item['index'],name=name,offset=hex(item['offset']),bytes=item['bytes'],file=target.relative_to(dest).as_posix()))
for name in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd','layout-v1.json']:
 shutil.copyfile(base/name,dest/name)
for mode,count in [('full',44),('update',3)]:
 t=copy.deepcopy(tree)
 if mode=='update':
  for part in t.findall('./storage_type/partition_index'):
   if part.findtext('partition_name') not in ['boot_a','boot_b','rootfs_a']:
    part.find('is_download').text='false';part.find('file_name').text='NONE'
 selected=[p for p in t.findall('./storage_type/partition_index') if p.findtext('is_download')=='true']
 assert len(selected)==count
 for part in selected:
  path=part.findtext('file_name')
  assert not Path(path).is_absolute() and (dest/path).is_file()
 xml(t,dest/('scatter-'+mode+'.xml'))
 f=E.parse(base/'flash-full.xml').getroot()
 f.find('dagent').text=str(dest/'DA_Q10_FULL_RECOVERY.bin')
 f.find('scatter').text=str(dest/('scatter-'+mode+'.xml'))
 xml(f,dest/('flash-'+mode+'.xml'))
with (dest/'partitions-v1.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
# Keep the exact signed-kernel audit and record the separate userspace change.
for source,target in [
 (R/'out/product1-fix2/config','kernel-config'),
 (R/'out/product1-fix2/qemu-bridge-test.json','kernel-bridge-test.json'),
 (R/'out/product1-fix2-signed/packing-verification.json','boot-packing-verification.json'),
 (R/'out/ui1/userspace-check.json','ui1-userspace-check.json'),
 (R/'evidence/product1/ui1-radio-check.txt','radio-decoder-hardware-check.txt'),
 (R/'evidence/product1/ui1-live-final.txt','ui1-live-final.txt'),
 (R/'evidence/product1/ui1-browser-check.json','ui1-browser-check.json'),
 (R/'port/product1/at-presets.json','at-presets.json'),
 (R/'scripts/test_q10_radio.lua','test_q10_radio.lua'),
]:shutil.copyfile(source,dest/'audit'/target)
features=[
 '默认 SSID：CAT-Q10-5G / CAT-Q10-2.4G，WPA2 密码 12345678',
 '概览主机名 CAT Q10；型号 COMPAL CAT Q10；处理器 MediaTek MT6890 / Cortex-A55 ×4',
 '概览蜂窝块：运营商、LTE/NR SA/NR NSA、频段与 PCI、主载波频率、RSRP/RSRQ/SINR',
 '显式 PCC/SCC 数据的 CA 格式解析；本机固件尚不提供完整 SCC 标识，页面明确提示',
 'AT 工具：25 条 FG360/MediaTek 查询预置、编辑命令、真实响应；页面实测 AT+COPS? 成功',
 '沿用 FIX2 已验证的桥接、USB、双频 Wi-Fi、蜂窝和 IPv4/IPv6',
 '保留中文、Asia/Shanghai、Design/Argon、APN 设置与重拨',
 '保留 Passwall/Xray、OpenClash/Mihomo、WireGuard、EasyTier、frpc/frps 及依赖；默认关闭',
 '保留隐藏内部绑定挂载及禁用 ASU 在线升级检查',
]
files={p.relative_to(dest).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted((dest/'images').iterdir())}
for name in ['DA_Q10_FULL_RECOVERY.bin','layout-v1.json','scatter-full.xml','scatter-update.xml','flash-full.xml','flash-update.xml']:
 files[name]={'bytes':(dest/name).stat().st_size,'sha256':sha(dest/name)}
report={
 'release':'Q10-UI1-20261213','layout_id':layout['id'],'partition_count':44,'root_mtd':43,
 'root_partition_offset':'0x22080000','root_partition_bytes':501219328,
 'kernel':'6.12.118-q10-openwrt-product1','boot_reused_from':'PRODUCT1-FIX2',
 'contains_private_device_data':True,'features':features,'files':files,
 'hardware_validation':'Real Q10: FIX2 kernel running, br-lan UP with both LAN addresses; 5GHz 149/80 MHz and 2.4GHz 1/20 MHz; renamed SSIDs read back. Browser overview fields rendered; AT tool query AT+COPS? returned OK. Same userspace sources deployed live and checked against the built root. Packaged UBI has not itself been flashed.',
 'ca_limitation':'Active PCC/SCC parser verified against FG360 examples/fixtures. This native firmware returns CME ERROR for GTCAINFO; complete SCC band/PCI is not available. Only serving carrier is shown; neighbors are never counted as CA. LTE/NSA transitions were decoder-tested, not observed on the current live NR SA connection.',
 'frequency_limitation':'CPU frequency is omitted without scaling_cur_freq. SINR marked approximate because standard CESQ reports a quantized interval.',
 'upgrade':'Download Only: boot_a, boot_b, rootfs_a. Rewrites system/configuration. Fixed layout unchanged.',
}
(dest/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(dest/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()),encoding='utf-8')
(dest/'刷机说明.txt').write_text('''COMPAL CAT Q10 UI1 / 2026-12-13

当前设备的界面和 SSID 已在线更新，刷新后台即可使用，无需立即重刷。
本包用于保存完整底包和日后恢复，沿用 v1 闪存布局及 FIX2 签名内核。

常规更新：加载本目录 flash-update.xml，Download Only。
只选 boot_a、boot_b、rootfs_a 三项；不格式化，不再次重排。
更新 rootfs 会重新写入系统与设置；需要保留的个人配置请先备份。
先点下载等待，再让设备进入 MTK 下载端口，保留电池与 TTL 记录。

完整恢复：flash-full.xml，44 项；包含本台设备引导、基带、身份及校准数据。
仅供这台 Q10，禁止当作通用固件分发给其他设备。
已有有效 PMT 时用 Firmware Upgrade；无 PMT 时按既有恢复流程用 Download Only。
如确需完整格式化，范围仅 0x0 + 0x3ff00000；最后 1 MiB 为 BBT 保留区。

USB 后台/SSH：192.168.77.1；Wi-Fi 后台：192.168.78.1 / 192.168.79.1。
root 密码 password；Wi-Fi 密码 12345678；APN cbnet；国家 CN。
默认 SSID：CAT-Q10-5G、CAT-Q10-2.4G。
主机名显示 CAT Q10；系统 DNS 主机名 CAT-Q10；型号 COMPAL CAT Q10。
中文、Asia/Shanghai、Design/Argon 及原有插件均保留。

状态→概览：处理器型号与蜂窝状态。
没有可信的 CPU 当前频率来源，按要求省略频率，不拿 PLL 冒充。
蜂窝块显示运营商、制式、频段（PCI）、主载波 MHz、RSRP/RSRQ/SINR。
支持明确的 PCC/SCC CA 数据显示成 79+41（783+1005）形式。
当前本机原生固件不支持手册 GTCAINFO，未返回辅载波频段/PCI，暂只显示主载波并提示。
邻区不等于 CA 辅载波；示例不是实际聚合读数。SINR 量化值以 ≈ 标示。
服务→AT 工具：25 条查询预置，可编辑、执行并查看原始响应。
FG360 专有指令在本机可能返回不支持；另列本机验证过的 MediaTek 查询。
网络→接口→cellular：APN；状态→Q10 基带状态：重拨及连接信息。
代理和组网服务默认关闭，待自行填写订阅、对端等配置。

已实机验证页面渲染、AT 查询与无线改名；解码器包含单载波/CA/NSA 示例检查。
本包复用已经上板的 FIX2 签名 boot，新根文件已完成针对性检查；新 UBI 尚未重新刷入。
后续开发继续使用 compal-cat-q10-nand-v1 的 44 分区布局。
''',encoding='utf-8-sig')
with zipfile.ZipFile(dest.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p in sorted(dest.rglob('*')):
  if p.is_file():z.write(p,dest.name+'/'+p.relative_to(dest).as_posix())
with zipfile.ZipFile(dest.with_suffix('.zip')) as z:assert z.testzip() is None
print(json.dumps({'directory':str(dest),'zip':str(dest.with_suffix('.zip')),'zip_MiB':round(dest.with_suffix('.zip').stat().st_size/1048576,1),'rootfs_sha256':sha(rootfs),'partitions':44,'update':['boot_a','boot_b','rootfs_a']},ensure_ascii=False,indent=2))
