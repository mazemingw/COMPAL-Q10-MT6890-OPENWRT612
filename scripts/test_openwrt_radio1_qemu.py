"""Boot the actual OpenWrt RAM Image on QEMU virt, never on the CPE."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import selectors
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/openwrt-radio1'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--load-pmic-modules', action='store_true')
parser.add_argument('--preset-password', action='store_true')
parser.add_argument('--load-store-modules', action='store_true')
parser.add_argument('--expect-persist-hook', action='store_true')
parser.add_argument('--placement-probe', action='store_true',
                    help='Change only the temporary loader header hint to test 512 KiB misalignment')
parser.add_argument('--output-dir', type=Path, default=OUT)
parser.add_argument('--load-nand-modules', action='store_true',
                    help='Load RO modules in QEMU virt only; this script never contacts hardware')
args = parser.parse_args()
OUT = args.output_dir.resolve()
kernel = OUT / 'Image'
stem = 'qemu'
placement = {}
if args.placement_probe:
    original = kernel.read_bytes()
    data = bytearray(original)
    struct.pack_into('<Q', data, 8, 0x80000)
    folder = OUT / 'qemu-inputs'
    folder.mkdir(exist_ok=True)
    kernel = folder / 'loader-hint-80000.bin'
    kernel.write_bytes(data)
    stem = 'qemu-placement'
    placement = {'temporary_header_text_offset': '0x80000',
                 'original_image_sha256': hashlib.sha256(original).hexdigest(),
                 'only_header_bytes_8_to_15_changed': original[:8] == data[:8] and original[16:] == data[16:]}
command = ['qemu-system-aarch64', '-machine', 'virt,gic-version=3', '-accel', 'tcg',
           '-cpu', 'cortex-a55', '-smp', '4', '-m', '1024', '-nodefaults', '-no-user-config',
           '-display', 'none', '-monitor', 'none', '-serial', 'stdio', '-nic', 'none', '-no-reboot',
           '-kernel', str(kernel),
           '-append', 'console=ttyAMA0,115200 earlycon=pl011,0x09000000 rdinit=/init loglevel=6 panic=-1']
start = time.monotonic()
process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
selector = selectors.DefaultSelector()
selector.register(process.stdout, selectors.EVENT_READ)
log = bytearray()
fixture_hash = subprocess.check_output(["openssl", "passwd", "-6", "-salt", "q10test", "Q10UsbTestOnly123"]).decode().strip()
sent = False
login_sent = None
username_sent = password_sent = False
try:
    while time.monotonic() - start < 120:
        for key, _ in selector.select(0.25):
            chunk = os.read(key.fileobj.fileno(), 65536)
            if chunk:
                log.extend(chunk)
                (OUT / (stem + "-serial-live.log")).write_bytes(log)
            else:
                selector.unregister(key.fileobj)
        if login_sent is None and b'Q10_OPENWRT_BOOT_READY' in log:
            process.stdin.write(b'\n'); process.stdin.flush()
            login_sent = time.monotonic()
        if args.preset_password and login_sent is not None and not username_sent and b'login:' in log[-300:]:
            process.stdin.write(b'root\n');process.stdin.flush();username_sent=True
        if args.preset_password and username_sent and not password_sent and b'Password:' in log[-300:]:
            process.stdin.write(b'password\n');process.stdin.flush();password_sent=True
        if not sent and login_sent is not None and time.monotonic() - login_sent > 1 and b'root@' in log:
            command_bytes = b'echo Q10_INTERACTIVE_SHELL_OK; cat /proc/iomem; '
            command_bytes += b'q10-openwrt-selftest && echo Q10_OPENWRT_TEST_COMPLETE; '
            command_bytes += b'wget -q -O /tmp/q10-http-check http://127.0.0.1/ && echo Q10_OPENWRT_HTTP_OK; '
            if args.load_nand_modules:
                command_bytes += b'insmod /lib/q10/q10_pmt_ro.ko && insmod /lib/q10/q10_nandx_ro.ko && echo Q10_NAND_MODULES_LOADED; '
            command_bytes += b'insmod /lib/q10/dummy_hcd.ko && echo Q10_USB_DUMMY_LOADED; '
            if args.preset_password:
                command_bytes += b"sed -i 's#^root:[^:]*:#root::#' /etc/shadow; "
            command_bytes += b'q10-usb-config dummy_udc.0; [ "$?" = 2 ] && echo Q10_USB_EMPTY_PASSWORD_BLOCKED; '
            command_bytes += ("sed -i 's#^root:[^:]*:#root:" + fixture_hash + ":#' /etc/shadow; ").encode()
            command_bytes += b'q10-usb-config dummy_udc.0; ip link set usb1 up 2>/dev/null; sleep 5; '
            command_bytes += b'[ "$(cat /sys/class/udc/dummy_udc.0/state)" = configured ] && echo Q10_USB_DUMMY_CONFIGURED; '
            command_bytes += b'ubus call network.interface.usb status; [ "$(ubus call network.interface.usb status | jsonfilter -e @.up)" = true ] && echo Q10_USB_NETWORK_UP; '
            command_bytes += b'pidof dropbear >/dev/null && pidof dnsmasq >/dev/null && pidof uhttpd >/dev/null && echo Q10_USB_SERVICES_READY; '
            command_bytes += b'insmod /lib/q10/phy-mtk-pcie.ko && insmod /lib/q10/pcie-mediatek-gen3.ko && insmod /lib/q10/mlan.ko && insmod /lib/q10/moal.ko fw_name=nxp/pcieuart9098_combo_v1.bin && echo Q10_RADIO_MODULES_LOADED; '
            if args.load_pmic_modules:
                command_bytes += b'insmod /lib/q10/spmi-mtk-pmif.ko && insmod /lib/q10/q10_rf_pmic.ko && echo Q10_PMIC_MODULES_LOADED; '
            if args.load_store_modules:
                command_bytes += b'insmod /lib/q10/q10_pmt_store.ko && insmod /lib/q10/q10_nandx_store.ko && echo Q10_STORE_MODULES_LOADED; '
            command_bytes += b'dmesg | tail -n 35; poweroff -f\n' 
            process.stdin.write(command_bytes.replace(b"; ", b";\n")); process.stdin.flush(); sent = True
        if process.poll() is not None and not selector.get_map():
            break
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)
finally:
    if process.poll() is None:
        process.kill(); process.wait()
    selector.close()
(OUT / (stem + '-serial.log')).write_bytes(log)
markers = ['Q10_RADIO_MODULES_LOADED', 'Q10_OPENWRT_BOOT_READY', 'Q10_INTERACTIVE_SHELL_OK', 'Q10_OPENWRT_SELFTEST_PASS', 'Q10_OPENWRT_TEST_COMPLETE', 'Q10_OPENWRT_HTTP_OK', 'Q10_USB_DUMMY_LOADED', 'Q10_USB_EMPTY_PASSWORD_BLOCKED', 'Q10_USB_GADGET_BOUND', 'Q10_USB_DUMMY_CONFIGURED', 'Q10_USB_NETWORK_UP', 'Q10_USB_SERVICES_READY']
if args.load_pmic_modules:
    markers.append('Q10_PMIC_MODULES_LOADED')
if args.load_store_modules:
    markers.append('Q10_STORE_MODULES_LOADED')
if args.expect_persist_hook:
    markers.append('Q10_PERSIST_HOOK_ENTERED')
if args.load_nand_modules:
    markers.append('Q10_NAND_MODULES_LOADED')
lines = {line.strip() for line in bytes(log).replace(b'\r', b'').splitlines()}
result = {'command': command, 'elapsed_seconds': round(time.monotonic() - start, 2), 'exit_code': process.returncode,
          'markers': {marker: marker.encode() in lines for marker in markers},
          'machine': 'QEMU virt, not Q10', 'q10_hardware_tested': False}
if args.placement_probe:
    code = re.search(rb'^\s*([0-9a-f]+)-[0-9a-f]+ : Kernel code\s*$', log, re.MULTILINE)
    address = int(code[1], 16) if code else None
    placement['observed_kernel_code_address'] = None if address is None else hex(address)
    placement['observed_alignment_offset'] = None if address is None else hex(address % 0x200000)
    result['placement_probe'] = placement
result['passed'] = process.returncode == 0 and all(result['markers'].values()) and b'Kernel panic' not in log
if args.placement_probe:
    result['passed'] = result['passed'] and address is not None and address % 0x200000 == 0x80000
(OUT / (stem + '-test.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
if not result['passed']:
    print(log[-6000:].decode(errors='replace'))
    raise SystemExit(1)
