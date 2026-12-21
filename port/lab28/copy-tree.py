from pathlib import Path
import os, sys, shutil
base, dest = map(Path, sys.argv[1:])
assert not any(dest.iterdir())
def copy(src, dst):
    path = Path(src).relative_to(base)
    mutable = ('drivers/q10/', 'drivers/net/q10ppe/', 'drivers/phy/mediatek/', 'drivers/usb/', 'include/generated/', 'arch/arm64/include/generated/', 'scripts/', 'usr/')
    if str(path).startswith(('drivers/', 'arch/', 'Documentation/', 'sound/', 'net/', 'fs/')) and not str(path).startswith(mutable) and path.suffix in {'.c','.h','.S','.dts','.dtsi','.rst','.yaml'} and not path.name.endswith('.mod.c') and os.stat(src).st_dev == dest.stat().st_dev:
        os.link(src,dst)
    else:
        shutil.copy2(src,dst)
shutil.copytree(base,dest,copy_function=copy,symlinks=True,dirs_exist_ok=True)
