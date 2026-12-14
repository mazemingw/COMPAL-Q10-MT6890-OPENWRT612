"""Overlay only the reference MT6890 clock/pinctrl code and register Q10."""
from pathlib import Path
import hashlib
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
kernel = Path(sys.argv[1]).resolve()
source = ROOT / 'reference/telstra-5g-modem-2/kernel-port/backport'
files = ['drivers/clk/mediatek/clk-mt6890.c',
         'drivers/pinctrl/mediatek/pinctrl-mt6880.c',
         'drivers/pinctrl/mediatek/pinctrl-mtk-mt6880.h',
         'include/dt-bindings/clock/mt6890-clk.h',
         'include/dt-bindings/pinctrl/mt6880-pinfunc.h']
hashes = {}
for name in files:
    shutil.copyfile(source / name, kernel / name)
    hashes[name] = hashlib.sha256((source / name).read_bytes()).hexdigest()
shutil.copyfile(ROOT / 'port/mt6890-q10.dts', kernel / 'arch/arm64/boot/dts/mediatek/mt6890-q10.dts')


def append(name, marker, text):
    p = kernel / name
    old = p.read_text()
    if marker not in old:
        p.write_text(old.rstrip() + '\n\n' + text + '\n')


append('drivers/clk/mediatek/Kconfig', 'config COMMON_CLK_MT6890', '''config COMMON_CLK_MT6890
\tbool "MediaTek MT6890 clocks (Q10 stage 1)"
\tdepends on ARM64 || COMPILE_TEST
\tselect COMMON_CLK_MEDIATEK''')
append('drivers/clk/mediatek/Makefile', 'CONFIG_COMMON_CLK_MT6890', 'obj-$(CONFIG_COMMON_CLK_MT6890) += clk-mt6890.o')
append('drivers/pinctrl/mediatek/Kconfig', 'config PINCTRL_MT6880', '''config PINCTRL_MT6880
\tbool "MediaTek MT6880/MT6890 pin controller"
\tdepends on OF && (ARM64 || COMPILE_TEST)
\tselect PINCTRL_MTK_PARIS''')
append('drivers/pinctrl/mediatek/Makefile', 'CONFIG_PINCTRL_MT6880', 'obj-$(CONFIG_PINCTRL_MT6880) += pinctrl-mt6880.o')
append('arch/arm64/boot/dts/mediatek/Makefile', 'mt6890-q10.dtb', 'dtb-$(CONFIG_ARCH_MEDIATEK) += mt6890-q10.dtb')
(ROOT / 'out').mkdir(exist_ok=True)
(ROOT / 'out/reference-files.json').write_text(json.dumps(hashes, indent=2) + '\n')
print('Q10 stage 1: five reference files + Q10 DTS; no Telstra apply.py changes')
