from pathlib import Path
import shutil,xml.etree.ElementTree as E,json,hashlib
R=Path(__file__).resolve().parents[1];base=Path('C:/q10-openwrt-product2-fix1-20261213');dest=Path('C:/q10-sdk3-usb3-trial-20261213')
assert not dest.exists(),'Do not overwrite a previous trial'
(dest/'images').mkdir(parents=True)
boot=R/'out/sdk3-signed/boot-q10-sdk3-usb3-signed.img';target=dest/'images'/boot.name;shutil.copyfile(boot,target)
for name in ['DA_Q10_FULL_RECOVERY.bin','flash.xsd']:shutil.copyfile(base/name,dest/name)
scatter=E.parse(base/'scatter-update.xml').getroot()
for p in scatter.findall('./storage_type/partition_index'):
 selected=p.findtext('partition_name')=='boot_a'
 p.find('is_download').text='true' if selected else 'false'
 p.find('file_name').text='images/'+boot.name if selected else 'NONE'
assert len([p for p in scatter.findall('./storage_type/partition_index') if p.findtext('is_download')=='true'])==1
E.indent(scatter);E.ElementTree(scatter).write(dest/'scatter-boot-a.xml',encoding='utf-8',xml_declaration=True)
flash=E.parse(base/'flash-update.xml').getroot();flash.find('dagent').text=str(dest/'DA_Q10_FULL_RECOVERY.bin');flash.find('scatter').text=str(dest/'scatter-boot-a.xml')
E.indent(flash);E.ElementTree(flash).write(dest/'flash-boot-a.xml',encoding='utf-8',xml_declaration=True)
shutil.copyfile(R/'out/sdk3-signed/packing-verification.json',dest/'packing-verification.json')
(dest/'README.txt').write_text('USB3 实机验证启动镜像。当前设备已在线安装配套短信/IMS/状态栏/I2C 修复。\nSP Flash Tool 加载 flash-boot-a.xml，Download Only，仅 boot_a。不要格式化，不刷 rootfs。\n启动后 USB 和 Wi-Fi 应自动恢复；root password，无线 12345678。\n此文件不是已验证的 USB3 正式完整底包；需读取 UDC current_speed 及 Windows 枚举速度后再生成正式包。\n',encoding='utf-8-sig')
print(json.dumps({'flash':str(dest/'flash-boot-a.xml'),'boot_sha256':hashlib.sha256(boot.read_bytes()).hexdigest()},ensure_ascii=False))
