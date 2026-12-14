"""Verify V3 DT provenance and previously generated scoped LK probe results."""
from pathlib import Path
import json
from fdt import read_fdt, diff
from test_lk_medmcu import emulate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/partition-trial-v3'


def main():
    stock, _ = read_fdt((ROOT / 'device-tree/q10-stock.dtb').read_bytes())
    old, old_meta = read_fdt((ROOT / 'out/partition-trial-v2/mt6890-q10-nand-ramdiag-lkfix.dtb').read_bytes())
    blob = (OUT / 'mt6890-q10-nand-ramdiag-lkfix-v3.dtb').read_bytes()
    new, new_meta = read_fdt(blob)
    added = {'/dramc@10230000', '/emicen@10219000', '/emichn@10235000', '/emimpu@10226000', '/emiisu'}
    assert set(new) == set(old) | added
    assert all(new[node] == old[node] for node in old)
    assert all(new[node] == stock[node] for node in added)
    assert old_meta['reservations'] == new_meta['reservations']
    phandles = [props['phandle'] for props in new.values() if 'phandle' in props]
    assert len(phandles) == len(set(phandles))
    assert new['/nfi@11005000']['status'] == b'disabled\0'
    assert new['/emicen@10219000']['mediatek,emi-reg'] == new['/emichn@10235000']['phandle']
    assert new['/emimpu@10226000']['mediatek,emi-reg'] == new['/emicen@10219000']['phandle']
    medmcu = emulate(blob)
    assert medmcu['reached_firmware_query_boundary'] and not medmcu['panic']
    probes = json.loads((OUT / 'lk-fixup-probe.json').read_text())['results']
    baseline = next(value for name, value in probes.items() if 'q10-stock' in name)
    candidate = next(value for name, value in probes.items() if 'lkfix-v3' in name)
    assert baseline == candidate
    assert candidate['dramc']['returned'] and candidate['emi_valid_magic']['returned']
    callbacks = {name: value for name, value in candidate.items() if name not in ['dramc', 'emi_valid_magic']}
    assert len(callbacks) == 14
    report = {
        'all_scoped_checks_passed': True, 'exact_stock_nodes_added': sorted(added),
        'all_v2_nodes_unchanged': True, 'reservation_map_unchanged': True,
        'phandles_unique_and_new_emi_refs_resolved': True, 'nfi_disabled': True,
        'medmcu': medmcu, 'callback_results_match_stock_under_same_harness': True,
        'completed_callbacks': [name for name, value in callbacks.items() if value['returned']],
        'callbacks_incomplete_due_to_uninitialized_platform_state': [name for name, value in callbacks.items() if not value['returned']],
        'entire_lk_boot_emulated': False, 'q10_v3_boot_tested': False,
        'dtb_diff': diff(old, new),
    }
    (OUT / 'lk-compatibility-test.json').write_text(json.dumps(report, indent=2) + '\n')
    print('V3 scoped LK/DT checks passed; complete LK and Q10 boot remain untested.')


if __name__ == '__main__':
    main()
