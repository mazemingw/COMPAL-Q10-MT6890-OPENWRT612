"""PRODUCT8 boot-only: kernel rebuilt with EXTCON + USB_MTU3_DUAL_ROLE (OTG),
DT switches usb to dr_mode=otg with stock extcon-usb-gpio node.

Kernel Image changed (not just DTB): new config enables CONFIG_EXTCON,
CONFIG_EXTCON_USB_GPIO, CONFIG_USB_XHCI_HCD, CONFIG_USB_MTU3_DUAL_ROLE,
CONFIG_USB_ROLE_SWITCH. The rootfs mtu3.ko must be the matching dual-role
build (deployed live to /lib/q10/mtu3.ko before flashing this boot)."""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E

R = Path(__file__).resolve().parents[1]
base = Path('C:/q10-openwrt-product2-fix1-20261213')
dest = Path('C:/q10-openwrt-product8-bootfix-20261215')
boot_src = R / 'out/sdk3-usb3otg/boot-q10-sdk3-usb3otg-signed.img'
restore_src = R / 'evidence/live/boot_a.img'

assert not dest.exists(), 'Do not overwrite a previous release'
(dest / 'images').mkdir(parents=True)

boot_name = 'boot-q10-product8-signed.img'
restore_name = 'boot-q10-original-restore.img'
for src, name in [(boot_src, boot_name), (restore_src, restore_name)]:
    shutil.copyfile(src, dest / 'images' / name)
for n in ['DA_Q10_FULL_RECOVERY.bin', 'flash.xsd']:
    shutil.copyfile(base / n, dest / n)

# Boot-only: write both boot_a and boot_b, nothing else.
SELECT = {'boot_a': boot_name, 'boot_b': boot_name}
tree = E.parse(base / 'scatter-update.xml')
root = tree.getroot()
for p in root.findall('./storage_type/partition_index'):
    part = p.findtext('partition_name')
    if part in SELECT:
        p.find('is_download').text = 'true'
        p.find('file_name').text = 'images/' + SELECT[part]
    else:
        p.find('is_download').text = 'false'
        p.find('file_name').text = 'NONE'
E.indent(root)
scatter = dest / 'scatter-bootonly.xml'
tree.write(str(scatter), encoding='utf-8', xml_declaration=True)

flash_tree = E.parse(base / 'flash-update.xml')
flash_root = flash_tree.getroot()
flash_root.find('dagent').text = str(dest / 'DA_Q10_FULL_RECOVERY.bin')
flash_root.find('scatter').text = str(scatter)
E.indent(flash_root)
flash_tree.write(str(dest / 'flash-bootonly.xml'), encoding='utf-8', xml_declaration=True)


def sha(x):
    return hashlib.sha256(x.read_bytes() if isinstance(x, Path) else x).hexdigest()

boot = dest / 'images' / boot_name
restore = dest / 'images' / restore_name
packing = json.loads((R / 'out/sdk3-usb3otg/packing-verification.json').read_text())
checks = {
    'boot_sha256': sha(boot),
    'boot_matches_packer': sha(boot) == packing['candidate_sha256'],
    'kernel_sha256': packing['kernel_sha256'],
    'kernel_changed_vs_product7': packing['kernel_sha256'] != '1cbc8ec46bd055a98558bc97c6c50f19816bff2fa74c4eb34a8ed75f00d582fc',
    'nfi_status': packing['nfi_status'],
    'restore_sha256': sha(restore),
    'selected': [p.findtext('partition_name') for p in
                 E.parse(scatter).getroot().findall('./storage_type/partition_index')
                 if p.findtext('is_download') == 'true'],
}
assert checks['selected'] == ['boot_a', 'boot_b'], checks['selected']
assert checks['boot_matches_packer']
assert checks['kernel_changed_vs_product7']
assert boot.stat().st_size == 32 * 1024 * 1024

report = {
    'release': 'PRODUCT8-bootfix',
    'flash': str(dest / 'flash-bootonly.xml'),
    'mode': 'Download Only; boot_a, boot_b only; no rootfs, no format',
    'fix': 'kernel rebuilt with EXTCON+EXTCON_USB_GPIO+USB_XHCI_HCD+USB_MTU3_DUAL_ROLE(+USB_ROLE_SWITCH); DT ssusb dr_mode=otg + stock extcon-usb-gpio (id GPIO40, vbus GPIO42); keeps da_ref+force-mode DTB',
    'checks': checks,
}
(dest / 'packing-verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(dest / 'README.txt').write_text(
    'PRODUCT8 boot-only 修复包（重编内核：OTG + extcon-usb-gpio 角色切换）\n'
    '背景：旧固件 4.19 是 OTG+extcon（EXTCON_USB_HOST=0→切 device）+vendor switch_port_to_device；\n'
    '我们的 6.12 以前是 gadget-only（EXTCON/ROLE_SWITCH/XHCI 都没编）。\n'
    '本包改：内核 config 启用 EXTCON、EXTCON_USB_GPIO、USB_XHCI_HCD、USB_MTU3_DUAL_ROLE、\n'
    'USB_ROLE_SWITCH；DT 加 extcon_usb 节点 + ssusb dr_mode=otg + extcon 引用（原 da_ref/force-mode 保留）。\n'
    '注意：kernel Image 变了（不只是 DTB）。刷 boot 之前 /lib/q10/mtu3.ko 必须先换成新的 dual-role 版\n'
    '（已通过 SSH 在线部署到设备 /lib/q10/mtu3.ko，92064 字节，sha 9e0f46a5…；rootfs 持久化）。\n'
    'SP Flash Tool 加载 flash-bootonly.xml，Download Only，默认仅 boot_a + boot_b。\n'
    '不要格式化、不要刷 rootfs。\n'
    '刷入后请回传：\n'
    '  dmesg | grep -iE "extcon|EXTCON|mtu3|u3p_dis|max_speed|super-speed|high-speed"\n'
    '  cat /sys/class/udc/11201000.usb/state ; cat /sys/class/udc/11201000.usb/current_speed\n'
    '若 15 秒未枚举会自动回退 USB2 RNDIS（192.168.77.1）。\n',
    encoding='utf-8-sig')
sums = ''.join(sha(p.read_bytes()) + '  ' + p.relative_to(dest).as_posix() + '\n'
               for p in sorted(dest.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS')
(dest / 'SHA256SUMS').write_text(sums, encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
