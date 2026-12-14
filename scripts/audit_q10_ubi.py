"""Inventory authenticated offline Q10 UBI backups; no attachment or writes to flash."""
from pathlib import Path
import gzip, hashlib, json, struct, zlib
ROOT=Path(__file__).resolve().parents[1]
BACKUP=ROOT/'evidence/preflash/20261211-212808'
manifest=json.loads((BACKUP/'manifest.json').read_text())
def crc(b):return (zlib.crc32(b)^0xffffffff)&0xffffffff
result={}
for p in manifest['partitions']:
    if p['name'] not in ['protect','nvdata']:continue
    data=gzip.decompress((BACKUP/p['file']).read_bytes())
    assert len(data)==p['bytes'] and hashlib.sha256(data).hexdigest()==p['sha256']
    records={};layouts=[];empty=0;valid=0
    for off in range(0,len(data),262144):
        block=data[off:off+262144]
        if block==b'\xff'*262144:empty+=1;continue
        assert block[:4]==b'UBI#',(p['name'],off,'EC magic')
        assert crc(block[:60])==struct.unpack_from('>I',block,60)[0],('EC CRC',off)
        vid,start=struct.unpack_from('>II',block,16)
        assert vid==4096 and start==8192
        header=block[vid:vid+64]
        if header==b'\xff'*64:empty+=1;continue
        assert header[:4]==b'UBI!' and crc(header[:60])==struct.unpack_from('>I',header,60)[0],('VID CRC',off)
        volume,lnum=struct.unpack_from('>II',header,8);seq=struct.unpack_from('>Q',header,40)[0]
        valid+=1
        if volume==0x7fffefff:layouts.append(block[start:]);continue
        records.setdefault(volume,[]).append((lnum,seq))
    assert len(layouts)==2,'Both volume tables required'
    tables=[]
    for table in layouts:
        entries=[]
        for off in range(0,128*172,172):
            rec=table[off:off+172]
            assert len(rec)==172 and crc(rec[:168])==struct.unpack_from('>I',rec,168)[0],('VTBL CRC',p['name'],off)
            pebs,alignment,pad=struct.unpack_from('>III',rec)
            if not pebs:continue
            length=struct.unpack_from('>H',rec,14)[0];assert 0<length<=127
            name=rec[16:16+length].decode()
            entries.append(dict(id=off//172,name=name,reserved_pebs=pebs,alignment=alignment,data_pad=pad,volume_type=rec[12],update_marker=rec[13]))
        tables.append(entries)
    assert tables[0]==tables[1],'Volume tables disagree'
    for item in tables[0]:
        recs=records.get(item['id'],[]);item['mapped_lebs']=len(set(x[0] for x in recs));item['duplicate_lebs']=len(recs)-item['mapped_lebs']
    result[p['name']]=dict(backup_sha256_verified=True,ec_vid_vtbl_crc_verified=True,matching_volume_tables=True,valid_pebs=valid,empty_pebs=empty,volumes=tables[0])
out=ROOT/'evidence/wifi-modem-plan/ubi-volume-inventory.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
