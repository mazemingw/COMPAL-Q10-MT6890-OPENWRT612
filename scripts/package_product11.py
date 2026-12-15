"""Package the signed OTG kernel and the verified Q10 SS root. No device I/O."""
from pathlib import Path
import hashlib, json, shutil, xml.etree.ElementTree as ET
from mtk_boot import audit_boot_data
R=Path(__file__).resolve().parents[1]
D=Path('C:/q10-openwrt-product11-20261215')
base=Path('C:/q10-openwrt-product9-20261215')
v=R/'out/q10-vbus-compare'
b=R/'out/sdk3-usb3otg/boot-q10-sdk3-usb3otg-signed.img'
u=R/'out/p11/rootfs-p11.ubi'
L=R/'layouts/compal-cat-q10-nand-v1.json'
layout=json.loads(L.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(b)=='0e09c3f4e12e01d85b42f426151b20cb6155c3bebafd9365bdd3243d78568bcd'
audit=audit_boot_data(b.read_bytes(),b.name)
assert audit['header_hash_valid'] and audit['mkbootimg_id_valid']
assert sha(u)=='b589db5fb1dc59fc9db5377fe23a115f89d69482a514a632daabb2c485a744d7'
assert sha(v/'mtu3.ko')=='c19aa22c1e53e338dc384eb882a75c3c516572a7a56d89e840640ec45c5c8e6e'
with u.open('rb') as f:
 while blk:=f.read(layout['eraseblock_bytes']):
  assert len(blk)==262144 and blk[:4]==b'UBI#'
img='images/boot-q10-product11-signed.img'
root='images/rootfs-q10-product11.ubi'
select={'boot_a':img,'boot_b':img,'rootfs_a':root}
tree=ET.parse(base/'scatter-update.xml')
parts=tree.findall('./storage_type/partition_index')
assert len(parts)==45 and len(layout['partitions'])==44
for p,e in zip(parts,layout['partitions']):
 assert p.get('name')=='SYS'+str(e['index']) and p.findtext('partition_name')==e['name']
 assert all(int(p.findtext(k),16)==e['offset'] for k in ('physical_start_addr','linear_start_addr'))
 assert int(p.findtext('partition_size'),16)==e['bytes']
assert parts[-1].findtext('partition_name')=='pmt' and parts[-1].findtext('operation_type')=='RESERVED'
assert not D.exists()
(D/'images').mkdir(parents=True)
why=D/'USB3'
why.mkdir()
for s,target in [(b,D/img),(u,D/root),(L,D/L.name)]:
 shutil.copyfile(s,target);assert sha(s)==sha(target)
for p in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:
 shutil.copyfile(base/p,D/p)
for s in [R/'USB3-ROOT-CAUSE.md',R/'port/sdk3/mtu3-q10-ss-vbus.patch',v/'live.SHA256SUMS',*[(R/'evidence/sdk3/usb-compare'/n) for n in ('vbus-success.log','host19.txt','http.txt','saved.log')]]:
 shutil.copyfile(s,why/s.name)
for p in parts:
 name=p.findtext('partition_name')
 p.find('file_name').text=select.get(name,'NONE')
 p.find('is_download').text='true' if name in select else 'false'
tree.write(D/'scatter-update.xml',encoding='utf-8',xml_declaration=True)
ft=ET.parse(base/'flash-update.xml')
ft.find('dagent').text=str(D/'DA_Q10_FULL_RECOVERY.bin')
ft.find('scatter').text=str(D/'scatter-update.xml')
ft.write(D/'flash-update.xml',encoding='utf-8',xml_declaration=True)
ft=ET.parse(D/'flash-update.xml')
assert Path(ft.findtext('dagent')).is_file()
chosen={}
for p in ET.parse(ft.findtext('scatter')).findall('./storage_type/partition_index'):
 if p.findtext('is_download')=='true':
  n=p.findtext('partition_name');rel=p.findtext('file_name')
  assert not Path(rel).is_absolute() and (D/rel).stat().st_size<=int(p.findtext('partition_size'),16)
  chosen[n]=rel
assert chosen==select
report=dict(release='PRODUCT11',layout=layout['id'],selected=chosen,signature=audit,rootfs_sha256=sha(u),rootfs_bytes=u.stat().st_size,mtu3_sha256=sha(v/'mtu3.ko'),contains_private_device_data=True,hotload_verified=True,cold_boot_verified=False,live_voice_verified=False,ntc_live_verified=True,sms_badge_test="synthetic")
(D/'packing-verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
(D/'README.txt').write_text("""COMPAL CAT Q10 · PRODUCT11 · 2026-12-15
本机专用，含本机基带数据，请勿分享。当前机器已在线更新，无需重刷。
浏览器通话为实验功能，尚未确认真实通话双向声音。测试方法见 PRODUCT11.md。
此更新包适用于已经重排的 44 分区 v1 布局。不能用于原厂布局或空白 NAND。
如需重装，将目录保留在 C:\\q10-openwrt-product11-20261215。
SP Flash Tool 加载 flash-update.xml，选择 Download Only，仅 boot_a、boot_b、rootfs_a。
不要格式化或改动其他分区。重刷 rootfs_a 会覆盖设备上的现有配置和模块备份。
沿用 PRODUCT8 已签名 OTG 内核，配套 6.12.118-q10-openwrt-product2 模块。
启动前连接电脑 USB3 数据口。RNDIS 管理地址 192.168.77.1。
USB 修复、验证依据、回退行为及限制见 USB3/USB3-ROOT-CAUSE.md。
实机已验证模块热加载。整包已解包和校验，未做刷写冷启动测试。
""",encoding='utf-8-sig')
shutil.copyfile(R/'PRODUCT11.md',D/'PRODUCT11.md')
shutil.copyfile(R/'out/p11/live11.SHA256SUMS',D/'modules.sha256')
shutil.copyfile(R/'out/p11/overlay.sha256',D/'overlay.sha256')
sums=D/'SHA256SUMS'
sums.write_text(''.join(sha(p)+'  '+p.relative_to(D).as_posix()+'\n' for p in sorted(D.rglob('*')) if p.is_file() and p!=sums))
for l in sums.read_text().splitlines():
 h,n=l.split('  ',1);assert sha(D/n)==h
print(D,chosen,sha(u))
