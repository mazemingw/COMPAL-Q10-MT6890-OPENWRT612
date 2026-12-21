"""Compile-only SDK audit. Never install or load resulting objects."""
import pathlib as p,shutil,subprocess
k=p.Path('build/p12-linux-6.12.118').resolve()
src=p.Path('out/p12/hnat-port')
dst=p.Path('out/p14/hnat-check').resolve()
dst.mkdir(exist_ok=True)
for f in src.glob('*.[ch]'):shutil.copyfile(f,dst/f.name)
(dst/'Makefile').write_text((src/'Makefile').read_text().replace('HASH3','HASH1'))
# Use the public DMA mask API. Actual coherent DMA domain and mappings
# must still come from SoC platform probe before a hardware trial.
h=dst/'hook_ext.c'
s=h.read_text();i=s.index('void hwnat_setup_dma_ops');j=s.index('EXPORT_SYMBOL(hwnat_setup_dma_ops);',i)
h.write_text(s[:i]+s[j+len('EXPORT_SYMBOL(hwnat_setup_dma_ops);'):])
h=dst/'ra_nat.c'
s=h.read_text().replace('hwnat_setup_dma_ops(&pdev->dev, FALSE);','if (dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(32))) { platform_device_put(pdev); return -EIO; }')
h.write_text(s)
with (dst/'compile.log').open('w') as f:
 ret=subprocess.run(['make','-C',str(k),'ARCH=arm64','CROSS_COMPILE=aarch64-linux-gnu-','M='+str(dst),'-j4','modules'],stdout=f,stderr=subprocess.STDOUT)
print('PPE modpost',ret.returncode)
for item in [l for l in (dst/'compile.log').read_text().splitlines() if 'error:' in l.lower()][:6]:print(item)
for word in ['medmcu_hnat_info_host_base_virt','arch_setup_dma_ops']:
 print(word,'exported:',word in (k/'Module.symvers').read_text())
