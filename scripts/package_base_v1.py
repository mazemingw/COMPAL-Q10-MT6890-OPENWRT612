"""Package the booted Q10 baseline against the frozen NAND layout. No flashing."""
from pathlib import Path
import argparse,copy,csv,hashlib,json,shutil,xml.etree.ElementTree as E,zipfile
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('C:/q10-openwrt-base1-20261213'));a=p.parse_args();stage=a.output
full=Path('C:/q10-openwrt-full-repart1-20261213')
layout_file=ROOT/'layouts/compal-cat-q10-nand-v1.json';layout=json.loads(layout_file.read_text())
assert len(layout['partitions'])==44
for n in ['images','audit']:(stage/n).mkdir(parents=True,exist_ok=True)

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()

def xml(t,p):E.indent(t);E.ElementTree(t).write(p,encoding='utf-8',xml_declaration=True)

boot=ROOT/'out/repartition3-signed/boot-q10-repart3-countfix-signed.img'
assert sha(boot)=='c17efe9fb6c2da648c427ec208d7ddf17266ddf1b0ff21563e2718ab692404d7'
live=(ROOT/'evidence/base-v1/live/boot-and-root-identity.txt').read_text()
assert live.count('c17efe9fb6c2da648c427ec208d7ddf17266ddf1b0ff21563e2718ab692404d7')==2
tree=E.parse(full/'scatter-full-repartition.xml').getroot();parts=tree.findall('./storage_type/partition_index');rows=[]
for p,expect in zip(parts[:-1],layout['partitions']):
 name=p.findtext('partition_name');offset=int(p.findtext('physical_start_addr'),16);size=int(p.findtext('partition_size'),16)
 assert (name,offset,size)==(expect['name'],expect['offset'],expect['bytes'])
 source=full/Path(p.findtext('file_name'))
 filename=name+'.img'
 if name in ['boot_a','boot_b']:source=boot;filename='boot-base1-signed.img'
 if name in ['preloader','preloader_backup']:filename='preloader-q10-exact.bin'
 if name=='rootfs_a':filename='rootfs-a-base1-478MiB.img'
 dest=stage/'images'/filename
 if not any(x['file']==str(dest.relative_to(stage)) for x in rows):shutil.copyfile(source,dest)
 assert dest.stat().st_size<=size
 p.find('file_name').text=str(dest.relative_to(stage));p.find('is_download').text='true'
 rows.append(dict(index=expect['index'],name=name,offset=hex(offset),bytes=size,file=str(dest.relative_to(stage))))
assert len(parts)==45 and len(rows)==44
shutil.copyfile(full/'DA_Q10_FULL_RECOVERY.bin',stage/'DA_Q10_FULL_RECOVERY.bin');shutil.copyfile(full/'flash.xsd',stage/'flash.xsd')
shutil.copyfile(layout_file,stage/'layout-v1.json')
for mode in ['full','boot-only']:
 t=copy.deepcopy(tree)
 if mode=='boot-only':
  for p in t.findall('./storage_type/partition_index'):
   if p.findtext('partition_name') not in ['boot_a','boot_b']:p.find('is_download').text='false';p.find('file_name').text='NONE'
 xml(t,stage/('scatter-'+mode+'.xml'))
 f=E.parse(full/'flash-full-repartition.xml').getroot();f.find('dagent').text=str(stage/'DA_Q10_FULL_RECOVERY.bin');f.find('scatter').text=str(stage/('scatter-'+mode+'.xml'));xml(f,stage/('flash-'+mode+'.xml'))
