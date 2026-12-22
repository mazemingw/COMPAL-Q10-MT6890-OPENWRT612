"""Restore ELF section metadata for GNU ld on build-only copies of sstrip'd DSOs.
The running system uses original libraries from Lab44 with no changes."""
from pathlib import Path
import subprocess,sys,struct,re
out=Path(sys.argv[1])
out.mkdir(exist_ok=True)
for name in sys.argv[2:]:
    f=Path(name)
    b=bytearray(f.read_bytes())
    assert b[:6]==b'\x7fELF\x02\x01'
    at=struct.unpack_from('<Q',b,32)[0]
    n=struct.unpack_from('<H',b,56)[0]
    segments=[struct.unpack_from('<II6Q',b,at+i*56) for i in range(n)]
    _,_,off,va,_,size,_,_=next(p for p in segments if p[0]==2)
    tags=dict(struct.iter_unpack('<QQ',b[off:off+size]))
    def offset(addr):
        return next(p[2]+addr-p[3] for p in segments if p[0]==1 and p[3]<=addr<p[3]+p[5])
    dyn=subprocess.check_output(['aarch64-linux-gnu-readelf','-sDW',name],text=True)
    count=int(re.search(r'contains (\d+) entries',dyn)[1])
    first=int(next(l.split(':')[0] for l in dyn.splitlines() if 'GLOBAL' in l or 'WEAK' in l))
    names=b'\x00.dynstr\x00.dynsym\x00.dynamic\x00.shstrtab\x00.text\x00.data\x00.bss\x00'
    def sh(s,t,flags,v,o,sz,link=0,info=0,align=1,ent=0):
        return struct.pack('<II4QIIQQ',names.index(s),t,flags,v,o,sz,link,info,align,ent)
    sections=bytes(64)+sh(b'.dynstr',3,2,tags[5],offset(tags[5]),tags[10])
    sections+=sh(b'.dynsym',11,2,tags[6],offset(tags[6]),count*24,1,first,8,24)
    sections+=sh(b'.dynamic',6,3,va,off,size,1,0,8,16)
    sections+=sh(b'.shstrtab',3,0,0,len(b),len(names))
    # Reassociate defined symbols with PT_LOAD segments. Leaving stale
    # indices on data exports makes ld treat them as absolute addresses.
    rx,rw=[p for p in segments if p[0]==1]
    for p,key,fl in [(rx,b'.text',6),(rw,b'.data',3)]:
        sections+=sh(key,1,fl,p[3],p[2],p[5])
    sections+=sh(b'.bss',8,3,rw[3]+rw[5],rw[2]+rw[5],rw[6]-rw[5])
    for i in range(1,count):
        pos=offset(tags[6])+i*24
        ndx,value=struct.unpack_from('<HQ',b,pos+6)
        if 0<ndx<0xff00:
            struct.pack_into('<H',b,pos+6,5 if value<rw[3] else 6 if value<rw[3]+rw[5] else 7)
    b+=names
    b+=bytes((-len(b))%8)
    struct.pack_into('<Q',b,40,len(b))
    struct.pack_into('<HHH',b,58,64,8,4)
    (out/f.name).write_bytes(b+sections)
