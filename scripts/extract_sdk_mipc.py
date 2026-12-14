from pathlib import Path
import tarfile,io
wanted='release_sdk/mtk/prebuilt/modem/mt6890/evb6890v1_64_cpe_nand/mipc.release.tar.gz'
with tarfile.open('/home/ma/fg360-sdk-decrypted.tar.gz','r|gz') as sdk:
 for m in sdk:
  if m.name==wanted:
   blob=sdk.extractfile(m).read();dest=Path('/home/ma/fg360-mipc');dest.mkdir(exist_ok=True)
   with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as t:t.extractall(dest,filter='data')
   print('MIPC headers extracted',len(blob));break
 else:raise RuntimeError('MIPC archive not found')