with (stage/'partitions-v1.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['index','name','offset','bytes','file']);w.writeheader();w.writerows(rows)
for name in ['baseline-state.txt','boot-and-root-identity.txt','ui-radio-notes.txt','settings-current.tar.gz']:
 source=ROOT/'evidence/base-v1/live'/name
 if source.exists():shutil.copyfile(source,stage/'audit'/name)
shutil.copyfile(ROOT/'DEVELOPMENT-BACKLOG.md',stage/'后续开发清单.md')
files={p.relative_to(stage).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in (stage/'images').iterdir()}
files['DA_Q10_FULL_RECOVERY.bin']=dict(bytes=(stage/'DA_Q10_FULL_RECOVERY.bin').stat().st_size,sha256=sha(stage/'DA_Q10_FULL_RECOVERY.bin'))
report=dict(release='Q10-BASE1-20261213',layout_id=layout['id'],layout_sha256=sha(layout_file),partition_count=44,root_mtd=43,root_partition_bytes=501219328,root_filesystem='UBIFS rw',live_root_filesystem_MiB=412.4,live_root_free_MiB=396.9,boot_a_and_boot_b_match_packaged_image=True,boot_image_sha256=sha(boot),hardware_status='user confirmed successful REPART3 boot; direct USB SSH read verified root mount and 44 MTD entries',rootfs_provenance='clean initial rootfs from full-repart1 with unchanged defaults; current settings archived separately when available',contains_private_device_data=True,files=files,known_issues=['5GHz AP not active; interface exists','LuCI translations/themes/plugins and wireless integration incomplete','modem management/status and IPv6 integration pending','CPUFreq sysfs interface absent','new bad-block persistence not implemented'])
(stage/'manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
(stage/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()),encoding='utf-8')
(stage/'底包说明.txt').write_text('''COMPAL CAT Q10 开发底包 BASE1 / 闪存布局 v1

后续版本固定使用 compal-cat-q10-nand-v1；44 个数据分区，mtd43=rootfs_a。
rootfs_a：0x22080000 + 0x1de00000，478 MiB。UBIFS 实测文件系统约 412.4 MiB。
分区地址、大小、名称、索引见 layout-v1.json / partitions-v1.csv，后续功能开发保持不变。

本底包已合入成功启动的 REPART3 内核。SSH 读回 A/B boot 哈希均与包内镜像相同。
根镜像使用干净的初始默认配置；audit 内配置备份不自动应用。
已确认 UBIFS rw、44 分区注册、MD1 Ready；不把 5GHz 和完整网络功能标为通过。
本包仍有 5GHz、界面、插件、IPv6 等待修复项，详见后续开发清单.md。

完整初刷/恢复：加载 flash-full.xml，44 项全部选中，已有分区表使用 Firmware Upgrade。
已按指定范围格式化且没有 PMT 时，用 Download Only，44 项全部选中。
手动格式化范围：NAND 起始 0x0，长度 0x3ff00000；保留最后 1 MiB 坏块表区。
仅更新内核：flash-boot-only.xml，Download Only，默认 boot_a/boot_b 两项。
先点击下载等待，再让设备进入下载端口。原电池接好，USB 数据端口交给 Windows。
现有系统已运行时无需为了保存底包再次刷机。

USB 后台：192.168.77.1；Wi-Fi 后台 192.168.78.1 / 192.168.79.1。
root 密码 password；无线密码 12345678；APN cbnet。
uname 保留已验证模块 ABI：6.12.118-q10-openwrt-store1。
完整写入会重置根文件系统及配置，后续升级保配置流程另行实现。
包内含本机身份、校准数据及可选配置快照，仅用于本台 Q10。
实验 NAND 写驱动新增坏块标记尚未实现。
''',encoding='utf-8-sig')
for mode,count in [('full',44),('boot-only',2)]:
 t=E.parse(stage/('scatter-'+mode+'.xml'));selected=[p for p in t.findall('./storage_type/partition_index') if p.findtext('is_download')=='true'];assert len(selected)==count
 assert all(not Path(p.findtext('file_name')).is_absolute() and (stage/Path(p.findtext('file_name'))).is_file() for p in selected)
with zipfile.ZipFile(stage.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p in sorted(stage.rglob('*')):
  if p.is_file():z.write(p,stage.name+'/'+p.relative_to(stage).as_posix())
(ROOT/'evidence/base-v1/package.json').write_text(json.dumps(dict(directory=str(stage),archive=str(stage.with_suffix('.zip')),archive_bytes=stage.with_suffix('.zip').stat().st_size,archive_sha256=sha(stage.with_suffix('.zip')),layout_id=layout['id'],boot_sha256=sha(boot)),indent=2)+'\n')
print('BASE1 READY:',stage);print('ZIP:',stage.with_suffix('.zip'));print('Layout:',layout['id'],'44 partitions; current boot image verified')
