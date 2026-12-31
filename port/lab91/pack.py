"""Sign and read back three distinct boot profiles with one matched Lab91 root."""
import sys, json, struct, gzip, hashlib, subprocess
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
src=Path(__file__).resolve().parent
repo=src.parents[1]
out=repo/'out/lab91'
sys.path.insert(0,str(repo/'scripts'))
from mtk_boot import audit_boot_data,align
from fdt import read_fdt
assert __debug__ and sys.argv[1:] in ([],['--verify-only'])
verify=bool(sys.argv[1:])
def sha(s): return hashlib.sha256(s).hexdigest()
img=(out/'Image').read_bytes()
probe=json.loads((out/'qemu-placement-test.json').read_bytes())
assert probe['passed'] and probe['placement_probe']['original_image_sha256']==sha(img)
abi='6.12.118-q10-openwrt-nvmex-P20-Lab91'
for m in [abi+' ', 'bc12-late-recheck','L91 direct base profile=', 'official54','margin419','L91 direct request9','L91 direct verified','L91 direct probe','bc12-deferred','late_bc12=','q10_forward','isolated_stall=', 'q10_sim1_eint','sink_host=1','data_host=1','Lab91 P16 external USB host']:
    assert m.encode() in img,m
root=(out/'rootfs.ubi').read_bytes()
signed=(out/'Lab91-LuCI.ubi').read_bytes()
assert signed[:-72]==root and signed[-72:-64]==b'Q10S\x00\x00\x00\x14' and len(root)<=0x1de00000
msg=f'COMPAL-Q10/v1/44/mt6890/{abi}/P20/{len(root)}/{sha(root)}'
Ed25519PublicKey.from_public_bytes(bytes.fromhex('9935282ff3a99d658a5a3737ad5b8f31d3adfaa9f5fe32ea2758640ce09dded3')).verify(signed[-64:],msg.encode())
log=(out/'release.log').read_text(encoding='utf8')
for k in (sha(root),sha(signed),'P20 READBACK OK','PASS Lab89 rejects Lab91','PASS Lab91 rejects original Lab89','PASS 25 transitions','PASS exclusive direct kernel control','PASS Lab91 rejects Lab89D','PASS Lab89-compat rejects Lab91','PASS Lab91 rejects Lab89E','PASS Lab89e rejects Lab91','PASS Lab90 rejects Lab91','PASS Lab91 rejects Lab90','PASS Lab91 storage ARM64','PASS zero log'):
    assert k in log,k
pins={'rootfs':sha(root)}
for label,folder,pin,driver in [('p20','boot','boot','telemetry'),('p16','boot-p16','p16boot','p16legacy'),('lab37','boot-lab37','lab37boot','p16-lab37')]:
    name='p20' if label=='p20' else 'p16'
    dt=(repo/f'out/lab89/{name}-fdt.dtb').read_bytes()
    if label=='lab37':
        assert dt.count(b'compal,q10-rt9467-p16legacy')==1
        dt=dt.replace(b'compal,q10-rt9467-p16legacy',b'compal,q10-rt9467-p16-lab37')
    path=out/(label+'-fdt.dtb')
    if not verify and label=='lab37':path.write_bytes(dt)
    assert path.read_bytes()==dt
    tree=read_fdt(dt)[0]
    charger=tree['/i2c@11c44000/charger@5b']
    match=('compal,q10-rt9467-'+driver).encode()
    assert charger['compatible']==match+b'\0' and match in img
    assert 'usb-role-switch' in tree['/usb@11201000']
    if label!='p20': assert 'usb-drvbus-gpios' not in charger
    if not verify and not (src/(pin+'.sha256')).exists():
        with (out/(folder+'-pack.log')).open('wb') as f:
            subprocess.run([sys.executable,'scripts/pack_p12_boot.py','--dtb',path,'--output-dir',out/folder,'--candidate-name','boot.img','--kernel-dir',out,'--nfi-status','okay'],cwd=repo,stdout=f,check=True)
    boot=(out/folder/'boot.img').read_bytes()
    a=audit_boot_data(boot,'boot_a')
    assert a['root_signature_valid_with_embedded_key'] and a['image_signature_valid_with_delegated_key']
    n=struct.unpack_from('<I',boot,8)[0]
    assert gzip.decompress(boot[2048:2048+n])==img
    start=2048+align(n,2048)+64
    assert boot[start:start+len(dt)]==dt
    pins[pin]=sha(boot)
assert len(set(pins.values()))==4
for pin,digest in pins.items():
    f=src/(pin+'.sha256')
    if verify or f.exists():assert f.read_text().strip()==digest,pin
    else:f.write_bytes((digest+'\n').encode())
    print('PASS',pin,digest)
