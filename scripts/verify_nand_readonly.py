"""Verify compile artifacts and permanent RO gates; no device access."""
from pathlib import Path
import hashlib
import json
import re
import struct
from prepare_nand_readonly import body_span

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/nand-readonly'
SOURCE = ROOT / 'build/nand-readonly/nandx'
checks = []


def check(name, passed):
    checks.append({'check': name, 'passed': bool(passed)})
    if not passed:
        raise RuntimeError(name)


prepared = json.loads((OUT / 'prepared.json').read_text())
for name, digest in prepared['files'].items():
    check('prepared source hash ' + name, hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() == digest)
for guard in prepared['write_guards']:
    source = (SOURCE / guard['file']).read_text()
    start, end = body_span(source, guard['function'])
    body = re.sub(r'/\*.*?\*/', '', source[start:end], flags=re.S)
    check('permanent EROFS ' + guard['function'], 'return -EROFS;' in body and
          not re.search(r'\b(?:nandx_write|nandx_erase|writel|send_cmd|write_page|program_page)\s*\(', body))

check('build exit 0', (OUT / 'build-exit-code').read_text().strip() == '0')
log = (ROOT / 'build-nand-readonly.log').read_text(errors='replace')
check('build completion marker', 'Q10_NAND_READONLY_BUILD_COMPLETE' in log)
check('no compiler warnings or errors', not re.search(r'\b(?:warning|error):', log))
release = (OUT / 'kernelrelease').read_text().strip()
check('isolated kernel release', release == '6.12.118-q10-nand-ro-api')
for line in (OUT / 'SHA256SUMS').read_text().splitlines():
    digest, name = line.split()
    check('artifact SHA256 ' + name, hashlib.sha256((OUT / name).read_bytes()).hexdigest() == digest)
for name in ['q10_nandx_ro', 'q10_pmt_ro']:
    data = (OUT / (name + '.ko')).read_bytes()
    check('ARM64 relocatable ELF ' + name, data[:5] == b'\x7fELF\x02' and
          struct.unpack_from('<HH', data, 16) == (1, 183))
    info = (OUT / (name + '.modinfo')).read_text()
    check('module vermagic ' + name, 'vermagic:       ' + release + ' SMP mod_unload aarch64' in info)
info = (OUT / 'q10_nandx_ro.modinfo').read_text()
check('dedicated opt-in compatible', 'Cq10,mt6880-nfc-ro' in info and 'Cmediatek,mt6880-nfc' not in info)
check('PMT dependency required', re.search(r'^depends:\s+q10_pmt_ro$', info, re.M) is not None)
driver = (SOURCE / 'driver/kernel/driver.c').read_text()
check('MTD writeable flag cleared', 'MTD_CAP_NANDFLASH & ~MTD_WRITEABLE' in driver)
check('no permissive parser fallback', 'mtd_device_parse_register(' not in driver and 'q10_pmt_readonly_parse(mtd, &nfc->parts)' in driver)
check('exactly 46 parsed partitions required', 'if (ret != 46)' in driver)
check('Linux IRQ ABI fixed', 'irq_handler_t irq_handler' in (SOURCE / 'include/kernel/nandx_os.h').read_text())
check('DMA type and mapping errors handled', 'dma_addr_t dma_addr' in (SOURCE / 'core/nfi/nfi_base.c').read_text() and
      'dma_mapping_error(nb->res.dev, dma_addr)' in (SOURCE / 'core/nfi/nfi_base.c').read_text())
disassembly = (OUT / 'mutator-disassembly.txt').read_text()
for name in ['nandx_write', 'nandx_write_raw_pages', 'nandx_erase']:
    match = re.search(r'<' + name + r'>:\n(.*?)(?:\n\n|\Z)', disassembly, re.S)
    check('machine code returns EROFS ' + name, match is not None and
          '#0xffffffe2' in match[1] and '\tret' in match[1] and
          len(re.findall(r'^\s*[0-9a-f]+:', match[1], re.M)) == 2)
case_count = 0
for file in ['host-tests.json', 'pmt-host-tests.json']:
    result = json.loads((OUT / file).read_text())
    check('host fault tests ' + file, result['passed'] and result['asan'] and result['ubsan'] and not result['hardware_accessed'])
    case_count += result['cases']
check('32 host fault cases passed', case_count == 32)
check('existing RAM diagnostic Image unchanged', hashlib.sha256((ROOT / 'out/ramdiag/Image').read_bytes()).hexdigest() ==
      '79ae73ac940ce7ca9a42a9018f1941104e1e006cef5279f72332b30d77e4a9d8')
result = {'all_passed': True, 'checks': checks, 'host_fault_cases': case_count,
          'hardware_tested': False, 'flash_image_generated': False,
          'module_release': release}
(OUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(f'{len(checks)} artifact/source checks and {case_count} host fault cases passed; not hardware-tested')
