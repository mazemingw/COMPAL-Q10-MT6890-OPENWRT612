"""Derive a separate NAND backend for the proposed 44-partition Q10 layout."""
from pathlib import Path
import subprocess,sys,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
dest,out=map(Path,sys.argv[1:3]);subprocess.run([sys.executable,str(ROOT/'scripts/prepare_nand_store1.py'),str(dest),str(out)],check=True)
def edit(path,old,new):
 p=dest/path;s=p.read_text();assert old in s,(str(path),old);p.write_text(s.replace(old,new))
edit('include/internal/q10_store_core.h','0x32080000ULL','0x22080000ULL')
edit('driver/kernel/driver.c','scope=32080000-3fe80000','scope=22080000-3fe80000')
edit('driver/kernel/driver.c','q10,mt6880-nfc-store','q10,mt6880-nfc-repartition1')
edit('driver/kernel/driver.c','q10-nandx-store','q10-nandx-repartition1')
edit('driver/kernel/driver.c','q10_pmt_store_','q10_pmt_repartition1_')
edit('driver/kernel/driver.c','if (ret != 46)','if (ret != 44)')
edit('q10_pmt_store.c','q10_pmt_store_','q10_pmt_repartition1_')
edit('q10_pmt_store.c','q10-pmt-store','q10-pmt-repartition1')
edit('q10_pmt_store.c','max_partition_count != 47','max_partition_count != 45')
edit('q10_pmt_store.c','pt[46]','pt[44]')
edit('q10_pmt_store.c','max_partition_count = 46','max_partition_count = 44')
edit('q10_pmt_store.c','pt[45]','pt[43]')
edit('q10_pmt_store.c','"user_data"','"rootfs_a"')
edit('q10_pmt_store.c','0x32080000ULL','0x22080000ULL')
edit('q10_pmt_store.c','0xde00000ULL','0x1de00000ULL')
edit('q10_pmt_store.c','i==45','i==43')
# Open md1img_a (i==15) and md1img_b (i==27) for the factory IMEI write-permission
# patch, in addition to the writable rootfs_a (i==43).
edit('q10_pmt_store.c','i==43 ? 0 : MTD_WRITEABLE','(i==43 || i==15 || i==27) ? 0 : MTD_WRITEABLE')
edit('q10_pmt_store.c','i < 46','i < 44')
# Fresh DA-generated PMTs can terminate in erased 0xff bytes rather than
# factory zero padding. A final reserved PMT record is optional; the first
# 44 data entries must still pass the exact geometry/contiguity/root checks.
edit('q10_pmt_store.c','if (strnlen(pt[i].name, MAX_PARTITION_NAME_LEN) == 0)',
 'if (!pt[i].name[0] || (unsigned char)pt[i].name[0] == 0xff)')
edit('q10_pmt_store.c','if (max_partition_count != 45 ||',
 'dev_info(&master->dev, "Q10 PMT fresh-format compatibility: records=%u\\n", max_partition_count);\n\tif ((max_partition_count != 44 && max_partition_count != 45) ||\n\t    (max_partition_count == 45 && (')
edit('q10_pmt_store.c','memcmp(pt[44].name, "pmt", 3) || pt[44].size != 0x80000) {',
 'memcmp(pt[44].name, "pmt", 3) || pt[44].size != 0x80000))) {')
p=dest/'q10_pmt_store.c';p.rename(dest/'q10_pmt_repartition1.c')
edit('Makefile','q10_pmt_store','q10_pmt_repartition1')
edit('Makefile','q10_nandx_store','q10_nandx_repartition1')
(out/'repartition-prepared.json').write_text(json.dumps(dict(scope_start='0x22080000',scope_end='0x3fe80000',layout_partitions=44,writer_default_armed=False,hardware_tested=False,flashable=False,source_sha256={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*') if p.is_file() and p.suffix in ['.c','.h']}),indent=2)+'\n')
print('Prepared 44-partition NAND backend for offline compile; not hardware tested')
