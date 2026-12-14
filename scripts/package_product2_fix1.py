"""Package the live-verified dashboard on the unchanged FIX2 kernel/layout."""
from pathlib import Path
import copy,csv,hashlib,json,shutil,xml.etree.ElementTree as E,zipfile
R=Path(__file__).resolve().parents[1]
base=Path('C:/q10-openwrt-product1-fix2-20261213')
dest=Path('C:/q10-openwrt-product2-fix1-20261213')
assert not dest.exists(), 'Never overwrite an existing release'
layout=json.loads((R/'layouts/compal-cat-q10-nand-v1.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
def xml(tree,path):
 E.indent(tree);E.ElementTree(tree).write(path,encoding='utf-8',xml_declaration=True)
rootfs=R/'out/product2-kernel/rootfs.ubi'
assert sha(rootfs)==[line.split()[0] for line in (R/'out/product2-kernel/SHA256SUMS').read_text().splitlines() if line.endswith('rootfs.ubi')][0]
boot=R/'out/product2-signed/boot-q10-product2-signed.img'
assert sha(boot)=='fe4b78f19eb0dce2d67a77ec5d3f1cece42c793199b8cfd631f39a9f0c96b8de'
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
 if name=='rootfs_a':source=rootfs;filename='rootfs-a-product2-fix1-478MiB.img'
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
# This user is already running the exact same Product2 signed kernel.
t=copy.deepcopy(tree)
for part in t.findall('./storage_type/partition_index'):
 if part.findtext('partition_name')!='rootfs_a':
  part.find('is_download').text='false';part.find('file_name').text='NONE'
selected=[p for p in t.findall('./storage_type/partition_index') if p.findtext('is_download')=='true']
assert len(selected)==1 and (dest/selected[0].findtext('file_name')).is_file()
xml(t,dest/'scatter-fix-rootfs.xml')
f=E.parse(dest/'flash-update.xml').getroot();f.find('scatter').text=str(dest/'scatter-fix-rootfs.xml');xml(f,dest/'flash-fix-rootfs.xml')
with (dest/'partitions-v1.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
# Separate actual live UI/control checks from new hardware driver validation.
for source,target in [
 (R/'out/product2-kernel/config','kernel-config'),
 (R/'out/product2-kernel/qemu-placement-test.json','kernel-placement-test.json'),
 (R/'out/product2-signed/packing-verification.json','boot-packing-verification.json'),
 (R/'out/product2-kernel/userspace-check.json','userspace-check.json'),
 (R/'evidence/product1/ui2-control-live-check.json','control-live-check.json'),
 (R/'evidence/product1/ui2-restored-network.txt','restored-network.txt'),
 (R/'evidence/product1/ui2-decoder-final.txt','decoder-check.txt'),
]:shutil.copyfile(source,dest/'audit'/target)
features=[
 '修正所有 USB/Wi-Fi/基带脚本遗留 product1 版本判断，改为实际内核 product2；新增全部入口版本门禁执行检查',
 '无线 AP 站点速率驱动修复：逐客户端 RX 描述符与固件 peer TX rate；编译完成，待新内核实机验证',
 'CONFIG_TUN=y；旧实机 /proc/misc 200 tun，实际 TUN 创建成功；/proc/devices 无独立 tun 名称正常',
 'RSSI/RSRP/RSRQ/SINR 四项进度条，删除蜂窝块详情与 AT 链接',
 '服务菜单 APN 设置：cmnet / 3gnet / ctnet / cbnet，并支持手填',
 '服务菜单频段复选框、邻区列表、PCI+ARFCN 小区锁、恢复/解锁；实机同频段写入回读及当前 NR 小区锁/解锁通过',
 '修复邻区按钮 disabled=false 仍被禁用；浏览器已确认可点击',
 '频段/小区变化后自动重拨，恢复 PDP 与 IPv6；保存的控制设置开机恢复',
 '原生 EDMFAPP 主辅载波解析，活动 SCC 才计入 CA；5QI/QCI、AMBR DL/UL 同一行动态读取',
 '增加 MT6890 LVTS CPU 温度与 RT9467 ADC 电池/输入功率驱动，需本包首次上板验证',
 '电池电量沿用备份电压估算；缺失电池 NTC 不伪造温度，充电芯片结温不当作电池温度',
 '保留固定 44 分区、中文、双频 Wi-Fi、USB、蜂窝、Design/Argon 和全部已有插件',
]
files={p.relative_to(dest).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted((dest/'images').iterdir())}
for name in ['DA_Q10_FULL_RECOVERY.bin','layout-v1.json','scatter-full.xml','scatter-update.xml','flash-full.xml','flash-update.xml']:
 files[name]={'bytes':(dest/name).stat().st_size,'sha256':sha(dest/name)}
report={
 'release':'Q10-PRODUCT2-FIX1-20261213','layout_id':layout['id'],'partition_count':44,'root_mtd':43,
 'root_partition_offset':'0x22080000','root_partition_bytes':501219328,
 'kernel':'6.12.118-q10-openwrt-product2','contains_private_device_data':True,
 'features':features,'files':files,
 'kernel_gate_fix':'All userspace entrypoint gates now accept the exact release, including USB, Wi-Fi and all modem helpers. Signed boot is unchanged. User V7 log confirms Product2 boots UBIFS successfully; I2C power probe still times out and is a separate pending issue.',
 'hardware_validation':'UI, APN options, enabled neighbor buttons, native band read/write/readback and NR current-cell lock/unlock were verified on Q10. IPv4/IPv6 restored after redial. New Product2 kernel, AP rate reporting, I2C/RT9467 ADC and LVTS sensors require physical flashing. Compilation, module ABI, root checks, early boot placement and signatures passed.',
 'limitations':'RSSI, QoS and CA fields may be unavailable when modem does not report them; displayed as unavailable. AMBR is negotiated rate, not a speed test. Battery percentage estimated from voltage. Battery NTC has no verified reading. No charging protection or charging policy is overridden.',
 'upgrade':'Download Only: boot_a, boot_b, rootfs_a together; rewrites system/configuration; layout unchanged.',
}
(dest/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(dest/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()),encoding='utf-8')
(dest/'刷机说明.txt').write_text('PRODUCT2 FIX1：修复 Wrong kernel version 导致 USB/Wi-Fi/基带无法启动。\n已运行 product2 内核：使用 flash-fix-rootfs.xml，Download Only，仅 rootfs_a，不格式化。\n同一签名 boot 未改变。配置会重置，密码保持默认。\n\n'+'COMPAL CAT Q10 PRODUCT2 FIX1 / 2026-12-13\n\n常规升级：加载本目录 flash-update.xml，Download Only。\n仅 boot_a、boot_b、rootfs_a 三项；必须一起刷，内核 ABI 已更新。\n不要格式化，不重新分区。rootfs 会重置个人配置。\n先点击下载等待，再让 Q10 进入 MTK 下载端口；保持电池接牢并记录 TTL。\n\n完整恢复入口 flash-full.xml，44 分区，固定 compal-cat-q10-nand-v1 布局。\n底包含本台设备的引导、基带、身份及校准，仅用于这台 Q10。\n需要格式化恢复时，仍按既有流程，只处理 0x0 + 0x3ff00000；最后 1 MiB BBT 保留。\n\nUSB 后台/SSH 192.168.77.1；Wi-Fi 后台 192.168.78.1 / 192.168.79.1。\nroot password；Wi-Fi 12345678；SSID CAT-Q10-5G / CAT-Q10-2.4G；CN；APN cbnet。\n服务→APN 设置：四大运营商预设或手填，保存应用后重拨。\n服务→频段与小区控制：频段复选框、邻区一键锁定、恢复原频段、解除锁定。\n控制修改会重新注册，自动重拨可能需要几十秒；保留 USB 管理连接。\n蜂窝概览四项信号进度条及 QCI/5QI、AMBR DL/UL；5G SA 显示实际 5QI。\n基带未提供 RSSI、QoS 或 CA 时显示未报告，不使用旧值冒充当前值。\nCPU 温度与电池块已接新驱动，首次上板后验证。\nRT9467 仅写 ADC 转换请求，不改充电策略、限压、限流或温度保护。\n电池电量按备份电压曲线估算；无有效 NTC 则不显示虚构温度。\n新增内核/传感器/无线速率修复已编译和签名，尚未刷入本机验证。\n其余中文、主题、Passwall/OpenClash/WireGuard/EasyTier/FRP 与依赖保留。\n',encoding='utf-8-sig')
with zipfile.ZipFile(dest.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p in sorted(dest.rglob('*')):
  if p.is_file():z.write(p,dest.name+'/'+p.relative_to(dest).as_posix())
with zipfile.ZipFile(dest.with_suffix('.zip')) as z:assert z.testzip() is None
print(json.dumps({'directory':str(dest),'zip':str(dest.with_suffix('.zip')),'zip_MiB':round(dest.with_suffix('.zip').stat().st_size/1048576,1),'rootfs_sha256':sha(rootfs),'partitions':44,'update':['boot_a','boot_b','rootfs_a']},ensure_ascii=False,indent=2))
