"""Build the USB3-fix boot_a trial bundle (never flashes by itself).

Only boot_a is written: the kernel Image is unchanged from the running
Product2/SDK3 root, so the DTB is the sole behavioural change (vusb33 supply).
An original-boot restore bundle is produced alongside it.
"""
from pathlib import Path
import shutil
import xml.etree.ElementTree as E
import json
import hashlib

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-sdk3-usb3fix-20261214')
assert not dest.exists(), 'Do not overwrite a previous trial'
(dest / 'images').mkdir(parents=True)

boot = R / 'out/sdk3-usb3fix/boot-q10-sdk3-usb3fix-signed.img'
restore_src = R / 'evidence/live/boot_a.img'
assert hashlib.sha256(restore_src.read_bytes()).hexdigest() == \
    '612a2a7b0a68ec87967eb2778ba04476eb3e8646751f87cce9843e59cf385440', 'stock boot_a hash'
boot_target = dest / 'images' / boot.name
shutil.copyfile(boot, boot_target)
restore_target = dest / 'images' / 'boot-q10-original-restore.img'
shutil.copyfile(restore_src, restore_target)

for name in ['DA_Q10_FULL_RECOVERY.bin', 'flash.xsd']:
    shutil.copyfile(base / name, dest / name)


def scatter_for(image_name):
    scatter = E.parse(base / 'scatter-update.xml').getroot()
    for p in scatter.findall('./storage_type/partition_index'):
        selected = p.findtext('partition_name') == 'boot_a'
        p.find('is_download').text = 'true' if selected else 'false'
        p.find('file_name').text = 'images/' + image_name if selected else 'NONE'
    selected = [p for p in scatter.findall('./storage_type/partition_index')
                if p.findtext('is_download') == 'true']
    assert len(selected) == 1 and selected[0].findtext('partition_name') == 'boot_a'
    return scatter


def flash_for(scatter_path):
    flash = E.parse(base / 'flash-update.xml').getroot()
    flash.find('dagent').text = str(dest / 'DA_Q10_FULL_RECOVERY.bin')
    flash.find('scatter').text = str(scatter_path)
    return flash


for tag, image, scatter_name, flash_name in [
        ('fix', boot.name, 'scatter-boot-a.xml', 'flash-boot-a.xml'),
        ('restore', restore_target.name, 'scatter-restore-boot-a.xml', 'flash-restore-boot-a.xml')]:
    scatter = scatter_for(image)
    E.indent(scatter)
    scatter_path = dest / scatter_name
    E.ElementTree(scatter).write(scatter_path, encoding='utf-8', xml_declaration=True)
    flash = flash_for(scatter_path)
    E.indent(flash)
    E.ElementTree(flash).write(dest / flash_name, encoding='utf-8', xml_declaration=True)

shutil.copyfile(R / 'out/sdk3-usb3fix/packing-verification.json',
                dest / 'packing-verification.json')
(dest / 'README.txt').write_text(
    'Q10 USB3 电源/PHY 修正试验包（仅 boot_a）。\n'
    'SP Flash Tool 加载 flash-boot-a.xml，Download Only，仅勾选 boot_a。\n'
    '不要格式化，不要刷 rootfs：内核 Image 与当前系统完全相同，只改设备树。\n'
    '本次改动：ssusb 增加 vusb33-supply；MTU3 不再拿到 dummy regulator；\n'
    'U3 PHY 恢复主线初始化（含 RxDetect 定时器）；启动脚本先打开 MT6330\n'
    'VUSB 3.0V LDO。若 15 秒内未枚举，脚本会自动回退 USB2 RNDIS。\n'
    '失败时用 flash-restore-boot-a.xml 原样写回 boot_a。\n'
    'root 密码 password，无线 12345678，USB 管理地址 192.168.77.1。\n',
    encoding='utf-8-sig')

sums = ''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.name + '\n'
               for p in sorted(dest.iterdir()) if p.is_file())
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')

print(json.dumps({
    'flash': str(dest / 'flash-boot-a.xml'),
    'restore': str(dest / 'flash-restore-boot-a.xml'),
    'boot_sha256': hashlib.sha256(boot.read_bytes()).hexdigest(),
    'restore_sha256': hashlib.sha256(restore_src.read_bytes()).hexdigest(),
    'only_partition': 'boot_a',
}, ensure_ascii=False, indent=2))
