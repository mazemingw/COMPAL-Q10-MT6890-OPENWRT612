"""Release SDK3 only after fresh-boot SuperSpeed and battery evidence exists."""
from pathlib import Path
import copy,csv,hashlib,json,shutil,xml.etree.ElementTree as E,zipfile
R=Path(__file__).resolve().parents[1];base=Path('C:/q10-openwrt-product2-fix1-20261213');dest=Path('C:/q10-openwrt-sdk3-20261213')
proof=json.loads((R/'evidence/sdk3/postboot.json').read_text())
assert proof['usb_current_speed'] in ['super-speed','super-speed-plus'],proof
assert proof['battery_available'] and proof['i2c_driver']=='q10-i2c-sdk',proof
assert not dest.exists(),'Never overwrite an earlier release'
layout=json.loads((R/'layouts/compal-cat-q10-nand-v1.json').read_text())
tree=E.parse(base/'scatter-full.xml').getroot();parts=tree.findall('./storage_type/partition_index')
assert len(parts)==45 and len(layout['partitions'])==44
boot=R/'out/sdk3-signed/boot-q10-sdk3-usb3-signed.img';rootfs=R/'out/sdk3-kernel/rootfs-sdk3-final.ubi'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
assert sha(boot)=='b84bfc24feb9776e313fff4e407fc293157ac44201dd63255dda4de5f7c5ae87'
assert sha(rootfs)=='0349fbd0e3f1043ec59d2ac4c87a5cbbf2863a552785fb0dfd4bc749299cb555'
for folder in ['images','audit']:(dest/folder).mkdir(parents=True)
rows=[]
for part,item in zip(parts[:-1],layout['partitions']):
 name=part.findtext('partition_name')
 assert (name,int(part.findtext('physical_start_addr'),16),int(part.findtext('partition_size'),16))==(item['name'],item['offset'],item['bytes'])
 source=base/part.findtext('file_name');filename=source.name
 if name in ['boot_a','boot_b']:source=boot;filename=boot.name
 if name=='rootfs_a':source=rootfs;filename='rootfs-a-sdk3-478MiB.img'
 target=dest/'images'/filename
 if not target.exists():
  shutil.copyfile(source,target)
  if name=='rootfs_a':
   count=item['bytes']-target.stat().st_size;assert count>=0
   with target.open('ab') as f:
    while count:n=min(count,1048576);f.write(b'\xff'*n);count-=n
 assert target.stat().st_size<=item['bytes']
 part.find('file_name').text=target.relative_to(dest).as_posix();part.find('is_download').text='true'
 rows.append(dict(index=item['index'],name=name,offset=hex(item['offset']),bytes=item['bytes'],file=target.relative_to(dest).as_posix()))
for name in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd','layout-v1.json']:shutil.copyfile(base/name,dest/name)
def xml(t,p):E.indent(t);E.ElementTree(t).write(p,encoding='utf-8',xml_declaration=True)
for mode,count in [('full',44),('update',3)]:
 t=copy.deepcopy(tree)
 if mode=='update':
  for p in t.findall('./storage_type/partition_index'):
   if p.findtext('partition_name') not in ['boot_a','boot_b','rootfs_a']:p.find('is_download').text='false';p.find('file_name').text='NONE'
 selected=[p for p in t.findall('./storage_type/partition_index') if p.findtext('is_download')=='true'];assert len(selected)==count
 for p in selected:assert (dest/p.findtext('file_name')).is_file()
 xml(t,dest/('scatter-'+mode+'.xml'))
 f=E.parse(base/'flash-update.xml').getroot();f.find('dagent').text=str(dest/'DA_Q10_FULL_RECOVERY.bin');f.find('scatter').text=str(dest/('scatter-'+mode+'.xml'));xml(f,dest/('flash-'+mode+'.xml'))
with (dest/'partitions-v1.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for source in [R/'evidence/sdk3/postboot.json',R/'evidence/sdk3/ims-sms-ui-live.json',R/'out/sdk3-signed/packing-verification.json']:
 shutil.copyfile(source,dest/'audit'/source.name)
(dest/'README.txt').write_text('COMPAL CAT Q10 SDK3，固定 v1 44 分区布局，仅用于本台设备（包含本机身份/校准）。\n常规更新：SPFT flash-update.xml，Download Only，boot_a、boot_b、rootfs_a；根配置会重置。\n完整恢复：flash-full.xml；保持原固定布局和最后1MiB BBT。\nroot password；无线12345678；CAT-Q10-5G / CAT-Q10-2.4G；USB192.168.77.1。\n本次集成：服务→短信收发（中文发送、SIM收件箱、长短信合并、最近50条发送记录），IMS语音/短信自启动，右上角RAT/信号/RSRP、IMS、短信、电池描边按钮。IMS来电接听、中文短信双向收发已由用户确认。\nRT9467电池I2C：SDK MCU中断路由、APDMA同步及IMPE时钟；不改充电保护。电量按电压估算，未知电芯NTC不伪造。\nUSB3：U3 PHY、原厂efuse、SuperSpeed gadget；实机协商及冷启动电池结果见audit/postboot.json。USB3物理速率5Gbps，应用吞吐量需另测。\n原有中文、时区、双频Wi-Fi、APN/频段/小区/AT工具、IPv6、TUN/WireGuard、Design/Argon、Passwall/OpenClash、EasyTier、frpc/frps保留。\n',encoding='utf-8-sig')
(dest/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.relative_to(dest).as_posix()+'\n' for p in sorted(dest.rglob('*')) if p.is_file()))
with zipfile.ZipFile(dest.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p in sorted(dest.rglob('*')):
  if p.is_file():z.write(p,dest.name+'/'+p.relative_to(dest).as_posix())
print(json.dumps({'directory':str(dest),'zip':str(dest.with_suffix('.zip')),'partitions':44,'layout':'v1'},ensure_ascii=False))
