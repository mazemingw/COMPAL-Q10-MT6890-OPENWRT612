"""Validate ownership gate against generated UBI and corrupted metadata."""
from pathlib import Path
import subprocess,tempfile,json,sys
ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);image=(out/'user-data-q10-overlay.ubi').read_bytes()
host=out/'q10-ubi-host'
subprocess.run(['gcc','-O2','-Wall','-Wextra','-Werror',str(ROOT/'port/store1/q10-ubi.c'),'-o',str(host)],check=True)
cases=[('valid',image,True)]
original=out/'original-user-data-prefix.bin'
assert original.exists(),'Need original user_data prefix to verify safe fallback'
cases.append(('original_vendor_partition',original.read_bytes(),False))
for name,offset in [('ec_crc',60),('vid_crc',4096+60),('table_crc',8192+168),('wrong_name',8192+16),('wrong_geometry',16)]:
 blob=bytearray(image)
 for block in [0,1]:blob[block*262144+offset]^=0x5a
 cases.append((name,bytes(blob),False))
blob=bytearray(image);blob[60]^=0x5a;cases.append(('one_layout_copy_corrupt',bytes(blob),True))
cases.append(('erased',bytes([255])*524288,False))
with tempfile.TemporaryDirectory() as tmp:
 for name,data,accept in cases:
  p=Path(tmp)/name;p.write_bytes(data)
  for command in [[str(host)],['qemu-aarch64',str(out/'q10-ubi')]]:
   result=subprocess.run(command+['inspect-image',str(p)],capture_output=True)
   assert (result.returncode==0)==accept,(name,command,result.returncode)
(out/'ownership-tests.json').write_text(json.dumps(dict(passed=True,cases=len(cases),host_and_actual_arm64_binary=True,invalid_ec_vid_vtbl_or_name_rejected=True,single_layout_copy_recovery=True,erased_or_foreign_partition_no_attach=True),indent=2)+'\n')
print('Q10_STORE_OWNERSHIP_TEST_PASS')
