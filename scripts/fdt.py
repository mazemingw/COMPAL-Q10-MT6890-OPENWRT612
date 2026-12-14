"""Small strict FDT reader for byte-exact property comparisons (no dependencies)."""
import struct


def read_fdt(data):
    header = struct.unpack_from('>10I', data)
    magic, total, off_struct, off_strings, off_reserve, version, last, cpu, strings_size, struct_size = header
    assert magic == 0xd00dfeed and 17 <= version and last <= 17
    assert total <= len(data)
    assert off_struct + struct_size <= total and off_strings + strings_size <= total
    strings = data[off_strings:off_strings + strings_size]
    pos, stack, nodes = off_struct, [], {}
    end = off_struct + struct_size
    while pos < end:
        token, = struct.unpack_from('>I', data, pos)
        pos += 4
        if token == 1:
            zero = data.index(0, pos, end)
            name = data[pos:zero].decode('ascii')
            path = (stack[-1].rstrip('/') + '/' + name) if stack else '/'
            assert path not in nodes
            nodes[path] = {}
            stack.append(path)
            pos = (zero + 4) & ~3
        elif token == 2:
            stack.pop()
        elif token == 3:
            size, offset = struct.unpack_from('>II', data, pos)
            pos += 8
            assert pos + size <= end and offset < strings_size
            name = strings[offset:strings.index(0, offset)].decode('ascii')
            assert name not in nodes[stack[-1]]
            nodes[stack[-1]][name] = data[pos:pos + size]
            pos = (pos + size + 3) & ~3
        elif token == 4:
            pass
        elif token == 9:
            assert not stack
            reserves = []
            while True:
                address, size = struct.unpack_from('>QQ', data, off_reserve)
                off_reserve += 16
                if not address and not size:
                    break
                reserves.append([address, size])
            return nodes, {'total_size': total, 'version': version, 'boot_cpu': cpu, 'reservations': reserves}
        else:
            raise ValueError(f'Bad FDT token {token} at {pos - 4:#x}')
    raise ValueError('Missing FDT_END')


def printable(value):
    if not value:
        return True
    if value[0] != 0 and value.endswith(b'\0') and all(c in (0, 9, 10, 13) or 32 <= c < 127 for c in value):
        return value[:-1].decode('ascii').split('\0')
    if len(value) % 4 == 0:
        return [f'0x{x:x}' for x in struct.unpack('>' + 'I' * (len(value) // 4), value)]
    return {'hex': value.hex()}


def diff(a, b):
    changes = []
    for path in sorted(set(a) | set(b)):
        for key in sorted(set(a.get(path, {})) | set(b.get(path, {}))):
            av, bv = a.get(path, {}).get(key), b.get(path, {}).get(key)
            if av != bv:
                changes.append({'node': path, 'property': key,
                                'before': None if av is None else printable(av),
                                'after': None if bv is None else printable(bv)})
    return changes
