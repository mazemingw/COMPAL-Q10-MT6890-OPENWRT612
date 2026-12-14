"""Offline audit of the exact Q10 LK readbacks; no boot/USB/flash commands."""
from pathlib import Path
import hashlib
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/ramboot'
sys.path.insert(0, str(ROOT / 'tools/analysis-python'))
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM

stock = (ROOT.parent / 'guanfang-yuanbanbao/BM1R1A.GLO_023.040/lk-verified.img').read_bytes()
size = struct.unpack_from('<I', stock, 4)[0]
core = stock[512:512 + size]
base = 0x84000000
hashes = {}
for slot in ['lk_a', 'lk_b']:
    data = (OUT / (slot + '.img')).read_bytes()
    assert len(data) == 0x100000 and data[:512 + size] == stock[:512 + size]
    hashes[slot] = hashlib.sha256(data).hexdigest()
engine = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
engine.skipdata = True
ops = list(engine.disasm(core[:0x33800], base))
register = 0x840030be
calls = [op.address for op in ops if op.mnemonic.startswith('bl') and op.op_str == hex(register).replace('0x', '#0x')]
assert calls == [0x840037b2, 0x840037c6, 0x840037da, 0x84003802], calls
regs = {}
commands = []
for op in ops:
    if not 0x840037a2 <= op.address < 0x840037de:
        continue
    match = re.fullmatch(r'(r[01]), #(0x[0-9a-f]+|[0-9]+)', op.op_str)
    if match and op.mnemonic in ['movw', 'movt']:
        reg, immediate = match[1], int(match[2], 0)
        regs[reg] = immediate if op.mnemonic == 'movw' else (regs.get(reg, 0) & 0xffff) | immediate << 16
    if op.mnemonic == 'bl' and op.op_str == '#0x840030be':
        offset = regs['r0'] - base
        name = core[offset:core.index(b'\0', offset)].decode('ascii')
        commands.append({'command': name, 'call_site': hex(op.address),
                         'name_address': hex(regs['r0']), 'handler_thumb_pointer': hex(regs['r1'])})
        regs.clear()
assert [x['command'] for x in commands] == ['getvar:', 'reboot', 'reboot-bootloader']
section = {}
for op in ops:
    if not 0x840037de <= op.address <= 0x840037ee:
        continue
    match = re.fullmatch(r'(r[04]), #(0x[0-9a-f]+|[0-9]+)', op.op_str)
    if match and op.mnemonic in ['movw', 'movt']:
        reg, immediate = match[1], int(match[2], 0)
        section[reg] = immediate if op.mnemonic == 'movw' else (section.get(reg, 0) & 0xffff) | immediate << 16
assert section['r0'] == section['r4'] == 0x840448a8
windows = []
for lo, hi in [(0x840030be, 0x840030f4), (0x840037a2, 0x8400380c), (0x84003634, 0x84003666)]:
    windows.append('\n'.join(f'{op.address:#010x}: {op.mnemonic} {op.op_str}' for op in ops if lo <= op.address < hi))
(OUT / 'fastboot-registration-disassembly.txt').write_text('\n\n'.join(windows) + '\n')
config = (OUT / 'config-current').read_text()
assert '# CONFIG_KEXEC is not set' in config
da_path = ROOT.parent / 'guanfang-yuanbanbao/BM1R1A.GLO_023.040/download_agent/DA_BR.bin'
da = da_path.read_bytes()
assert struct.unpack_from('<III', da, 0x80) == (0xbc, 0x2f6b0, 0x200000)
assert struct.unpack_from('<III', da, 0xa8) == (0x2f76c, 0x2d3a0, 0x40000000)
arm_entry = list(Cs(CS_ARCH_ARM, CS_MODE_ARM).disasm(da[0xbc:0xbc + 0xa8], 0x200000))
assert arm_entry[-1].mnemonic == 'blx' and arm_entry[-1].op_str == '#0x200c98'
thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
jump_ops = list(thumb.disasm(da[0xbc + 0x2b56:0xbc + 0x2b66], 0x202b56))
assert jump_ops[-1].address == 0x202b64 and jump_ops[-1].mnemonic == 'blx' and jump_ops[-1].op_str == 'r8'
jump_report = '\n'.join(f'{op.address:#010x}: {op.mnemonic} {op.op_str}' for op in jump_ops) + '\n'
(OUT / 'da-final-jump-disassembly.txt').write_text(jump_report)
da_strings = {}
for name in ['CMD:BOOT-TO', 'cmd_boot_to']:
    da_strings[name] = [hex(m.start()) for m in re.finditer(re.escape(name.encode()), da)]
    assert da_strings[name]
