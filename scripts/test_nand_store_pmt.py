"""Run actual scoped PMT parser with corruption and partition-mask checks."""
from pathlib import Path
import sys
import test_q10_pmt as common
common.PREFIX += '\n#define MTD_WRITEABLE 0x400\n'
common.SUFFIX=common.SUFFIX.replace('q10_pmt_readonly_','q10_pmt_store_')
common.SUFFIX=common.SUFFIX.replace('assert(strcmp(parts[i].name,"pmt"));','assert(strcmp(parts[i].name,"pmt"));\n assert(parts[i].mask_flags==(i==45?0:MTD_WRITEABLE));')
common.SUFFIX=common.SUFFIX.replace('reset(); accepted();','reset(); accepted();\n reset(); strcpy(records[45].name,"fake_data"); rejected();',1)
common.main(Path(sys.argv[1]),Path(sys.argv[2]))
