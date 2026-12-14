"""Automatic services and owned UBIFS overlay trial; credentials per user."""
import json,hashlib,re
def apply_store1(entries,put,out,root):
 for name in ['q10-usb-up','q10-usb-config','q10-wifi-probe','q10-modem-probe','q10-modem-pmic-probe']:
  path='usr/sbin/'+name
  put(path,entries[path][2].decode().replace('q10-openwrt-modem3)','q10-openwrt-store1)'),0o755)
 for name in ['q10-modem-ram-setup','q10-modem-devices-bind','q10-modem-ram-start']:
  text=(root/'port/modem1'/name).read_text().replace('*-q10-openwrt-modem[123])','*-q10-openwrt-modem[123]|*-q10-openwrt-store1)').replace('*-q10-openwrt-modem3)','*-q10-openwrt-modem3|*-q10-openwrt-store1)')
  text=text.replace("grep -q ' / tmpfs ' /proc/mounts", "grep -q ' / tmpfs ' /proc/mounts || { [ -r /tmp/q10/persistent ] && grep -q ' / overlay ' /proc/mounts; }")
  put('usr/sbin/'+name,text,0o755)
 put('usr/sbin/q10-wifi-cell-up',(root/'port/radio1/q10-wifi-cell-up').read_text().replace('q10-openwrt-modem3)','q10-openwrt-store1)'),0o755)
 for name in ['q10_pmt_store.ko','q10_nandx_store.ko']:
  entries['lib/q10/'+name]=('file',0o644,(out/name).read_bytes())
 entries['usr/sbin/q10-ubi']=('file',0o755,(out/'q10-ubi').read_bytes())
 payload=(out/'q10-cell-private.tar.gz').read_bytes()
 entries['lib/q10/q10-cell-private.tar.gz']=('file',0o600,payload)
 put('etc/q10/payload.SHA256SUMS',hashlib.sha256(payload).hexdigest()+'  /lib/q10/q10-cell-private.tar.gz\n',0o600)
 put('usr/sbin/q10-autostart',(root/'port/store1/q10-autostart').read_text(),0o755)
 put('etc/init.d/q10-services',(root/'port/store1/q10-services').read_text(),0o755)
 entries['etc/rc.d/S99q10-services']=('slink',0o777,'../init.d/q10-services')
 put('lib/preinit/81_q10_persist',(root/'port/store1/81_q10_persist').read_text(),0o644)
 shadow=entries['etc/shadow'][2].decode();password=(out/'root-password.hash').read_text().strip()
 assert password.startswith('$6$')
 shadow=re.sub(r'^root:[^:]*:',lambda m:'root:'+password+':',shadow,flags=re.M)
 put('etc/shadow',shadow,0o600)
 put('etc/config/q10_wifi',"config wifi 'main'\n option key '12345678'\n",0o600)
 put('etc/config/q10_cell',"config cell 'main'\n option apn 'cbnet'\n",0o600)
 put('etc/config/system',entries['etc/config/system'][2].decode().replace('Q10-MODEM3','Q10-STORE1'))
 meta=json.loads(entries['etc/q10-build.json'][2]);meta.update(stage='openwrt-store1',private_payload=True,automatic_services='USB then protected modem bootstrap, cbnet, dual-band AP',persistent_overlay='user_data only, ownership checked before arming; uninitialized falls back to RAM',new_bad_block_marking='denied; experimental writer fails closed on new bad blocks')
 put('etc/q10-build.json',json.dumps(meta,indent=2)+'\n')
