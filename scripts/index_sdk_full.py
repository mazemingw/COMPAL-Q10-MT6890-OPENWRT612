"""Read the user supplied SDK in Linux; extract relevant files, never execute it."""
from pathlib import Path,PurePosixPath
import tarfile,json,time
R=Path(__file__).resolve().parents[1]
archive=Path('/home/ma/fg360-sdk-decrypted.tar.gz')
dest=Path('/home/ma/fg360-sdk-reference');dest.mkdir(exist_ok=True)
index=R/'evidence/sdk-full-index.jsonl';selected=[];total=0;size=0;last=time.monotonic()
with index.open('w') as log,tarfile.open(archive,'r|gz') as sdk:
 for m in sdk:
  total+=1;size+=m.size
  log.write(json.dumps({'path':m.name,'size':m.size})+'\n')
  if not m.isfile():continue
  p=PurePosixPath(m.name);s=m.name.lower()
  if p.is_absolute() or '..' in p.parts:continue
  kernel='ext_kernel-4.19/' in s and any('/'+d+'/' in s for d in ['drivers/i2c','drivers/power/supply','drivers/misc/mediatek/pmic','drivers/clk/mediatek','drivers/usb/mtu3','drivers/phy/mediatek','drivers/misc/mediatek/thermal','drivers/thermal'])
  modem=any(x in s for x in ['mipc','/ims','/sms','cricli','crid/','atcid','ril/','telephony']) and '/package/' in s
  source=p.suffix.lower() in ['.c','.h','.cpp','.sh','.xml','.conf','.json','.lua','.mk','.txt','.dts','.dtsi','.config'] or p.name in ['Makefile','Kconfig','Config.in']
  library=modem and ('.so' in p.name or p.name in ['mipc_wan_cli','mtk_imsm','imsd','atcid','crid','cricli'])
  if (kernel and source or modem and (source or library)) and m.size<=50*1024*1024:
   target=dest/str(p);target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(sdk.extractfile(m).read());selected.append({'path':m.name,'bytes':m.size})
  if time.monotonic()-last>20:
   print(f'SDK index: {total} entries, {len(selected)} relevant files',flush=True);last=time.monotonic()
report={'archive':str(archive),'bytes':archive.stat().st_size,'members':total,'uncompressed_bytes':size,'source_directory':str(dest),'selected':selected}
(R/'evidence/sdk-full-extraction.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='selected'},indent=2))
