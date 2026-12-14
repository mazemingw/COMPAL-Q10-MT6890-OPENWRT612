"""Make a device-specific SPFT repartition trial and reverse migration package.

Never launches the flash tool or accesses Q10. PMT is updated by Firmware
Upgrade/FLASH-UPDATE, not by writing a guessed PMT binary from Linux.
"""
from pathlib import Path
import copy,gzip,hashlib,json,shutil,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
STAGE=Path('C:/q10-openwrt-repart1-20261213')
FW=ROOT.parent/'guanfang-yuanbanbao/BM1R1A.GLO_023.040'
BACKUP=ROOT/'evidence/preflash/20261211-212808'
PLAN=json.loads((ROOT/'evidence/repartition/proposal.json').read_text(encoding='utf-8'))
BACK={p['name']:p for p in json.loads((BACKUP/'manifest.json').read_text())['partitions']}
MOVED={p['name']:p for p in PLAN['relocated_partitions']}
for name in ['images','recovery','logs','da-backup','audit']:(STAGE/name).mkdir(parents=True,exist_ok=True)

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()

def unpack(name,dest):
 b=BACK[name]
 with gzip.open(BACKUP/b['file'],'rb') as src,dest.open('wb') as dst:shutil.copyfileobj(src,dst,1048576)
 assert dest.stat().st_size==b['bytes'] and digest(dest)==b['sha256'],name

def xml(tree,path):
 ET.indent(tree);ET.ElementTree(tree).write(path,encoding='utf-8',xml_declaration=True)

for name,p in MOVED.items():unpack(name,STAGE/'images'/(name+'.img'))
signed=ROOT/'out/repartition1-signed'
packing=json.loads((signed/'packing-verification.json').read_text())
boot=STAGE/'images/boot-q10-openwrt-repart1-signed.img'
shutil.copyfile(signed/packing['candidate'],boot)
assert digest(boot)==packing['candidate_sha256']
root=STAGE/'images/rootfs-a-openwrt-478MiB.img'
with (ROOT/'out/repartition1/rootfs.ubi').open('rb') as src,root.open('wb') as dst:
 shutil.copyfileobj(src,dst,1048576)
 remain=PLAN['consolidated_partition']['bytes']-dst.tell()
 while remain:
  count=min(remain,1048576);dst.write(b'\xff'*count);remain-=count
assert root.stat().st_size==501219328
# Fill the whole target partition so old B-slot/user_data UBI headers cannot
# survive in the tail and cause an image-sequence conflict at UBI attach.
for name in ['rootfs_a','rootfs_b']:unpack(name,STAGE/'recovery'/(name+'-original.img'))
current=ROOT/'evidence/repartition/current-user-data-backup.json'
metadata=json.loads(current.read_text())
with gzip.open(ROOT/'evidence/repartition/user-data-current.bin.gz','rb') as src,(STAGE/'recovery/user-data-original.img').open('wb') as dst:shutil.copyfileobj(src,dst,1048576)
assert digest(STAGE/'recovery/user-data-original.img')=='b047b9aecc36938405a03cdb14eb3922a58f52be38b74f56be848873490eb044'
restore_boot=STAGE/'recovery/boot-q10-tested-store1-restore.img'
shutil.copyfile(Path('C:/q10-openwrt-store1-20261213/boot-q10-openwrt-store1-signed.img'),restore_boot)
for name in ['DA_BR.bin','flash.xsd']:shutil.copyfile(FW/'download_agent'/name,STAGE/name)
assert digest(STAGE/'DA_BR.bin')=='f5e7668a0dc481ca67a974ae29449996c4806965c3c7fdeedeb38cd1a03c295c'

def selected(p,path):
 # SPFT V6 always prepends the scatter directory to image file_name.
 p.find('file_name').text=str(path.relative_to(STAGE))
 p.find('is_download').text='true'
 p.find('is_upgradable').text='true'
 p.find('type').text='NORMAL_ROM'  # ECC-corrected main-area images, not YAFFS OOB images.
 p.find('operation_type').text='UPDATE'

