"""Derive a local Q10 recovery DA from the exact OEM DA; no device access.

The OEM default partition policy requires signed images in its secure/unlocked
state. A raw personal data backup is not a signed firmware image. For this
device-specific recovery DA, remove that default AUTH flag only. Known firmware
partition policy entries remain intact. Update the embedded stage-2 SHA256 in
stage 1. Do not change DA executable instructions, layout, signatures or eFuses.
"""
from pathlib import Path
import hashlib,json,struct,sys
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT.parent/'guanfang-yuanbanbao/BM1R1A.GLO_023.040/download_agent/DA_BR.bin'
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
original=SOURCE.read_bytes()
assert hashlib.sha256(original).hexdigest()=='f5e7668a0dc481ca67a974ae29449996c4806965c3c7fdeedeb38cd1a03c295c'
assert original[:18]==b'MTK_DOWNLOAD_AGENT'
stage1_start,stage1_size=0xbc,0x2f6b0
stage2_start,stage2_size=0x2f76c,0x2d3a0
assert stage1_start+stage1_size==stage2_start
assert stage2_start+stage2_size==len(original)
assert struct.unpack_from('<II',original,0x80)==(stage1_start,stage1_size)
assert struct.unpack_from('<II',original,0xa8)==(stage2_start,stage2_size)
assert original[-256:]==bytes(256)
policy=0x5bfd0
default_pointer=struct.unpack_from('<I',original,policy)[0]
string_at=default_pointer-0x40000000+stage2_start
assert original[string_at:string_at+8]==b'default\0'
assert original[policy+16:policy+20]==bytes([0,0,2,0])
old_digest=hashlib.sha256(original[stage2_start:-256]).digest()
hash_relative=original[stage1_start:stage2_start].find(old_digest)
assert hash_relative>=0 and original.count(old_digest)==1
hash_at=stage1_start+hash_relative
assert hash_at+32<=stage2_start-256
patched=bytearray(original);patched[policy+18]=0
new_digest=hashlib.sha256(patched[stage2_start:-256]).digest()
patched[hash_at:hash_at+32]=new_digest
changes=[i for i,(a,b) in enumerate(zip(original,patched)) if a!=b]
assert changes and all(i==policy+18 or hash_at<=i<hash_at+32 for i in changes)
assert len(patched)==len(original) and patched[:0xbc]==original[:0xbc]
assert new_digest==patched[hash_at:hash_at+32]
target=out/'DA_Q10_FULL_RECOVERY.bin';target.write_bytes(patched)
(out/'DA_BR_ORIGINAL.bin').write_bytes(original)
report=dict(status='offline_prepared_not_yet_executed',purpose='owned Q10 full-image recovery including raw device data',source_sha256=hashlib.sha256(original).hexdigest(),recovery_da_sha256=hashlib.sha256(patched).hexdigest(),bytes=len(patched),changed_bytes=len(changes),default_policy_flags_before=[0,0,2,0],default_policy_flags_after=[0,0,0,0],policy_flag_file_offset=hex(policy+18),stage2_hash_file_offset=hex(hash_at),stage2_sha256=new_digest.hex(),known_partition_policies_unchanged=True,executable_instructions_changed=False,container_layout_unchanged=True,physical_device_tested=False)
(out/'DA-recovery-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
