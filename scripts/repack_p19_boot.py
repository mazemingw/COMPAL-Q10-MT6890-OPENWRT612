#!/usr/bin/env python3
# Repack P19 Android boot v2: replace kernel (gzip Image), keep DTB + header.
import gzip, hashlib, struct

BOOT = 'boot-p19.img'
IMAGE = 'Image'
OUT = 'boot-p19-new.img'
PARTITION = 32 * 1024 * 1024

boot = open(BOOT, 'rb').read()
image = open(IMAGE, 'rb').read()

assert boot[:8] == b'ANDROID!'
page = struct.unpack_from('<I', boot, 36)[0]
hdr_ver = struct.unpack_from('<I', boot, 40)[0]
hdr_size = struct.unpack_from('<I', boot, 1644)[0]
ks_old = struct.unpack_from('<I', boot, 8)[0]
dtb_size = struct.unpack_from('<I', boot, 1648)[0]
print(f'page={page} hdr_ver={hdr_ver} hdr_size={hdr_size} ks_old={ks_old} dtb={dtb_size}')

# Kernel starts at page_size (header is padded to page); dtb is trailing.
dtb = boot[-dtb_size:]
kernel_old = boot[page:page + ks_old]
id_field = boot[576:576 + 32]

# Determine id algorithm (verify against existing image).
cands = {
    'k+dtb': kernel_old + dtb,
    'k': kernel_old,
    'k+dtb(padded)': kernel_old + b'\x00' * ((-ks_old) % page) + dtb,
}
for name, blob in cands.items():
    print(f'sha1[:20]=={name}: {id_field[:20] == hashlib.sha1(blob).digest()}')

# Compress new kernel (gzip, mtime=0, OS=3 like original).
compressed = bytearray(gzip.compress(image, compresslevel=9, mtime=0))
compressed[9] = 3
new_kernel = bytes(compressed)
print(f'new_kernel_size={len(new_kernel)} (old={ks_old})')

# Rebuild: header(page) + new_kernel(padded) + dtb.
header = boot[:page]
pad = (-len(new_kernel)) % page
img = bytearray(header + new_kernel + b'\x00' * pad + dtb)

# Update kernel_size and id (id = sha1(kernel + dtb), zero-padded to 32 bytes).
struct.pack_into('<I', img, 8, len(new_kernel))
new_id = hashlib.sha1(new_kernel + dtb).digest() + b'\x00' * 12
img[576:576 + 32] = new_id

assert len(img) <= PARTITION, len(img)
img += b'\x00' * (PARTITION - len(img))
open(OUT, 'wb').write(img)

# Verify round-trip.
check = open(OUT, 'rb').read()
assert check[:8] == b'ANDROID!'
assert struct.unpack_from('<I', check, 8)[0] == len(new_kernel)
assert struct.unpack_from('<I', check, 1648)[0] == dtb_size
assert check[-dtb_size:] == dtb
print(f'OK -> {OUT}  size={len(check)}  sha256={hashlib.sha256(check).hexdigest()}')
