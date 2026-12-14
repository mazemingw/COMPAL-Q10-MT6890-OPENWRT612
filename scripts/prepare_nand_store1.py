"""Separate, default-disarmed user_data-only NAND write experiment.

The V7 permanently read-only target is preserved. Raw/OOB/cache/multiplane
writes and all BBT/PMT updates remain denied in this experimental variant.
"""
from pathlib import Path
import sys,shutil,json,hashlib,re
from prepare_nand_readonly_v7 import prepare,body_span,replace_once,SOURCE,ROOT
dest,out=map(Path,sys.argv[1:3]);prepare(dest,out)
historical=json.loads((out/'prepared.json').read_text())
def restore(file,name):
 p=dest/file;s=p.read_text();original=(SOURCE/'nandx'/file).read_text()
 a,b=body_span(s,name);x,y=body_span(original,name)
 p.write_text(s[:a]+original[x:y]+s[b:])
for file,names in {
 'core/core_io.c':['nandx_write','nandx_erase'],
 'core/nand_chip.c':['nand_chip_write_page','nand_chip_erase_block'],
 'core/nand_base.c':['nand_base_program_data','nand_base_program_page','nand_base_erase_block'],
}.items():
 for name in names:restore(file,name)
p=dest/'core/core_io.c';s=p.read_text();original=(SOURCE/'nandx/core/core_io.c').read_text()
x,y=body_span(original,'write_pages');a=original.rfind('\n',0,original.index('static int write_pages('))+1
s=s.replace('int nandx_write(',original[a:y+1]+'\n\nint nandx_write(',1)
for name,kind,align in [('nandx_write','Q10_STORE_PROGRAM',4096),('nandx_erase','Q10_STORE_ERASE',262144)]:
 a,b=body_span(s,name);body=s[a:b];at=body.index('\n\tif (!len')
 body=body[:at]+f'\n\tif (!q10_store_permitted({kind}, offset, len)) return -EROFS;\n\tif (nandx->multi_en) return -EOPNOTSUPP;\n'+body[at:]
 s=s[:a]+body+s[b:]
p.write_text(s)
for name,kind in [('nand_base_program_data','Q10_STORE_PROGRAM'),('nand_base_program_page','Q10_STORE_PROGRAM'),('nand_base_erase_block','Q10_STORE_ERASE')]:
 p=dest/'core/nand_base.c';s=p.read_text();a,b=body_span(s,name);body=s[a:b]
 amount=262144 if kind=='Q10_STORE_ERASE' else 4096
 # NAND's program-confirm command does not transmit an address. The SDK
 # deliberately passes row=-1 after the scoped program_data phase.
 if name=='nand_base_program_page':
  check='\n\tif (row < -1 || !q10_store_permitted(Q10_STORE_PROGRAM, row == -1 ? q10_store_context.start : (u64)row * 4096, 4096)) return -EROFS;\n'
 else:
  check=f'\n\tif (row < 0 || !q10_store_permitted({kind}, (u64)row * 4096, {amount})) return -EROFS;\n'
 if name=='nand_base_program_data':check+='\tif (col != 0 || !data) return -EINVAL;\n'
 at=body.index('\n\tnfi->reset');body=body[:at]+check+body[at:];p.write_text(s[:a]+body+s[b:])
# Existing lowest-level command gate now requires a scoped owning operation.
(dest/'include/internal/q10_readonly.h').write_text('#include "q10_store_policy.h"\n')
for name in ['q10_store_core.h','q10_store_policy.h']:
 shutil.copyfile(ROOT/'port/nand-store'/name,dest/'include/internal'/name)
