"""Package the verified P20 R4 build and the original R3 rollback, root volume only."""
from pathlib import Path
import hashlib, json, xml.etree.ElementTree as ET, zipfile
root=Path(__file__).resolve().parents[2]
dl=Path.home()/'Downloads'
src=root/'out/p20-r4'
sha=lambda b:hashlib.sha256(b).hexdigest()
def checked(p,digest):
    b=p.read_bytes()
    assert sha(b)==digest,p
    return b
assert __debug__
web=dl/'Q10-P20-R4-LuCI.ubi'
zipout=dl/'Q10-P20-R4-SPFT.zip'
notes=dl/'Q10-P20-R4-说明.txt'
sums=dl/'Q10-P20-R4-SHA256SUMS.txt'
signed=checked(src/'Q10-P20-LuCI.ubi','ea82f6476e0c876df8df57e27c7a0346a387e9619a125454b34935945f426a6b')
assert signed[-72:-64]==b'Q10S'+(20).to_bytes(4,'big')
new=signed[:-72]
assert sha(new)=='71aadb3cf6cd19b488134f9569de34f45612080554d7044b205853a851ec43d3'
old=checked(root/'out/p20-charge/rootfs-p20.ubi','d6e80f7feb8ac9cc255cf62fa7576ad61e9fcd03d32e1b6b280b89e361002e16')
prev=dl/'Q10-P20-R3'
scatter=checked(prev/'scatter-update.xml','a2fce376cf2ee75ce4e7bbce67fdb3da61fe3ffb5efb88e627ba662f235e2a9f')
layout=json.loads((root/'layouts/compal-cat-q10-nand-v1.json').read_bytes())
agent={
'flash.xml':checked(dl/'Q10-P20-PPE-Lab5-Portable/01-med/download_agent/flash.xml','9184b69837c903f3bb35533c991a430984f0cf846c9920f5cf6c4432a51d347a'),
'DA_Q10_FULL_RECOVERY.bin':checked(prev/'DA_Q10_FULL_RECOVERY.bin','7abe0b8ccc01ec3f25036f1d44f48b2ed8c35f6a6409e5c15a4d924fa70e50c4'),
'flash.xsd':checked(prev/'flash.xsd','2834de6fb4ec7d12262c648c0f9088a1f9673c14dcf5d146445519519d6d09f7')}
entry=ET.fromstring(agent['flash.xml'])
assert entry.findtext('scatter')=='../MT6890_openwrt_scatter.xml' and entry.findtext('dagent')=='DA_Q10_FULL_RECOVERY.bin'
files={'README.txt':(Path(__file__).parent/'README.txt').read_text(encoding='utf8').encode('utf-8-sig')}
for folder,image in [('01-R4',new),('99-R3-Rollback',old)]:
    assert len(image)%262144==0 and len(image)<=0x1de00000
    assert all(image[i:i+4]==b'UBI#' and image[i+4096:i+4100]==b'UBI!' for i in range(0,len(image),262144))
    x=ET.fromstring(scatter)
    parts=x.findall('.//partition_index')
    assert len(parts)==45 and len(layout['partitions'])==44
    for part,q in zip(parts,layout['partitions']):
        assert part.findtext('partition_name')==q['name']
        assert int(part.findtext('linear_start_addr'),0)==int(part.findtext('physical_start_addr'),0)==q['offset']
        assert int(part.findtext('partition_size'),0)==q['bytes']
    assert parts[44].findtext('partition_name')=='pmt' and parts[43].findtext('partition_name')=='rootfs_a'
    for i,part in enumerate(parts):
        part.find('is_download').text='true' if i==43 else 'false'
        part.find('file_name').text='rootfs.ubi' if i==43 else 'NONE'
    files[folder+'/rootfs.ubi']=image
    files[folder+'/MT6890_openwrt_scatter.xml']=ET.tostring(x,encoding='utf-8',xml_declaration=True)
    for f,b in agent.items():files[folder+'/download_agent/'+f]=b
files['SHA256SUMS']=''.join(sha(b)+'  '+f+'\n' for f,b in files.items()).encode()
for f in (web,zipout,notes,sums): assert not f.exists(),f
with zipfile.ZipFile(zipout,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for name,b in files.items(): z.writestr(name,b)
with zipfile.ZipFile(zipout) as z:
    assert all(z.read(n)==b for n,b in files.items())
    for folder in ['01-R4','99-R3-Rollback']:
        ps=ET.fromstring(z.read(folder+'/MT6890_openwrt_scatter.xml')).findall('.//partition_index')
        assert [(p.findtext('partition_name'),p.findtext('file_name')) for p in ps if p.findtext('is_download')=='true']==[('rootfs_a','rootfs.ubi')]
        print(folder,'44 + PMT verified, rootfs_a only')
web.write_bytes(signed)
assert web.read_bytes()==signed
notes.write_bytes(files['README.txt'])
sums.write_text(''.join(sha(f.read_bytes())+'  '+f.name+'\n' for f in (web,zipout,notes)),encoding='utf8')
print(sums.read_text(encoding='utf8'))
