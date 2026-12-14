"""Record debug-access clues from cached files only; do not contact Q10."""
from pathlib import Path
import json
import re
from fdt import read_fdt, printable

ROOT = Path(__file__).resolve().parents[1]
dest = ROOT / 'evidence/debug-access'
dest.mkdir(parents=True, exist_ok=True)
nodes, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
config = (ROOT / 'evidence/live/config-4.19.205').read_text()
header = ROOT / 'reference/telstra-5g-modem-2/kernel-port/backport/include/dt-bindings/pinctrl/mt6880-pinfunc.h'
pins = []
for line in header.read_text().splitlines():
    match = re.search(r'PINMUX_GPIO(\d+)__FUNC_(UTXD0|URXD0).*\|\s*(\d+)\)', line)
    if match:
        pins.append({'soc_gpio_number': int(match[1]), 'function': match[2], 'mux_function': int(match[3])})
settings = [line for line in config.splitlines() if any(key in line for key in [
    'CONFIG_KEXEC', 'CONFIG_PRINTK_MTK_UART_CONSOLE', 'CONFIG_USB_CONFIGFS_SERIAL', 'CONFIG_USB_CONFIGFS_ACM',
    'CONFIG_USB_F_ACM', 'CONFIG_PSTORE_RAM', 'CONFIG_PSTORE_CONSOLE', 'CONFIG_PSTORE_PMSG'])]
result = {'sources': ['device-tree/q10-stock.dtb', 'evidence/live/config-4.19.205', str(header.relative_to(ROOT))],
          'uart0': {key: printable(value) for key, value in nodes['/serial@11002000'].items()},
          'uart0_soc_mux_candidates_from_reference_chip_header': pins,
          'candidate_limit': 'GPIO numbers are SoC mux identifiers, not PCB pad numbers; actual selected mux and I/O voltage are unknown',
          'stock_config_features': settings,
          'vendor_disable_uart_parameter_present': 'mtk_printk_ctrl.disable_uart=1' in (ROOT / 'evidence/live/system.txt').read_text(),
          'hardware_pad_location': 'unknown', 'hardware_io_voltage': 'unknown',
          'usb_can_replace_early_uart_now': False,
          'usb_limit': 'Old-kernel ACM build options do not establish early USB console or USB support in the 6.12 diagnostic candidate',
          'pstore_limit': 'Available in cached stock configuration; cross-kernel layout and capture before driver probe are not verified',
          'kexec_limit': 'CONFIG_KEXEC is disabled in the cached running 4.19 kernel',
          'fastboot_limit': 'LK contains a fastboot engine; reachable mode, supported RAM-boot command and non-flash boot procedure remain unverified',
          'user_hardware_status': 'No serial adapter; user found no obvious TTL interface on the board',
          'cpe_accessed': False}
(dest / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'uart0_soc_mux_candidates': pins, 'physical_pad_location': 'unknown', 'cpe_accessed': False}, indent=2))