shutil.copyfile(ROOT/'port/nand-store/q10_store_policy.c',dest/'q10_store_policy.c')
p=dest/'driver/kernel/driver.c';s=p.read_text()
s=s.replace('q10,mt6880-nfc-ro','q10,mt6880-nfc-store').replace('q10-nandx-ro','q10-nandx-store')
s=s.replace('Q10 NANDX permanently read-only compile target','Q10 user_data-only experimental writer; default disarmed')
s=s.replace('q10_pmt_readonly_','q10_pmt_store_').replace('q10-pmt-ro','q10-pmt-store')
s=s.replace('mtd->flags = MTD_CAP_NANDFLASH & ~MTD_WRITEABLE;','mtd->flags = MTD_CAP_NANDFLASH;')
a,b=body_span(s,'nand_write');s=s[:a]+'''
 int ret; struct nandx_nfc *nfc=mtd->priv;
 *retlen=0;
 nandx_get_device(mtd);
 ret=q10_store_begin(Q10_STORE_PROGRAM,to,len);
 if(!ret) {
  if(bbt_is_bad(&nfc->info,to)) ret=-EIO;
  else ret=nand_operation(mtd,to,len,retlen,(uint8_t *)buf,NULL,false);
  q10_store_end();
 }
 nandx_release_device(mtd);
 return ret;
'''+s[b:]
a,b=body_span(s,'nand_erase');s=s[:a]+'''
 struct nandx_nfc *nfc=mtd->priv;
 u64 pos=instr->addr, left=instr->len; int ret;
 instr->fail_addr=MTD_FAIL_ADDR_UNKNOWN;
 nandx_get_device(mtd);
 ret=q10_store_begin(Q10_STORE_ERASE,pos,left);
 if(!ret) {
  while(left) {
   if(bbt_is_bad(&nfc->info,pos)) {ret=-EIO;break;}
   ret=nandx_erase(pos,262144);
   if(ret)break;
   pos+=262144;left-=262144;
  }
  q10_store_end();
 }
 if(ret)instr->fail_addr=pos;
 nandx_release_device(mtd);return ret;
'''+s[b:]
# Linux 6.12 routes even ordinary mtd_write() through _write_oob when
# provided. Permit its data-only form; actual OOB/raw writes remain denied.
a,b=body_span(s,'nand_write_oob');s=s[:a]+'''
 ops->retlen=0;ops->oobretlen=0;
 if(ops->mode==MTD_OPS_RAW || ops->oobbuf || ops->ooblen ||
    !ops->datbuf || !ops->len) return -EOPNOTSUPP;
 return nand_write(mtd,to,ops->len,&ops->retlen,ops->datbuf);
'''+s[b:]
arm='''
static ssize_t store_armed_show(struct device *dev,struct device_attribute *attr,char *buf)
{ return sysfs_emit(buf,"armed=%d scope=32080000-3fe80000 BBT=RO PMT=RO\\n",q10_store_context.armed); }
static ssize_t store_armed_store(struct device *dev,struct device_attribute *attr,const char *buf,size_t count)
{
 struct mtd_info *mtd=dev_get_drvdata(dev);struct nandx_nfc *nfc=mtd->priv;bool value;int ret;
 ret=kstrtobool(buf,&value);if(ret)return ret;
 mutex_lock(&nfc->lock);
 if(q10_store_context.owner)ret=-EBUSY;
 else {q10_store_context.armed=value;ret=0;}
 mutex_unlock(&nfc->lock);return ret?ret:count;
}
static DEVICE_ATTR_RW(store_armed);
'''
s=s.replace('static struct attribute *mtk_nand_attrs[] = {',arm+'\nstatic struct attribute *mtk_nand_attrs[] = {\n &dev_attr_store_armed.attr,')
p.write_text(s)
p=dest/'q10_pmt_ro.c';s=p.read_text().replace('q10_pmt_readonly_','q10_pmt_store_').replace('q10-pmt-ro','q10-pmt-store')
anchor='\tmax_partition_count = 46;'
s=replace_once(s,anchor,anchor+'''
 if(strncmp(pt[45].name,"user_data",MAX_PARTITION_NAME_LEN) ||
  pt[45].offset != 0x32080000ULL || pt[45].size != 0xde00000ULL) {
  err=-EINVAL;goto freebuf;
 }
''')
s=replace_once(s,'\t\t\t\tpt[i].offset, 0, pt[i].size);','\t\t\t\tpt[i].offset, i==45 ? 0 : MTD_WRITEABLE, pt[i].size);')
(dest/'q10_pmt_store.c').write_text(s);p.unlink()
p=dest/'Makefile';s=p.read_text().replace('q10_nandx_ro','q10_nandx_store').replace('q10_pmt_ro','q10_pmt_store')
s=s.replace('q10_nandx_store-y := ','q10_nandx_store-y := q10_store_policy.o ');p.write_text(s)
files={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*') if p.is_file() and p.suffix in ['.h','.c']}
record=dict(default_armed=False,write_scope=['0x32080000','0x3fe80000'],writable_partition='user_data',raw_oob_cache_multiplane_denied=True,bbt_pmt_writes_denied=True,new_bad_block_marking_supported=False,source_files=files,hardware_write_tested=False)
(out/'store-prepared.json').write_text(json.dumps(record,indent=2)+'\n')
print('Prepared separately scoped, disarmed Q10 user_data writer; BBT and PMT remain RO')
