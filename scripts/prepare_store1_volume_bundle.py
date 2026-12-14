"""Prepare later user_data initialization and exact restore files; no device IO."""
from pathlib import Path
import xml.etree.ElementTree as ET
import copy,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
stage=Path('C:/q10-openwrt-store1-20261213')
dest=stage/'persistent-volume';dest.mkdir(exist_ok=True)
out=ROOT/'out/openwrt-store1'
data=(out/'user-data-q10-overlay.ubi').read_bytes()
assert data[:4]==b'UBI#' and len(data)<0xde00000
data+=bytes([255])*(0xde00000-len(data))
(dest/'user-data-q10-overlay-initialize.img').write_bytes(data)
restore=out/'user-data-original-restore.img'
assert restore.stat().st_size==0xde00000
assert hashlib.sha256(restore.read_bytes()).hexdigest()=='d5dad47da6918bc62d06f4d1cfa243d0cbff0f6af1e75ccac24ab73a87aa2c81'
shutil.copyfile(restore,dest/'user-data-original-restore.img')
template=ET.parse(stage/'scatter-readonly.xml').getroot()
checks=[]
for name,file in [('initialize','user-data-q10-overlay-initialize.img'),('restore-original','user-data-original-restore.img')]:
 tree=copy.deepcopy(template);parts=tree.findall('./storage_type/partition_index')
 selected=[p for p in parts if p.findtext('partition_name')=='user_data'];assert len(selected)==1
 p=selected[0]
 assert int(p.findtext('physical_start_addr'),16)==0x32080000
 p.find('is_download').text='true';p.find('file_name').text=str(dest/file)
 scatter=dest/('scatter-'+name+'-user-data.xml');ET.indent(tree);ET.ElementTree(tree).write(scatter,encoding='utf-8',xml_declaration=True)
 flash=ET.parse(stage/'flash-diagnostic-boot-a.xml').getroot();flash.find('scatter').text=str(scatter)
 target=dest/('flash-'+name+'-user-data.xml');ET.indent(flash);ET.ElementTree(flash).write(target,encoding='utf-8',xml_declaration=True)
 actual=[x.findtext('partition_name') for x in ET.parse(scatter).findall('./storage_type/partition_index') if x.findtext('is_download')=='true']
 assert actual==['user_data']
 checks.append(dict(config=str(target),selected_partitions=actual,image=file,image_bytes=(dest/file).stat().st_size,sha256=hashlib.sha256((dest/file).read_bytes()).hexdigest()))
# Keep a return path to the most recent hardware-tested 6.12 kernel as well.
tested=ROOT/'out/openwrt-modem3-trial/boot-q10-openwrt-modem3-signed.img'
assert hashlib.sha256(tested.read_bytes()).hexdigest()=='ea056cd8107c00ff19d183822a4a11ab9ef23b5e1047be7a747a44da4785265f'
shutil.copyfile(tested,stage/'boot-q10-modem3-tested-restore.img')
tree=ET.parse(stage/'scatter-restore-boot-a.xml').getroot()
for p in tree.findall('./storage_type/partition_index'):
 if p.findtext('partition_name')=='boot_a':p.find('file_name').text='boot-q10-modem3-tested-restore.img'
path=stage/'scatter-restore-tested-modem3-boot-a.xml';ET.indent(tree);ET.ElementTree(tree).write(path,encoding='utf-8',xml_declaration=True)
flash=ET.parse(stage/'flash-restore-boot-a.xml').getroot();flash.find('scatter').text=str(path)
ET.indent(flash);ET.ElementTree(flash).write(stage/'flash-restore-tested-modem3-boot-a.xml',encoding='utf-8',xml_declaration=True)
record=dict(prepared_only=True,device_written=False,first_step='boot_a only; original user_data must remain untouched until new kernel validation',later_userdata_operations=checks,original_factory_scatter_layout_preserved=True,bbt_pmt_boot_calibration_not_selected=True)
(dest/'verification.json').write_text(json.dumps(record,indent=2)+'\n')
(dest/'READ-ME-FIRST.txt').write_text('Later storage initialization step.\nFirst validate STORE1 boot, default-disarmed NAND, readback hashes and a bounded write/read/erase trial.\nInitializing user_data replaces the original user_data contents with the Q10 OpenWrt overlay.\nA verified original user_data restore image is included.\nDownload Only; selected user_data only. Never Format All.\nThis package is local and device-specific.\n',encoding='utf-8')
print(json.dumps(record,indent=2))
