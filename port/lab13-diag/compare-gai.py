"""Compare local OP and stock files without running either firmware."""
from pathlib import Path
import hashlib, struct, difflib, re
from PySquashfsImage import SquashFsImage

root = Path(__file__).resolve().parents[2]
source = root.parent/'op-gaibanbao/rootfs_mod_0_3-op-gai'
stock = root.parent/'guanfang-yuanbanbao/BM1R1A.GLO_023.040/root_ro.squashfs'
out = root/'out/lab13/op-gai'
out.mkdir(parents=True,exist_ok=True)
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'e54c545d562022c74b3d0c617950755bce5092336c2a61fb4dcdc15d59239043'
blocks = {}
for off in range(0,len(raw),262144):
    b = raw[off:off+262144]
    assert b[:4]==b'UBI#' and b[4096:4100]==b'UBI!'
    vol, leb = struct.unpack_from('>II', b, 4104)
    if vol==0:
        assert leb not in blocks
        blocks[leb] = b[8192:]
    else:
        assert vol == 0x7fffefff
assert sorted(blocks)==list(range(121))
image=b''.join(blocks[i] for i in range(len(blocks)))
assert image.startswith(b'hsqs')
(out/'root.squashfs').write_bytes(image)
g=SquashFsImage.from_bytes(image)
original=SquashFsImage.from_file(str(stock))
print('same as old-rootfs through bytes_used',image[:g.size]==(root/'old-rootfs.squashfs').read_bytes()[:g.size])
f={n.path:n for n in g.root.riter() if n.is_file}
s={n.path:n for n in original.root.riter() if n.is_file}
changed=sorted(n for n in f.keys() & s.keys() if f[n].read_bytes()!=s[n].read_bytes())
print('OP files, stock files, changed common files', len(f),len(s),len(changed))
(out/'changed-paths.txt').write_text(chr(10).join(changed),encoding='utf8')
for n in ['/etc/init.d/usb.init','/etc/start_usb.sh','/etc/restart_usb.sh','/etc/init.d/gpio_switch','/etc/init.d/bqservice','/etc/config/usb','/usr/bin/mtk_usb_tether_on.sh','/usr/bin/mtk_usb_tether_off.sh']:
    if n not in s or n not in f: continue
    a=s[n].read_bytes()
    b=f[n].read_bytes()
    print(n,'changed' if a!=b else 'identical')
    (out/Path(n).name).write_bytes(b)
    if a!=b:
        lines=difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),'stock'+n,'op'+n)
        (out/(Path(n).name+'.diff')).write_text(''.join(lines),encoding='utf8')
rx=re.compile(rb'rt9467|rt6252|sgm7220|gpio41[^0-9]|usb.drvbus|otg[_ -](?:enable|mode|boost|switch)|enable[_ -]otg|/sys/[^\x00\s]{0,65}(?:otg|vbus)|gpio_pin',re.I)
for n,x in f.items():
    if rx.search(x.read_bytes()): print('review',n)
