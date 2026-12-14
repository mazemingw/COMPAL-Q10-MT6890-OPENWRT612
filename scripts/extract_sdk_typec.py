from pathlib import Path
import tarfile
out=Path('/home/ma/fg360-sdk-typec');out.mkdir(exist_ok=True)
prefix='release_sdk/mtk/ext_kernel-4.19/drivers/misc/mediatek/typec/switch/'
with tarfile.open('/home/ma/fg360-sdk-decrypted.tar.gz','r|gz') as t:
 for m in t:
  if m.isfile() and m.name.startswith(prefix) and m.name.endswith(('.c','.h')):
   (out/Path(m.name).name).write_bytes(t.extractfile(m).read());print(Path(m.name).name,flush=True)
print('SDK_TYPEC_SOURCE_READY')
