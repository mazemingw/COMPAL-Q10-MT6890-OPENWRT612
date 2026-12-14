"""Overlay only Q10 PCIe0, read-only LK devinfo and NXP API configuration."""
from pathlib import Path
import sys, shutil, hashlib, json
from prepare_nand_readonly import replace_once, body_span, re

ROOT=Path(__file__).resolve().parents[1]
kernel=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
ref=ROOT/'reference/telstra-5g-modem-2/kernel-port/backport'
files={}
for name in ['drivers/pci/controller/pcie-mediatek-gen3.c','drivers/phy/mediatek/phy-mtk-pcie.c']:
    b=(ref/name).read_bytes();files[name]=hashlib.sha256(b).hexdigest();shutil.copyfile(ref/name,kernel/name)
host=kernel/'drivers/pci/controller/pcie-mediatek-gen3.c'
s=host.read_text()
s=replace_once(s,'#include <linux/phy/phy.h>','#include <linux/phy/pcie.h>\n#include <linux/phy/phy.h>')
s=replace_once(s,'phy_set_mode(port->phy, PHY_MODE_PCIE_RC);','phy_set_mode_ext(port->phy, PHY_MODE_PCIE, PHY_MODE_PCIE_RC);')
s=replace_once(s,'static int mtk_pcie_remove(struct platform_device *pdev)','static void mtk_pcie_remove(struct platform_device *pdev)')
s=replace_once(s,'\tmtk_pcie_irq_teardown(port);\n\tmtk_pcie_power_down(port);\n\n\treturn 0;\n}',
               '\tmtk_pcie_irq_teardown(port);\n\tmtk_pcie_power_down(port);\n}')
s=replace_once(s,'struct resource *regs, *bus;','struct resource *regs;')
s=replace_once(s,'\terr = pci_parse_request_of_pci_ranges(dev, windows, &bus);\n\tif (err)\n\t\treturn err;\n\n\tport->busnr = bus->start;',
'''\t/* Parsed by devm_pci_alloc_host_bridge in 6.12. */
\t{
\t\tstruct resource_entry *win;
\t\tport->busnr = 0;
\t\tresource_list_for_each_entry(win, windows) {
\t\t\tif (win->res->flags & IORESOURCE_BUS) {
\t\t\t\tport->busnr = win->res->start;
\t\t\t\tbreak;
\t\t\t}
\t\t}
\t}''')
s=replace_once(s,'\tpm_runtime_enable(dev);\n\tpm_runtime_get_sync(dev);',
'''\tpm_runtime_enable(dev);
\terr = pm_runtime_resume_and_get(dev);
\tif (err < 0) {
\t\tpm_runtime_disable(dev);
\t\tgoto err_mac_rst;
\t}''')
s=replace_once(s,'\t\terr = phy_init(port->phy);\n\t\tif (err)\n\t\t\tdev_notice(dev, "failed to initialize phy impedance select, follow the default\\n");',
'''\t\terr = phy_init(port->phy);
\t\tif (err) {
\t\t\tdev_err(dev, "Q10 PCIe calibration failed; stopping probe\\n");
\t\t\tgoto err_mac_rst;
\t\t}''')
# Keep the already working SoC voltage; no vendor PCIe voltage SMCs in this trial.
a=s.index('\t\t/* set vcore 550mV')
b=s.index('\n\n\t\treturn 0;',a)
s=s[:a]+'\t\tdev_info(port->dev, "Q10 PCIe trial preserves current vcore\\n");'+s[b:]
a,b=body_span(s,'mtk_pcie_set_link_speed');part=s[a:b].replace('\tint err;\n','');s=s[:a]+part+s[b:]
for name in ['mtk_pcie_vcore_550_millivolt','mtk_pcie_vcore_600_millivolt','mtk_pcie_vcore_smc']:
    a,b=body_span(s,name)
    definition=re.search(r'\b'+name+r'\s*\([^;{}]*\)\s*\{',s)
    line=s.rfind('\n',0,definition.start())+1
    s=s[:line]+s[b+1:]
