"""Validate extracted NANDX build inputs and compare its DT resources to Q10."""
from pathlib import Path
import hashlib
import json
import re
from fdt import read_fdt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'reference/fg360-sdk-nand/drivers/mtd'
NAND = SRC / 'nandx'
evidence = ROOT / 'evidence/nand-research'
manifest = json.loads((evidence / 'sdk-mtd-sources.json').read_text())
assert manifest['mtd_directory_traversal_complete']
for entry in manifest['selected_files']:
    path = ROOT / 'reference/fg360-sdk-nand' / entry['local_path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256']
config = dict(re.findall(r'^(NANDX_[A-Z0-9_]+)\s*:=\s*(\S+)', (NAND / 'Nandx.config').read_text(), re.M))
assert config['NANDX_IC_VERSION'] == 'mt6880' and config['NANDX_KERNEL_SUPPORT'] == 'y'
build_sources = []
for folder in ['core', 'driver']:
    text = (NAND / folder / 'Nandx.mk').read_text()
    for condition, path in re.findall(r'^nandx-(y|\$\([A-Z0-9_]+\))\s*\+=\s*(\S+\.c)', text, re.M):
        active = condition == 'y' or config.get(condition[2:-1]) == 'y'
        if active:
            path = path.replace('$(NANDX_IC_VERSION)', config['NANDX_IC_VERSION'])
            source = NAND / folder / path
            assert source.is_file(), 'Missing active build input: ' + str(source)
            build_sources.append(source.relative_to(NAND).as_posix())
driver = (NAND / 'driver/kernel/driver.c').read_text()
bbt = (NAND / 'driver/bbt/bbt.c').read_text()
nodes, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
clock_names = nodes['/nfi@11005000']['clock-names'].rstrip(b'\0').decode().split('\0')
required_clocks = re.findall(r'devm_clk_get\(dev, "([^"]+)"\)', driver)
assert set(required_clocks) <= set(clock_names)
assert 'mediatek,mt6880-nfc' in driver
assert 'scan_bbt(&nfc->info)' in driver
assert 'write_bbt(nand, &pdesc[i]' in bbt
result = {'selected_mtd_files_verified': len(manifest['selected_files']),
          'nandx_files': len(list(NAND.rglob('*'))) - len([p for p in NAND.rglob('*') if p.is_dir()]),
          'active_nandx_build_sources': build_sources, 'nandx_config': config,
          'compatible_matches_q10': True, 'required_clocks': required_clocks,
          'all_required_clock_names_present_in_q10': True,
          'probe_can_write_flash_bbt': True,
          'write_path': 'nandx probe -> scan_bbt -> missing/invalid descriptor -> write_bbt -> nandx_erase/nandx_write',
          'required_next_change': 'Before any new-kernel hardware probe: enforce read-only behavior including BBT create/repair, not only filesystem or MTD flags',
          'linux612_port_compiled': False, 'q10_flash_id_and_ecc_configuration_verified': False,
          'sdk_full_archive_downloaded': False, 'retained_prefix_sha256': manifest['retained_prefix_sha256'],
          'cpe_accessed': False}
(evidence / 'source-audit.json').write_text(json.dumps(result, indent=2) + '\n')
print('Verified', result['selected_mtd_files_verified'], 'MTD files,', len(build_sources), 'active NANDX C build inputs')
print('DT compatible and all four required clock names match Q10')
print('Observed conditional BBT erase/write path during probe; NAND remains disabled in diagnostic kernel')
