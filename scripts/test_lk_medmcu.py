"""Run exact Q10 LK DT parsing against stock/v1/v2 trees in Unicorn.

Emulation stops at panic or just before the firmware query/hardware path.
It never executes on Q10 and cannot demonstrate a complete LK or Linux boot.
"""
from pathlib import Path
import hashlib
import json
import sys
from fdt import read_fdt, diff

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/analysis-python'))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_PC

OUT = ROOT / 'out/partition-trial-v2'
LK = ROOT / 'evidence/ramboot/lk_a.img'
V1 = ROOT / 'out/nand-ramdiag/mt6890-q10-nand-ramdiag.dtb'
V2 = OUT / 'mt6890-q10-nand-ramdiag-lkfix.dtb'


def emulate(blob):
    data = LK.read_bytes()
    assert hashlib.sha256(data).hexdigest() == '74b1d50f2110db30736333540fafb977f81918ba0732c3786a9c62169dd1bfb5'
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    for address, size in [(0x84000000, 0x100000), (0x86000000, 0x100000), (0x88000000, 0x100000)]:
        u.mem_map(address, size)
    u.mem_write(0x84000000, data[512:512 + 0x48750])
    u.mem_write(0x88000000, blob)
    u.reg_write(UC_ARM_REG_SP, 0x860ff000)
    u.reg_write(UC_ARM_REG_LR, 0x840043b7)
    u.reg_write(UC_ARM_REG_R0, 0x88000000)
    result = {'panic': False, 'reached_firmware_query_boundary': False, 'hardware_accessed': False}

    def string(address):
        return bytes(u.mem_read(address, 256)).split(b'\0')[0].decode(errors='replace')

    def hook(uc, address, size, user):
        if address == 0x8401aa70:
            result.update(panic=True, caller=hex(uc.reg_read(UC_ARM_REG_R0)),
                          format=string(uc.reg_read(UC_ARM_REG_R1)),
                          file=string(uc.reg_read(UC_ARM_REG_R2)), line=uc.reg_read(UC_ARM_REG_R3))
            uc.emu_stop()
        elif address == 0x8400cdda:
            result.update(reached_firmware_query_boundary=True,
                          parsed_sram_size=int.from_bytes(uc.mem_read(0x8405b528, 4), 'little'),
                          parsed_enabled=int.from_bytes(uc.mem_read(0x8405b52c, 4), 'little'))
            uc.emu_stop()

    u.hook_add(UC_HOOK_CODE, hook)
    u.emu_start(0x8400c1a5, 0x840043b6, count=10000000)
    result['stopped_pc'] = hex(u.reg_read(UC_ARM_REG_PC))
    return result


def main():
    stock = ROOT / 'device-tree/q10-stock.dtb'
    results = {name: emulate(path.read_bytes()) for name, path in [('stock', stock), ('v1', V1), ('v2', V2)]}
    assert results['v1']['panic'] and results['v1']['caller'] == '0x840043b7'
    assert results['v1']['file'] == 'platform/mediatek/common/medmcu/medmcu.c' and results['v1']['line'] == 48
    for name in ['stock', 'v2']:
        assert not results[name]['panic'] and results[name]['reached_firmware_query_boundary']
        assert results[name]['parsed_sram_size'] == 0x20000 and results[name]['parsed_enabled'] == 1
    old, old_meta = read_fdt(V1.read_bytes())
    new, new_meta = read_fdt(V2.read_bytes())
    original, _ = read_fdt(stock.read_bytes())
    node = '/medmcu@15f00000'
    assert set(new) == set(old) | {node} and new[node] == original[node]
    assert all(new[path] == old[path] for path in old)
    assert old_meta['reservations'] == new_meta['reservations']
    phandles = [value['phandle'] for value in new.values() if 'phandle' in value]
    assert len(phandles) == len(set(phandles))
    assert new['/nfi@11005000']['status'] == b'disabled\0'
    result = {'all_passed': True, 'results': results, 'exact_stock_medmcu_properties_preserved': True,
              'all_previous_nodes_properties_unchanged': True, 'reservation_map_unchanged': True,
              'unique_phandles': True, 'dtb_changes': diff(old, new),
              'kernel_image_unchanged': hashlib.sha256((ROOT / 'out/nand-ramdiag/Image').read_bytes()).hexdigest() ==
              '568e91de615af3ae3a95e6e5113812f54f2646760e0befcfece7163469720a64',
              'q10_tested_v2': False, 'full_lk_boot_emulated': False,
              'scope': 'Only the original LK MEDMCU parsing function, stopped before firmware query/hardware path'}
    assert result['kernel_image_unchanged']
    (OUT / 'lk-compatibility-test.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'dtb_changes'}, indent=2))


if __name__ == '__main__':
    main()
