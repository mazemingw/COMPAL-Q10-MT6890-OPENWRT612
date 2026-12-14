# Executed within verify_openwrt_radio1.py after common USB/RAM/ABI checks.
require(json.loads((OUT/'devinfo-host-tests.json').read_text())['passed'], 'Bounded calibration reader ASan/UBSan tests')
require(json.loads((OUT/'pcie-clock-host-tests.json').read_text())['passed'], 'PCIe clock allocation and failure cleanup ASan/UBSan tests')
firmware=(ROOT/'rootfs/official/lib/firmware/nxp/pcieuart9098_combo_v1.bin').read_bytes()
require(entries['lib/firmware/nxp/pcieuart9098_combo_v1.bin'][1]==firmware, 'Original Q10 NXP firmware byte-exact')
require(len(firmware)==865088, 'Original Q10 firmware size')
require(len((OUT/'modules.SHA256SUMS').read_text().splitlines())==9, 'Nine matching custom modules')
require(new['/efuse@11ec0000']['compatible']==b'compal,q10-lk-devinfo\0', 'Calibration uses LK copy provider')
usb,_=read_fdt((ROOT/'out/openwrt-usb1/mt6890-q10-openwrt-usb1.dtb').read_bytes())
for node,props in usb.items():
    for prop,value in props.items():
        if node=='/efuse@11ec0000' and prop=='compatible':continue
        require(new[node].get(prop)==value, 'USB1 DT property preserved '+node+':'+prop)
pcie=new['/pcie@11280000'];stockpcie=stock['/pcie@11280000']
for prop in ['reg','reg-names','interrupts','bus-range','ranges','max-link-speed','wake-gpio']:
    if prop=='wake-gpio':
        require(pcie[prop][4:]==stockpcie[prop][4:], 'PCIe0 wake GPIO number and polarity')
    else:require(pcie[prop]==stockpcie[prop], 'Stock PCIe0 '+prop)
require(pcie['clocks']==b''.join(struct.pack('>II',infra,x) for x in [39,41,98,86,113]), 'Stock PCIe0 clock IDs')
require(new['/phy@11e40000']['reg']==stock['/phy0@11e40000']['reg'], 'Stock PCIe0 PHY windows')
domains=[n for n in new if n.startswith('/syscon@10006000/power-controller/power-domain@')]
require(len(domains)==2 and sorted(struct.unpack('>I',new[n]['reg'])[0] for n in domains)==[1,17], 'Only PCIe0 MAC and PHY domains')
require(not any(n.startswith('/pcie@') and n!='/pcie@11280000' and '/pcie@11280000/' not in n for n in new), 'No other PCIe controller enabled')
for n in ['q10-wifi-probe','q10-wifi-driver-up']:
    require(entries['usr/sbin/'+n][1]==(ROOT/'port/radio1'/n).read_bytes(), 'Reviewed manual WiFi script '+n)
require(not any(b'q10-wifi' in payload for name,(fields,payload) in entries.items() if name.startswith(('etc/init.d/','etc/rc.d/')) or name=='etc/rc.local'), 'No WiFi automatic startup')
require(not any(name.endswith('/'+x) for name in entries for x in ['nvram_daemon','ccci_fsd','ccci_mdinit']), 'No modem daemon activated in RADIO1')
source=(ROOT/'build/openwrt-radio1/linux-6.12.118/drivers/pci/controller/pcie-mediatek-gen3.c').read_text()
require('mtk_pcie_vcore_' not in source, 'Vendor PCIe voltage SMC helpers removed')
require('devm_kcalloc(dev, count, sizeof(*port->clks), GFP_KERNEL)' in source and 'port_tmp' not in source, 'Correct pointer-array allocation; unsafe loopback copies removed')
require('Q10 PCIe calibration failed; stopping probe' in source and 'pm_runtime_resume_and_get(dev)' in source, 'PCIe calibration/power failure aborts probe')
require(json.loads(entries['etc/q10-build.json'][1])['ethernet']=='Skipped by user instruction', 'Ethernet skipped explicitly')
