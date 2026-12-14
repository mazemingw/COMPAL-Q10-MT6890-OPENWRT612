"""Manual Q10 PCIe/NXP stage; no AP or modem startup."""
import hashlib,json

def apply_radio1(entries, put, out, root):
    for name in ['phy-mtk-pcie.ko','pcie-mediatek-gen3.ko','mlan.ko','moal.ko']:
        entries['lib/q10/'+name]=('file',0o644,(out/name).read_bytes())
    for name in ['q10-wifi-probe','q10-wifi-driver-up']:
        put('usr/sbin/'+name,(root/'port/radio1'/name).read_text(),0o755)
    up=entries['usr/sbin/q10-usb-up'][2].decode().replace('*-q10-openwrt-usb1)', '*-q10-openwrt-radio1)')
    put('usr/sbin/q10-usb-up',up,0o755)
    system=entries['etc/config/system'][2].decode().replace('Q10-USB1','Q10-RADIO1')
    put('etc/config/system',system)
    source=root/'rootfs/official/lib/firmware/nxp/pcieuart9098_combo_v1.bin'
    firmware=source.read_bytes()
    entries['lib/firmware/nxp/pcieuart9098_combo_v1.bin']=('file',0o644,firmware)
    (out/'nxp-firmware-provenance.json').write_text(json.dumps({'source':str(source),
        'bytes':len(firmware),'sha256':hashlib.sha256(firmware).hexdigest(),
        'scope':'Original Q10 firmware, no foreign calibration or MAC data copied'},indent=2)+'\n')
    meta=json.loads(entries['etc/q10-build.json'][2]);meta.update(stage='openwrt-radio1',
        wifi='PCIe0/NXP manual probe, no AP auto-start',modem='Not enabled; filesystem/ABI audit in progress',
        ethernet='Skipped by user instruction')
    put('etc/q10-build.json',json.dumps(meta,indent=2)+'\n')