# Vendor loopback exports retain an incomplete port copy and are not used here.
s=re.sub(r'/\*begin: modify pcie_loopback_test,by laizhenhao,2021\.06\.25\*/.*?/\*end: modify pcie_loopback_test,by laizhenhao,2021\.06\.25\*/', '', s, flags=re.S)
assert 'port_tmp' not in s and 'EXPORT_SYMBOL(power_' not in s
a,b=body_span(s,'mtk_pcie_clk_init')
s=s[:a]+'''
	struct device *dev = port->dev;
	struct device_node *np = dev->of_node;
	int count = of_clk_get_parent_count(np), i, err;
	struct clk *clk;
	port->num_clks = 0;
	if (count <= 0) return count ? count : -EINVAL;
	port->clks = devm_kcalloc(dev, count, sizeof(*port->clks), GFP_KERNEL);
	if (!port->clks) return -ENOMEM;
	for (i = 0; i < count; i++) {
		clk = of_clk_get(np, i);
		if (IS_ERR(clk)) { err = PTR_ERR(clk); goto unwind; }
		err = clk_prepare_enable(clk);
		if (err) { clk_put(clk); goto unwind; }
		port->clks[i] = clk;
	}
	port->num_clks = count;
	return 0;
unwind:
	while (--i >= 0) {
		clk_disable_unprepare(port->clks[i]);
		clk_put(port->clks[i]);
	}
	return err;
'''+s[b:]
s=replace_once(s,'if (!chip_id) {','if (!chip_id || len < sizeof(*chip_id)) {\n\t\t\tof_node_put(node);')
s=replace_once(s,'\tport->sw_ver = chip_id->sw_ver;','\tport->sw_ver = chip_id->sw_ver;\n\tof_node_put(node);')
s=replace_once(s,'static void mtk_pcie_pre_init_mt6890','static int mtk_pcie_pre_init_mt6890')
s=replace_once(s,'phy_mode = ioremap(0x10005000, 0x1000);','phy_mode = ioremap(0x10005000, 0x1000);\n\tif (!phy_mode) return -ENOMEM;')
a,b=body_span(s,'mtk_pcie_pre_init_mt6890');s=s[:b]+'\treturn 0;\n'+s[b:]
s=replace_once(s,'\tmtk_pcie_pre_init_mt6890(port);','\terr = mtk_pcie_pre_init_mt6890(port);\n\tif (err) return err;')
host.write_text(s)
phy=kernel/'drivers/phy/mediatek/phy-mtk-pcie.c';s=phy.read_text()
s=replace_once(s,'#include <linux/phy/phy.h>','#include <linux/phy/pcie.h>\n#include <linux/phy/phy.h>')
s=replace_once(s,'static int mtk_pcie_phy_set_mode(struct phy *phy, enum phy_mode mode)',
               'static int mtk_pcie_phy_set_mode(struct phy *phy, enum phy_mode mode, int submode)')
s=replace_once(s,'pcie_phy->mode = mode;','pcie_phy->mode = submode;')
s=replace_once(s,'struct of_phandle_args *args)','const struct of_phandle_args *args)')
s=replace_once(s,'\tpm_runtime_get_sync(pcie_phy->dev);','\tret = pm_runtime_resume_and_get(pcie_phy->dev);\n\tif (ret < 0) return ret;')
s=replace_once(s,'dev_err(pcie_phy->dev, "failed to enable pipe_clk\\n");\n\t\t\treturn ret;',
               'dev_err(pcie_phy->dev, "failed to enable pipe_clk\\n");\n\t\t\tpm_runtime_put_sync(pcie_phy->dev);\n\t\t\treturn ret;')
phy.write_text(s)

def append(path,marker,value):
    p=kernel/path;s=p.read_text()
    if marker not in s:p.write_text(s.rstrip()+'\n\n'+value+'\n')

for source,dest in [('q10-devinfo.c','drivers/nvmem/q10-devinfo.c'),
                    ('q10_devinfo.h','drivers/nvmem/q10_devinfo.h'),
                    ('mt6890-q10-pcie-pm.h','drivers/pmdomain/mediatek/mt6890-q10-pcie-pm.h')]:
    shutil.copyfile(ROOT/'port/radio1'/source,kernel/dest)
append('drivers/nvmem/Kconfig','config NVMEM_Q10_DEVINFO','config NVMEM_Q10_DEVINFO\n\tbool "Q10 read-only LK devinfo"\n\tdepends on OF\n\tselect NVMEM')
append('drivers/nvmem/Makefile','CONFIG_NVMEM_Q10_DEVINFO','obj-$(CONFIG_NVMEM_Q10_DEVINFO) += q10-devinfo.o')
p=kernel/'drivers/pmdomain/mediatek/mtk-pm-domains.c';s=p.read_text()
if 'mt6890-q10-pcie-pm.h' not in s:
    s=replace_once(s,'#include "mt8365-pm-domains.h"','#include "mt8365-pm-domains.h"\n#include "mt6890-q10-pcie-pm.h"')
    s=replace_once(s,'static const struct of_device_id scpsys_of_match[] = {',
        'static const struct of_device_id scpsys_of_match[] = {\n\t{ .compatible = "compal,q10-pcie-power-controller", .data = &q10_pcie_scpsys_data },')
    p.write_text(s)
append('drivers/net/wireless/Kconfig','Kconfig.q10-nxp','source "drivers/net/wireless/Kconfig.q10-nxp"')
(kernel/'drivers/net/wireless/Kconfig.q10-nxp').write_text((ROOT/'reference/nxp-mwifiex/Kconfig').read_text())
(out/'radio-source-provenance.json').write_text(json.dumps({'pinned_reference_raw_sources':files,
 'ethernet_ported':False,'modem_driver_enabled':False,'pcie_ports_enabled':[0],
 'power_domains':[1,17],'power_on_deferred_to_manual_driver_load':True,
 'calibration_source':'bounded read-only copy of the same device LK atag,devinfo',
 'calibration_or_power_failure_aborts_probe':True},indent=2)+'\n')
print('Prepared Q10 PCIe0 only, bounded LK calibration and NXP API configuration.')
