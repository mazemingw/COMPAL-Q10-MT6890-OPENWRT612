from pathlib import Path
import subprocess,shutil,os
root=Path(__file__).resolve().parents[2]
w=root/'reference/air6-p17/webui'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=w,text=True).strip()=='9cc0386fedb4fbaf84c67508acfde1d9715f0727'
if not (w/'node_modules/vite').exists():
 subprocess.run(['npm.cmd' if os.name=='nt' else 'npm','ci','--ignore-scripts','--no-audit','--no-fund'],cwd=w,check=True)
shutil.copyfile(Path(__file__).with_name('Air6.tsx'),w/'src/Q10.tsx')
(w/'q10.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CAT Q10 · Air6</title><body><div id="root"></div><script type="module" src="./src/Q10.tsx"></script></body></html>',encoding='utf8')
out=root/'out/p17/air6'
out.parent.mkdir(parents=True,exist_ok=True)
(w/'p17.mjs').write_text("""import {build} from 'vite';await build({base:'./',build:{rollupOptions:{input:'q10.html'},outDir:'dist-q10'}});""")
subprocess.run(['node','p17.mjs'],cwd=w,check=True)
for old in (out/'assets').glob('q10-*'):
 if old.suffix in ['.js','.css'] and not (w/'dist-q10/assets'/old.name).exists():old.unlink()
shutil.copytree(w/'dist-q10',out,dirs_exist_ok=True)
(out/'q10.html').replace(out/'index.html')
(out/'NOTICE.txt').write_text('Air6 components and styles: https://github.com/inotdream/rg620t-air6-webui commit 9cc0386fedb4fbaf84c67508acfde1d9715f0727\nQ10 bindings and dashboard: port/product17/Air6.tsx\n')
shutil.make_archive(str(out),'gztar',out)
