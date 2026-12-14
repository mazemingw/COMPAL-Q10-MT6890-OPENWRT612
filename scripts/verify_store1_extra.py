# Executed within verify_openwrt_radio1.py after common USB/RAM/ABI checks.
require(json.loads((OUT/'devinfo-host-tests.json').read_text())['passed'], 'Bounded calibration reader ASan/UBSan tests')
require(json.loads((OUT/'pcie-clock-host-tests.json').read_text())['passed'], 'PCIe clock allocation and failure cleanup ASan/UBSan tests')
firmware=(ROOT/'rootfs/official/lib/firmware/nxp/pcieuart9098_combo_v1.bin').read_bytes()
require(entries['lib/firmware/nxp/pcieuart9098_combo_v1.bin'][1]==firmware, 'Original Q10 NXP firmware byte-exact')
require(len(firmware)==865088, 'Original Q10 firmware size')
require(len((OUT/'modules.SHA256SUMS').read_text().splitlines())==13, 'Thirteen matching custom modules')
require(new['/efuse@11ec0000']['compatible']==b'compal,q10-lk-devinfo\0', 'Calibration uses LK copy provider')
usb,_=read_fdt((ROOT/'out/openwrt-usb1/mt6890-q10-openwrt-usb1.dtb').read_bytes())
for node,props in usb.items():
    for prop,value in props.items():
        if node=='/efuse@11ec0000' and prop=='compatible':continue
        if node=='/nfi@11005000' and prop=='compatible':continue
        require(new[node].get(prop)==value, 'USB1 DT property preserved '+node+':'+prop)
pcie=new['/pcie@11280000'];stockpcie=stock['/pcie@11280000']
for prop in ['reg','reg-names','interrupts','bus-range','ranges','max-link-speed','wake-gpio']:
    if prop=='wake-gpio':
        require(pcie[prop][4:]==stockpcie[prop][4:], 'PCIe0 wake GPIO number and polarity')
    else:require(pcie[prop]==stockpcie[prop], 'Stock PCIe0 '+prop)
require(pcie['clocks']==b''.join(struct.pack('>II',infra,x) for x in [39,41,98,86,113]), 'Stock PCIe0 clock IDs')
require(new['/phy@11e40000']['reg']==stock['/phy0@11e40000']['reg'], 'Stock PCIe0 PHY windows')
domains=[n for n in new if n.startswith('/syscon@10006000/power-controller/power-domain@')]
require(len(domains)==3 and sorted(struct.unpack('>I',new[n]['reg'])[0] for n in domains)==[1,7,17], 'Only PCIe0 MAC/PHY and MD1 domains')
require(not any(n.startswith('/pcie@') and n!='/pcie@11280000' and '/pcie@11280000/' not in n for n in new), 'No other PCIe controller enabled')
for n in ['q10-wifi-probe','q10-wifi-driver-up']:
    require(entries['usr/sbin/'+n][1]==(ROOT/'port/radio1'/n).read_bytes().replace(b'*-q10-openwrt-radio1)',b'*-q10-openwrt-store1)'), 'Reviewed manual WiFi script '+n)
require(not any(b'q10-wifi' in payload for name,(fields,payload) in entries.items() if name.startswith(('etc/init.d/','etc/rc.d/')) or name=='etc/rc.local'), 'WiFi bootstrap goes through reviewed service helper')
require(not any(name.endswith('/'+x) for name in entries for x in ['nvram_daemon','ccci_fsd','ccci_mdinit']), 'No modem daemon activated in RADIO1')
source=(ROOT/'build/openwrt-store1/linux-6.12.118/drivers/pci/controller/pcie-mediatek-gen3.c').read_text()
require('mtk_pcie_vcore_' not in source, 'Vendor PCIe voltage SMC helpers removed')
require('devm_kcalloc(dev, count, sizeof(*port->clks), GFP_KERNEL)' in source and 'port_tmp' not in source, 'Correct pointer-array allocation; unsafe loopback copies removed')
require('Q10 PCIe calibration failed; stopping probe' in source and 'pm_runtime_resume_and_get(dev)' in source, 'PCIe calibration/power failure aborts probe')
require(json.loads(entries['etc/q10-build.json'][1])['ethernet']=='Skipped by user instruction', 'Ethernet skipped explicitly')

require(json.loads((OUT/'modem-guard-host-tests.json').read_text())['passed'], 'Actual MD power and LK tag ASan/UBSan tests')
for symbol in ['ccci_init','ccci_util_init','ccmni_init','md_cd_init','dpmaif_dump_reg']:
    require(re.search(r' '+symbol+r'$',(ROOT/'build/openwrt-store1/linux-6.12.118/System.map').read_text(),re.M), 'Linked modem symbol '+symbol)
for line in ['CONFIG_MTK_ECCCI_DRIVER=y','CONFIG_MTK_ECCCI_CCIF=y','CONFIG_MTK_NET_CCMNI=y','CONFIG_MTK_MD1_SUPPORT=24','# CONFIG_MTK_ECCCI_CLDMA is not set','CONFIG_PM_WAKELOCKS=y']:
    require(line in config,'Q10 stock modem profile '+line)
for name in ['iw','hostapd','hostapd_cli']:
    require(entries['usr/sbin/'+name][1]==(ROOT/'out/openwrt-radio1-runtime'/name).read_bytes(), 'Reviewed userspace tool '+name)
for name in ['regulatory.db','regulatory.db.p7s']:
    require(entries['lib/firmware/'+name][1]==(ROOT/'reference/wireless-regdb-2026.09.03'/name).read_bytes(), 'Signed regulatory file '+name)