forward=ET.parse(ROOT/'out/repartition-draft/DRAFT-scatter-NO-DOWNLOAD.xml').getroot()
reverse=ET.parse(FW/'MT6890_openwrt_scatter.xml').getroot()
for tree,mode in [(forward,'repartition'),(reverse,'restore-original-layout')]:
 for p in tree.findall('./storage_type/partition_index'):
  name=p.findtext('partition_name')
  p.find('is_download').text='false';p.find('file_name').text='NONE';p.find('is_upgradable').text='false'
  if name in MOVED:selected(p,STAGE/'images'/(name+'.img'))
  if name=='boot_a':selected(p,boot if mode=='repartition' else restore_boot)
  if name=='rootfs_a':selected(p,root if mode=='repartition' else STAGE/'recovery/rootfs_a-original.img')
  if mode!='repartition' and name=='rootfs_b':selected(p,STAGE/'recovery/rootfs_b-original.img')
  if mode!='repartition' and name=='user_data':
   selected(p,STAGE/'recovery/user-data-original.img');p.find('partition_size').text='0xde00000'
 scatter=STAGE/('scatter-'+mode+'.xml');xml(tree,scatter)
 flash=ET.parse(FW/'download_agent/flash.xml').getroot()
 flash.find('dagent').text=str(STAGE/'DA_BR.bin');flash.find('scatter').text=str(scatter)
 xml(flash,STAGE/('flash-'+mode+'.xml'))

 forward_check=mode=='repartition'
 parts=tree.findall('./storage_type/partition_index');last=0;names=[]
 for p in parts:
  name=p.findtext('partition_name')
  if name=='pmt':continue
  at=int(p.findtext('physical_start_addr'),16);size=int(p.findtext('partition_size'),16)
  assert at==last and at%262144==0 and size%262144==0,name
  last=at+size
  if p.findtext('is_download')=='true':
   relative=Path(p.findtext('file_name'));assert not relative.is_absolute()
   file=STAGE/relative;assert file.is_file() and file.stat().st_size<=size,(name,size)
   names.append(name)
 assert last==0x3fe80000 and len(parts)==(45 if forward_check else 47)
 assert len(names)==(18 if forward_check else 20),names
 assert not set(names)&{'preloader','preloader_backup','proinfo','misc','para','protect','nvdata','nvram','seccfg','boot_para','pmt'}
 # Explicit command configuration: V6's FLASH-UPDATE is Firmware Upgrade.
 config=ET.parse(Path('C:/q10-openwrt-store1-20261213/console-readback.xml')).getroot()
 connection=config.find('./general/connect-args')
 connection.find('flash-xml').text=str(STAGE/('flash-'+mode+'.xml'))
 connection.find('da-file').text=str(STAGE/'DA_BR.bin')
 config.find('./general/log-info').set('log_path',str(STAGE/'logs'))
 commands=config.find('commands');commands.clear()
 command=ET.SubElement(commands,'FLASH-UPDATE',version='2.0',path_separator='\\')
 ET.SubElement(command,'source-file',version='1.0',file_type='LOCAL_FILE',file_name=str(scatter))
 ET.SubElement(command,'backup_folder').text=str(STAGE/'da-backup')
 lst=ET.SubElement(command,'flash_list')
 for name in names:ET.SubElement(lst,'pt',name=name)
 xml(config,STAGE/('console-'+mode+'.xml'))

for name in ['packing-verification.json']:
 shutil.copyfile(signed/name,STAGE/'audit'/name)
for name in ['nand-write-trial-fixed.txt','nand-write-restore-fixed.txt']:
 shutil.copyfile(ROOT/'evidence/repartition'/name,STAGE/'audit'/name)
for name in ['qemu-placement-test.json','qemu-placement.log']:
 shutil.copyfile(ROOT/'out/repartition1'/name,STAGE/'audit'/name)
