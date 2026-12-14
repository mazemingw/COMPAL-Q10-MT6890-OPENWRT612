"""Offline ELF/partition audit. Does not execute any vendor binary or contact Q10."""
from pathlib import Path
import hashlib, json, struct, re, gzip
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/wifi-modem-plan';OUT.mkdir(parents=True,exist_ok=True)

def elf(data):
    assert data[:6]==b'\x7fELF\x02\x01'
    machine=struct.unpack_from('<H',data,18)[0]
    phoff=struct.unpack_from('<Q',data,32)[0];ents,num=struct.unpack_from('<HH',data,54)
    ph=[struct.unpack_from('<IIQQQQQQ',data,phoff+i*ents) for i in range(num)]
    interp=next((data[x[2]:x[2]+x[5]].rstrip(b'\0').decode() for x in ph if x[0]==3),None)
    dynamic=[]
    for x in ph:
        if x[0]==2:
            for off in range(x[2],x[2]+x[5],16):
                tag,value=struct.unpack_from('<qQ',data,off)
                if tag==0:break
                dynamic.append((tag,value))
    strings=next((v for t,v in dynamic if t==5),None)
    needed=[];soname=None
    if strings is not None:
        load=next(x for x in ph if x[0]==1 and x[3]<=strings<x[3]+x[5])
        base=load[2]+strings-load[3]
        for tag,value in dynamic:
            if tag in (1,14):
                text=data[base+value:].split(b'\0',1)[0].decode()
                if tag==1:needed.append(text)
                else:soname=text
    return dict(machine=machine,interpreter=interp,needed=needed,soname=soname)

bins=['nvram_daemon','ccci_fsd','ccci_mdinit','mtk_netagent','mipc_wan_cli']
files=[ROOT/'rootfs/official/usr/bin'/x for x in bins]+list((ROOT/'rootfs/official/usr/lib').glob('*.so'))
result={'offline_only':True,'vendor_binaries_executed':False,'ethernet_skipped':True,'files':{}}
for p in files:
    data=p.read_bytes();info=elf(data)
    info.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    # Record path requirements, never device-specific data from partition payloads.
    words=re.findall(rb'[\x20-\x7e]{4,}',data)
    info['storage_paths']=sorted(set(x.decode() for x in words if x.startswith((b'/mnt/',b'/dev/block/',b'/dev/mtd',b'/data/',b'/tmp/nvram'))))
    result['files'][p.relative_to(ROOT).as_posix()]=info
manifest=json.loads((ROOT/'evidence/preflash/20261211-212808/manifest.json').read_text())
result['partition_formats']={}
for p in manifest['partitions']:
    if p['name'] not in ['protect','nvdata','nvram','mcf1_a','mcf2_a','md1img_a','md1dsp_a']:continue
    with gzip.open(ROOT/'evidence/preflash/20261211-212808'/p['file'],'rb') as f:
        data=f.read(262144+8192)
    result['partition_formats'][p['name']]={'mtd':p['mtd'],'bytes':p['bytes'],
        'ubi_header_at_start':data[:4]==b'UBI#','second_peb_ubi':data[262144:262148]==b'UBI#',
        'raw_ext4_superblock':data[1080:1082]==b'\x53\xef',
        'raw_squashfs_at_start':data[:4]==b'hsqs'}
result['next_dependencies']=['Port eCCCI/CCMNI/DPMAIF against Q10 DT and LK tags',
    'Resolve vendor shared libraries using pinned original rootfs, isolate from OpenWrt libraries',
    'Extract Q10 UBI volumes offline; verify calibration/identity files without publishing contents',
    'Provide verified RAM copies for daemon writable state and block-path assumptions',
    'Audit modem power/DVFS/thermal paths before modem startup']
(OUT/'modem-offline-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'binaries_audited':len(files),'partitions':result['partition_formats'],'programs_executed':False},indent=2))