require('CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y' in config,'Kernel regulatory signature enforcement retained')
require(entries['usr/sbin/q10-modem-probe'][1]==(ROOT/'port/modem1/q10-modem-probe').read_bytes().replace(b'*-q10-openwrt-modem1)',b'*-q10-openwrt-store1)'),'Reviewed modem probe script')
selected=json.loads((ROOT/'evidence/wifi-modem-plan/modem1-dt-source.json').read_text())['nodes']
for node in selected:
    for prop,value in stock[node].items():
        if prop in ['phandle','linux,phandle','clocks','power-domains','interrupt-parent'] or prop.startswith('GPIO_'):continue
        require(new[node].get(prop)==value,'Stock modem DT '+node+':'+prop)
require(new['/mddriver']['clocks']==b''.join(struct.pack('>II',infra,x) for x in [44,47,36,37,87,88,100]),'Q10 CCIF clock IDs')
require(new['/dpmaif@10014000']['clocks']==b''.join(struct.pack('>II',infra,x) for x in [97,52]),'Q10 DPMAIF clock IDs')
require(struct.unpack('>II',new['/mddriver']['power-domains'])[1]==7,'Q10 MD1 domain ID')
require(b'q10-modem-probe' not in entries['etc/rc.local'][1],'No modem startup in rc.local')

require(json.loads((OUT/'modem-dump-host-tests.json').read_text())['passed'],'MMIO tail regression and bounds tests')
require(json.loads((OUT/'rf-pmic-host-tests.json').read_text())['passed'],'Masked RF LP PMIC fault tests')
require('CONFIG_SPMI=y' in config and 'CONFIG_SPMI_MTK_PMIF=m' in config,'Manual SPMI controller enabled')
spmi=new['/spmi@10026000']
require(spmi['reg']==stock['/spmi@10026000']['reg'],'Q10 primary PMIF and SPMI master MMIO unchanged')
require(spmi['clocks']==struct.pack('>6I',infra,2,infra,1,struct.unpack('>I',new['/topckgen@10000000']['phandle'])[0],191),'Q10 PMIF clock IDs')
require(new['/spmi@10026000/pmic@4']['reg']==struct.pack('>2I',4,0),'Q10 PMIC USID 4')
require('q10_rf_pmic.ko' in (OUT/'modules.SHA256SUMS').read_text(),'Manual RF PMIC module included')
require(entries['usr/sbin/q10-modem-pmic-probe'][1]==(ROOT/'port/modem1/q10-modem-pmic-probe').read_bytes().replace(b'q10-openwrt-modem3)',b'q10-openwrt-store1)'),'Reviewed PMIC read-only probe helper')

import crypt,tarfile,io
shadow=entries['etc/shadow'][1].decode().splitlines()
root_hash=next(x.split(':')[1] for x in shadow if x.startswith('root:'))
require(crypt.crypt('password',root_hash)==root_hash,'Requested root password hash')
require(b"option key '12345678'" in entries['etc/config/q10_wifi'][1],'Requested WiFi password default')
require(entries['usr/sbin/q10-autostart'][1]==(ROOT/'port/store1/q10-autostart').read_bytes(),'Reviewed automatic Q10 bootstrap')
require(entries['lib/preinit/81_q10_persist'][1]==(ROOT/'port/store1/81_q10_persist').read_bytes(),'Owned volume preinit hook')
require(entries['etc/rc.d/S99q10-services'][1].rstrip(b'\0')==b'../init.d/q10-services','Enabled boot service')
require(all(line in config for line in ['CONFIG_MTD_UBI=y','CONFIG_UBIFS_FS=y','CONFIG_OVERLAY_FS=y']),'UBI/UBIFS/overlay kernel integration')
require(json.loads((OUT/'store-policy-tests.json').read_text())['passed'],'Scoped opcode/owner/range production gate tests')
require(json.loads((OUT/'store-pmt-tests.json').read_text())['passed'],'Only user_data partition is writable in parser')
require(json.loads((OUT/'ownership-tests.json').read_text())['passed'],'Actual ARM64 ownership inspector corrupt-input tests')
store=ROOT/'build/openwrt-store1/nand-store'
for name in ['q10_store_core.h','q10_store_policy.h']:
 require((store/'include/internal'/name).read_bytes()==(ROOT/'port/nand-store'/name).read_bytes(),'Compiled storage policy header '+name)
require((store/'q10_store_policy.c').read_bytes()==(ROOT/'port/nand-store/q10_store_policy.c').read_bytes(),'Compiled owning-operation policy')
require((store/'driver/bbt/bbt.c').read_bytes()==(ROOT/'port/nand-readonly/bbt_readonly.c').read_bytes(),'Global BBT stays permanently read-only')
payload=entries['lib/q10/q10-cell-private.tar.gz'][1]
require(sha(payload)==json.loads((OUT/'private-payload-summary.json').read_text())['archive_sha256'],'Private boot payload unchanged')
with tarfile.open(fileobj=io.BytesIO(payload)) as tar:
 hashes=tar.extractfile('q10-cell/SHA256SUMS').read().decode().splitlines()
 for line in hashes:
  digest,name=line.split();require(sha(tar.extractfile('q10-cell/'+name).read())==digest,'Private RAM payload hash '+name)
 protected=tar.extractfile('q10-cell/PROTECTED.SHA256SUMS').read().decode().splitlines()
 require(len(protected)==136,'All 136 protected files retained')
 for line in protected:
  digest,name=line.split();require(sha(tar.extractfile('q10-cell/'+name).read())==digest,'Protected original byte identity '+name)
 require('q10-cell/root/dev/block/md1img' not in tar.getnames(),'Unused firmware RAM copy omitted; LK still loads original firmware')