files={p.relative_to(STAGE).as_posix():dict(bytes=p.stat().st_size,sha256=digest(p)) for folder in ['images','recovery'] for p in (STAGE/folder).iterdir() if p.is_file()}
record=dict(status='prepared_for_first_repartition_hardware_trial',device_repartitioned=False,first_repartition_boot_tested=False,root_partition_bytes=501219328,root_partition_offset='0x22080000',root_partition_end='0x3fe80000',boot_sha256=digest(boot),rootfs_compact_sha256=digest(ROOT/'out/repartition1/rootfs.ubi'),rootfs_full_sha256=digest(root),nand_program_read_restore_passed=True,protected_prefix_not_selected=True,bbt_not_selected=True,contains_private_device_data=True,operation='Firmware Upgrade / FLASH-UPDATE; DA updates PMT',known_limitations=['new bad-block marking is not implemented in the experimental Linux writer','B-slot vendor rootfs removed; B is not a complete boot fallback','DA repartition and direct UBIFS root boot await this physical trial'],files=files)
(STAGE/'manifest.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
(STAGE/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()),encoding='utf-8')
readme='''Q10 REPART1：合并 rootfs_a、rootfs_b、user_data 为连续 478 MiB 根分区

这是首次上板重排试验包；已编译、签名，并完成真实 NAND 单块擦写/读回/恢复。
新 PMT 迁移和直接 UBIFS 根启动尚待本次实机验证。

刷入：
1. SP Flash Tool v6.2124，加载本目录 flash-repartition.xml。
2. 选择 Firmware Upgrade（固件升级）。本次需要 DA 更新 PMT，不能沿用“仅 boot_a”。
3. 默认应选中 18 项：boot_a、16 个迁移分区、末尾的 rootfs_a。
   preloader/preloader_backup、nvram/nvdata/protect、PMT 不作为镜像下载项。
   PMT 由固件升级流程按 scatter 生成；不要直接把 pmt-original.bin 写进去。
4. 先点下载等待，再按已验证的方式让 Q10 进入下载端口。原电池接好，USB-C 数据线接电脑。
   TTL：921600、8N1、无流控，保留从下载代理到开机的完整日志。
5. 完成后启动，等待约 60–90 秒。USB 192.168.77.1；双频热点应自动恢复。
   root：password；无线：12345678；APN：cbnet。
   Wi-Fi 后台：192.168.78.1（2.4G）、192.168.79.1（5G）。
6. 进入 SSH 后执行：df -h /；grep ' / ' /proc/mounts；cat /proc/mtd。
   成功标准：根为 ubi0:rootfs / ubifs rw，rootfs_a 长度 0x1de00000；没有独立 rootfs_b/user_data。
   创建 /root/persist-check 后 sync 并重启，确认文件还在，再确认双频热点和 5G 上网。

本次会覆盖原两个 rootfs 和 user_data。B 槽原厂系统不再提供完整回退。
新根镜像填满 478 MiB（尾部 FF），用于清除旧 UBI 标记；请勿用 19 MiB 紧凑镜像替换它。
不要用 LuCI 固件升级页面刷这个分区重排包。
如果固件升级报缺文件、必须选全分区或其他错误，保留报错和 TTL 日志，不要改成 Format All。
提供 console-repartition.xml（FLASH-UPDATE）供需要控制台方式时使用；未自动运行。

恢复旧表及旧系统：
加载 flash-restore-original-layout.xml，仍选择 Firmware Upgrade，默认 20 项。
它按旧地址恢复 16 个迁移分区、两个原 rootfs、最近备份的 user_data，并恢复已上板的 STORE1 boot_a。
恢复包使用本机备份，包含身份和校准数据，仅用于本台 Q10。

布局：
0x00000000–0x15580000：A 槽启动/基带和前部数据地址不变。
0x15580000–0x22080000：迁移后的 B 槽组件、persist_data、loader_ext_a/b、oeminfo。
0x22080000–0x3fe80000：rootfs_a，0x1de00000，478 MiB，单 UBI / UBIFS 可写根。
0x3fe80000–0x40000000：PMT 和 BBT 保留区。

说明：Linux 仍需挂载根文件系统；这里的根空间来自一个连续分区，没有外挂 data 或 overlay 扩容。
实验 NAND 驱动已验证正常页写和块擦除，新增坏块持久标记尚未实现。
'''
(STAGE/'刷机说明.txt').write_text(readme,encoding='utf-8-sig')
print(json.dumps({k:v for k,v in record.items() if k!='files'},indent=2))
print('Bundle:',STAGE)
