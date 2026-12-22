"""Read-only post-build checks for both actual outputs of Q10Pack."""
from pathlib import Path
import hashlib,sys,xml.etree.ElementTree as et,json
s=Path(__file__).resolve().parent
root=s.parents[1]
o=root/'out/lab39'
def sha(f):
 h=hashlib.sha256()
 with f.open('rb') as stream:
  while (b:=stream.read(2**20)):h.update(b)
 return h.hexdigest()
def read(p):return p.read_text(encoding='utf-8-sig').strip()
assert __debug__
layout=json.loads((root/'layouts/compal-cat-q10-nand-v1.json').read_bytes())['partitions']
assert len(layout)==44
variants=['update'] if '--update-only' in sys.argv else ['update','full']
for v in variants:
 d=Path(read(o/('test-'+v+'.txt')))
 assert d.parent.samefile(Path.home()/'Downloads') and d.name.startswith('Q10_P20_Lab39_'+v.capitalize()+'_')
 entry=et.parse(d/('flash-'+v+'.xml'))
 assert Path(entry.findtext('dagent')).samefile(d/'DA_Q10_FULL_RECOVERY.bin')
 scatter=d/('scatter-'+v+'.xml')
 assert Path(entry.findtext('scatter')).samefile(scatter)
 parts=et.parse(scatter).findall('.//partition_index')
 assert len(parts)==45 and parts[-1].findtext('is_download')=='false'
 count=0
 for part,ref in zip(parts,layout):
  name=part.findtext('partition_name')
  assert name==ref['name']
  assert ref['offset']==int(part.findtext('linear_start_addr'),0)==int(part.findtext('physical_start_addr'),0)
  assert ref['bytes']==int(part.findtext('partition_size'),0)
  enabled=part.findtext('is_download')=='true'
  assert enabled==(v=='full' or name in ['boot_a','boot_b','rootfs_a'])
  if not enabled:continue
  count+=1
  img=d/part.findtext('file_name')
  assert img.is_file() and 0<img.stat().st_size<=ref['bytes']
  if name in ['boot_a','boot_b','rootfs_a']:
   assert sha(img)==read(s/('boot.sha256' if name.startswith('boot') else 'rootfs.sha256'))
 sums=read(d/'SHA256SUMS').splitlines()
 for line in sums:
  digest,name=line.split('  ',1)
  assert sha(d/name)==digest
 print(d.name,count,'partitions',len(sums),'files verified')
 assert count==(44 if v=='full' else 3)
print('Image',sha(o/'Image'))
print('Signed boot',read(s/'boot.sha256'))
print('Rootfs',read(s/'rootfs.sha256'))
print('EXE',sha(root/'out/q10pack/Q10Pack-P20-Lab39.exe'))
assert (o/'power.js').read_bytes()==(s/'power.js').read_bytes()
assert b'Lab39 built-in MTU3 ready' in (o/'Image').read_bytes() and b'bc12-recover' in (o/'Image').read_bytes()
assert 'LAB39_5G_ON_2G_OFF' in read(o/'firmware.log')
for c in ['CRYPTO_GCM','CRYPTO_AES_ARM64_CE_BLK','CRYPTO_GHASH_ARM64_CE','CRYPTO_CHACHA20POLY1305','TUN','NFT_TPROXY','NFT_SOCKET','Q10_RT9467','USB_MTU3','USB_MTU3_DUAL_ROLE','USB_XHCI_MTK','PHY_MTK_TPHY','SPMI_MTK_PMIF']:
 assert 'CONFIG_'+c+'=y' in read(o/'config')
initcalls='\n'.join(line for line in read(o/'builtin.log').splitlines() if '__initcall' in line)
seq=[initcalls.index(n) for n in ('mtk_tphy_driver_init','mtk_spmi_driver_init','q10_sgm7220_driver_init','q10_power_driver_init','q10_mtu3_init')]
assert sorted(seq)==seq and initcalls.index('xhci_mtk_init')<seq[-1]
assert 'ARM64 early init' in read(o/'test.log')
assert 'q10_power_driver_init' in read(o/'builtin.log')
assert 'Lab39 early sink and handoff passed' in read(o/'test.log')
assert 'Lab39 modem power tests passed' in read(o/'test.log')
assert 'CoreMark idle gating' in read(o/'test.log')
assert 'LAB39_DIRECT_DPMAIF_SOFTWARE_OK' in read(o/'compile.log')
for key in ('MTK_TINYSYS_MEDMCU_SUPPORT','HW_NAT'):
 assert 'CONFIG_'+key+'=y' not in read(o/'config')
assert 'q10_ppe_defer' not in read(o/'flow.asm')
assert 'LAB39_SMS_OK' in read(o/'test.log')
assert 'PASS ARM64 Lua and C voice bridge' in read(o/'test.log')
assert 'PASS ETA charge' in read(o/'test.log') and 'PASS ARM64 ETA labels' in read(o/'test.log')
assert b'eta_mode=%d' in (o/'Image').read_bytes()
assert read(o/'firmware.log').count('Q10_VOICE_PAYLOAD_SELFTEST_PASS')>=2
assert 'q10-mic-39' in read(o/'dial.js') and '上行音频诊断' in read(o/'dial.js')
assert '电池曲线' in read(o/'power.js')
assert 'PASS 50E: 256 CV/IR combinations' in read(o/'test.log')
assert 'PASS ARM64 50E telemetry' in read(o/'test.log')
assert b'Lab39 50E CV verification failed' in (o/'Image').read_bytes()
assert b'soc_50e=%d' in (o/'Image').read_bytes()
assert json.loads(read(o/'qemu-placement-test.json'))['placement_probe']['original_image_sha256']==sha(o/'Image')
assert json.loads(read(o/'qemu-placement-test.json'))['passed']
for view in ['flow.js','sms.js','index.js','q10summary.js','16_q10_battery.js','29_ports.js','overview.js']:
 expected=(s/view).read_bytes()
 if view=='overview.js':
  # menus.render relocates both links to the Modem menu before signing.
  for name in (b'apn',b'at'):
   route=b"'admin','services','q10-"+name+b"'"
   assert expected.count(route)==1
   expected=expected.replace(route,route.replace(b"'services'",b"'modem'"))
 assert (o/view).read_bytes()==expected,view
assert 'PASS ARM64 brief/status/detail' in read(o/'test.log')
print('LAB39_RELEASE_OK',variants)
