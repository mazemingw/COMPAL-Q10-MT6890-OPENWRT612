from pathlib import Path
import subprocess,sys
r=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(r/'scripts/prepare_nand_repartition1.py'),*sys.argv[1:]],check=True)
assert 'if (ret != 44)' in (Path(sys.argv[1])/'driver/kernel/driver.c').read_text()