(OUT / 'da-offline-audit.json').write_text(json.dumps({
    'file': str(da_path.relative_to(ROOT.parent)), 'bytes': len(da),
    'sha256': hashlib.sha256(da).hexdigest(), 'strings': da_strings,
    'public_client_source': 'https://github.com/bkerler/mtkclient/blob/main/mtkclient/Library/DA/xmlflash/xml_lib.py',
    'public_client_observation': 'boot_to sends CMD:BOOT-TO; upload_da uses it to load DA stage 2',
    'observation_limit': 'Public client use does not establish the behavior or acceptance rules of this exact vendor DA',
    'arm64_linux_handoff_verified': False,
    'da_stage1': {'file_offset': '0xbc', 'file_size': '0x2f6b0', 'load_address': '0x200000'},
    'da_stage2': {'file_offset': '0x2f76c', 'file_size': '0x2d3a0', 'load_address': '0x40000000'},
    'stage1_execution_state': 'AArch32 ARM entry, then Thumb C code',
    'boot_to_final_jump': {'address': '0x202b64', 'instruction': 'blx r8',
                           'argument': 'r0 loaded from DA jump context +8'},
    'direct_boot_to_of_arm64_Image_supported': False,
    'direct_boot_limit': 'Observed AArch32 BLX cannot enter AArch64; a separate loader/ATF transition would be required',
    'unresolved': ['DRAM initialization and protected/reserved ranges',
                   'CPU execution state and EL, ATF/PSCI availability',
                   'FDT placement, x0 and other ARM64 boot register requirements',
                   'DA authentication and image acceptance',
                   'Whether all initialization paths avoid persistent storage writes'],
    'da_uploaded_or_executed': False, 'device_mode_changed': False,
}, indent=2) + '\n')
missing = {}
for command in ['download:', 'boot', 'continue', 'flash:']:
    matches = [m.start() for m in re.finditer(re.escape(command.encode() + b'\0'), core)
               if m.start() == 0 or core[m.start() - 1] == 0]
    missing[command] = len(matches)
    assert not matches
report = {
    'scope': 'Exact captured primary LK program; offline code/data audit, not a hardware fastboot session',
    'readbacks_sha256': hashes,
    'both_primary_lk_programs_match_official': True,
    'primary_payload_bytes': len(core), 'linked_base': hex(base),
    'registered_commands': commands,
    'register_function': hex(register), 'register_call_sites_in_code': [hex(x) for x in calls],
    'extension_table_start': hex(section['r0']), 'extension_table_end': hex(section['r4']),
    'extension_table_entries': 0, 'absent_exact_command_strings': missing,
    'standard_fastboot_download_and_boot_available': False,
    'linux_kexec_compiled': False, 'linux_modversions': 'CONFIG_MODVERSIONS=y' in config,
    'adb_root_shell_verified': True,
    'reference_project_ram_test': 'Telstra RAM tools change userspace/rootfs under existing kernel; not a Linux 6.12 kernel RAM boot path',
    'limits': ['No claim that every BootROM/DA RAM execution route is impossible',
               'BootROM/DA Linux handoff, authentication and recovery are unverified',
               'Normal-mode ADB/USB presence is not evidence of fastboot boot support'],
    'device_rebooted': False, 'device_flash_written': False, 'new_kernel_booted_on_q10': False,
}
(OUT / 'ramboot-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'registered_commands': [x['command'] for x in commands], 'extension_entries': 0,
                  'fastboot_ram_boot_available': False, 'kexec_available': False}, indent=2))
