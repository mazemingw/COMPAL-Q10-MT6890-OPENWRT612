"""Modem handover probe stage; vendor daemons/data are staged after SSH checks."""
import json
def apply_modem3(entries,put,out,root):
    for name in ['q10-usb-up','q10-wifi-probe']:
        s=entries['usr/sbin/'+name][2].decode().replace('*-q10-openwrt-radio1)', '*-q10-openwrt-modem3)')
        put('usr/sbin/'+name,s,0o755)
    for name in ['spmi-mtk-pmif.ko','q10_rf_pmic.ko']:
        entries['lib/q10/'+name]=('file',0o644,(out/name).read_bytes())
    put('usr/sbin/q10-modem-pmic-probe',(root/'port/modem1/q10-modem-pmic-probe').read_text(),0o755)
    for name in ['iw','hostapd','hostapd_cli']:
        entries['usr/sbin/'+name]=('file',0o755,(root/'out/openwrt-radio1-runtime'/name).read_bytes())
    for name in ['regulatory.db','regulatory.db.p7s']:
        entries['lib/firmware/'+name]=('file',0o644,(root/'reference/wireless-regdb-2026.09.03'/name).read_bytes())
    put('usr/sbin/q10-modem-probe',(root/'port/modem1/q10-modem-probe').read_text().replace('*-q10-openwrt-modem1)', '*-q10-openwrt-modem3)'),0o755)
    put('etc/config/system',entries['etc/config/system'][2].decode().replace('Q10-RADIO1','Q10-MODEM3'))
    meta=json.loads(entries['etc/q10-build.json'][2]);meta.update(stage='openwrt-modem3', md_power_fix='MD1 primary PWR_STATUS ACK; secondary status stays asserted on Q10',
        modem='Q10 LK handover and transport registration probe; vendor daemons not started automatically',
        country='CN; signed upstream regulatory database included',
        pmic='Manual MT6330 primary SPMI, identity check, 24 source-verified masked RF LP fields; no voltage writes',
        hardware_network_wifi_modem='USB/WiFi previously tested; this kernel needs hardware validation')
    put('etc/q10-build.json',json.dumps(meta,indent=2)+'\n')
