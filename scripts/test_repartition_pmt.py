"""Execute actual new PMT parser against proposed layout and invalid records."""
from pathlib import Path
import json,re,subprocess,tempfile,sys
import test_q10_pmt as common
ROOT=Path(__file__).resolve().parents[1];prepared=Path(sys.argv[1]);out=Path(sys.argv[2])
old=json.loads((ROOT/'evidence/ssh-followup/20261211-203044/analysis.json').read_text())['registered_partitions']
plan=json.loads((ROOT/'evidence/repartition/proposal.json').read_text())
parts=[dict(name=p['name'],start=p['start'],size=p['size']) for p in old[:27]]
parts += [dict(name=p['name'],start=int(p['new_offset'],16),size=p['bytes']) for p in plan['relocated_partitions']]
root=plan['consolidated_partition'];parts.append(dict(name=root['name'],start=int(root['offset'],16),size=root['bytes']))
assert len(parts)==44
expected='static const struct mtd_partition expected[44] = {\n'+''.join('{.name="%s",.offset=%dULL,.size=%dULL},\n'%(p['name'],p['start'],p['size']) for p in parts)+'};\n'
prefix=common.PREFIX+'\n#define MTD_WRITEABLE 0x400\n#define dev_info(...) ((void)0)\n'
suffix=common.SUFFIX.replace('q10_pmt_readonly_','q10_pmt_repartition1_').replace('i<46','i<44').replace('records[46]','records[44]').replace('records[47]','records[45]').replace('records[45].size-=','records[43].size-=').replace('==46','==44')
suffix=suffix.replace('assert(strcmp(parts[i].name,"pmt"));','assert(strcmp(parts[i].name,"pmt"));\n assert(parts[i].mask_flags==(i==43?0:MTD_WRITEABLE));')
suffix=suffix.replace('reset(); accepted();','reset(); accepted();\n reset(); strcpy(records[43].name,"fake_data"); rejected();',1)
suffix=suffix.replace('reset(); records[44].name[0]=0; rejected();','reset(); records[44].name[0]=0; accepted();')
suffix=suffix.replace('    pmtpart_exit();','''    reset(); memset(&records[45],0xff,sizeof(records)-45*sizeof(records[0])); accepted();
    reset(); memset(&records[44],0xff,sizeof(records)-44*sizeof(records[0])); accepted();
    reset(); memset(&records[30],0xff,sizeof(records)-30*sizeof(records[0])); rejected();
    pmtpart_exit();''')
source=re.sub(r'^#include[^\n]*$','',prepared.read_text(),flags=re.M)
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'test.c').write_text(prefix+source+expected+suffix)
 subprocess.run(['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(p/'test.c'),'-o',str(p/'test')],check=True)
 result=subprocess.run([str(p/'test')],check=True,text=True,capture_output=True);print(result.stdout)
out.write_text(json.dumps(dict(passed=True,actual_prepared_parser=True,partition_count=44,consolidated_bytes=root['bytes'],only_rootfs_writable=True,corruption_checks=True,hardware_tested=False),indent=2)+'\n')
