"""Offline execution of Q10 LK FDT callbacks; no device access.

Only printf is stubbed. Uninitialized platform globals are zero unless explicitly
seeded below. This is a DT compatibility probe, not a complete LK boot test.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/analysis-python'))
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import *

LK = ROOT / 'evidence/ramboot/lk_a.img'


def emulate(blob, entry, seed_emi=False, instruction_limit=20000000):
    data = LK.read_bytes()
    assert hashlib.sha256(data).hexdigest() == '74b1d50f2110db30736333540fafb977f81918ba0732c3786a9c62169dd1bfb5'
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    for address in [0x84000000, 0x86000000, 0x88000000]:
        u.mem_map(address, 0x100000)
    u.mem_write(0x84000000, data[512:512 + 0x48750])
    u.mem_write(0x88000000, blob)
    # Reserve 16 KiB for libfdt in-place edits.
    u.mem_write(0x88000004, struct.pack('>I', len(blob) + 16384))
    if seed_emi:
        u.mem_write(0x8405b4a0, struct.pack('<I', 0x20190831))
    u.reg_write(UC_ARM_REG_SP, 0x860ff000)
    u.reg_write(UC_ARM_REG_LR, 0x8401fd79)
    u.reg_write(UC_ARM_REG_R0, 0x88000000)
    result = {'panic': False, 'returned': False, 'emi_magic_seeded': seed_emi}

    def string(address):
        return bytes(u.mem_read(address, 256)).split(b'\0')[0].decode(errors='replace')

    def hook(uc, address, size, user):
        if address == 0x8401aa70:
            result.update(panic=True, caller=hex(uc.reg_read(UC_ARM_REG_R0)),
                          format=string(uc.reg_read(UC_ARM_REG_R1)),
                          file=string(uc.reg_read(UC_ARM_REG_R2)), line=uc.reg_read(UC_ARM_REG_R3),
                          r6=hex(uc.reg_read(UC_ARM_REG_R6)))
            uc.emu_stop()
        elif address == 0x8401c460:
            uc.reg_write(UC_ARM_REG_R0, 0)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    u.hook_add(UC_HOOK_CODE, hook)
    try:
        u.emu_start(entry | 1, 0x8401fd78, count=instruction_limit)
    except UcError as error:
        result['emulation_error'] = str(error)
    result['stopped_pc'] = hex(u.reg_read(UC_ARM_REG_PC))
    result['returned'] = u.reg_read(UC_ARM_REG_PC) == 0x8401fd78
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dtb', action='append', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--all-callbacks', action='store_true')
    args = p.parse_args()
    results = {}
    for path in args.dtb:
        blob = Path(path).read_bytes()
        results[path] = {
            'dramc': emulate(blob, 0x8400aa17),
            'emi_valid_magic': emulate(blob, 0x8400ae01, True),
        }
        if args.all_callbacks:
            core = LK.read_bytes()[512:]
            for offset in range(0x44724, 0x44794, 8):
                entry, name_ptr = struct.unpack_from('<II', core, offset)
                name = core[name_ptr - 0x84000000:].split(b'\0')[0].decode()
                limit = 20000000 if name in ['set_fdt_dramc', 'set_fdt_emi_info', 'mrdump_params_fdt_init'] else 3000000
                results[path][name] = emulate(blob, entry, True, limit)
            print('Probed ' + path, flush=True)
    report = {'scope': __doc__, 'results': results}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
