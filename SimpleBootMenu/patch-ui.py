#!/usr/bin/env python3
"""Replace the UniXNU menu app and the boot logo in amethyst's Mu-Silicium firmware; every other file stays byte-identical.
Usage: patch-ui.py <patch-darwinboot.py> <in.fd> <UniXNU.efi> <BootLogo.bmp> <out.fd>"""
import hashlib, importlib.util, struct, sys, uuid
helper, src, efi, bmp, dst = sys.argv[1:]
spec = importlib.util.spec_from_file_location('pd', helper); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
pe, logo = open(efi, 'rb').read(), open(bmp, 'rb').read()
assert pe[:2] == b'MZ' and logo[:2] == b'BM'
# GUID -> (FFS type, section type to replace, new content, expected section order)
NEW = {uuid.UUID('9b665204-a133-47a2-9396-9e2b370a4e25').bytes_le: (9, 0x10, pe, [0x15, 0x10]),
       uuid.UUID('7bb28b99-61bb-11d5-9a5d-0090273fc14d').bytes_le: (2, 0x19, logo, [0x19, 0x15])}

def rebuild(old, kind, section, content, order):
    assert old[18] == kind and not old[19], 'unexpected file type or attributes'
    body, seen, s = bytearray(), [], 24
    while s < len(old):
        s = (s + 3) & ~3
        n = int.from_bytes(old[s:s + 3], 'little'); t = old[s + 3]; seen.append(t)
        part = (len(content) + 4).to_bytes(3, 'little') + bytes([t]) + content if t == section else old[s:s + n]
        body += bytes(-len(body) % 4) + part
        s += n
    assert seen == order, f'unexpected sections {seen}'
    h = bytearray(old[:24]); h[20:23] = (24 + len(body)).to_bytes(3, 'little'); h[17] = 0xaa; h[16] = m.header_checksum(h)
    return bytes(h) + bytes(body)

def patch_inner(raw, _):
    fv = 8
    assert raw[7] == 0x17 and int.from_bytes(raw[4:7], 'little') == len(raw) - 4 and raw[48:52] == b'_FVH'
    erase = 0xff if struct.unpack_from('<I', raw, fv + 44)[0] & 0x800 else 0
    hlen = struct.unpack_from('<H', raw, fv + 48)[0]; length = struct.unpack_from('<Q', raw, fv + 32)[0]
    blocks, block = struct.unpack_from('<II', raw, fv + 56); assert blocks * block == length
    files = m.fv_files(raw, fv, erase); found = 0; moved = False
    inner = bytearray(raw[fv:fv + files[0][0] - fv])      # FV header (and extended header, if any)
    for offset, f in files:
        if f[:16] in NEW:
            f = rebuild(f, *NEW[f[:16]]); found += 1
        inner += bytes([erase]) * (-len(inner) % 8)
        if not moved:
            assert fv + len(inner) <= offset; inner += bytes([erase]) * (offset - fv - len(inner))
        elif fv + len(inner) != offset:
            assert not (f[19] >> 3) & 7, 'a file that moves asks for alignment'
        inner += f
        moved = moved or f[:16] in NEW
    assert found == len(NEW), 'menu app or logo not found exactly once'
    used = len(inner)
    while length < used: length += block
    inner += bytes([erase]) * (length - used)
    struct.pack_into('<Q', inner, 32, length); struct.pack_into('<I', inner, 56, length // block)
    struct.pack_into('<H', inner, 50, 0); struct.pack_into('<H', inner, 50, -sum(struct.unpack_from(f'<{hlen // 2}H', inner)) & 0xffff)
    return raw[:4] + (len(inner) + 4).to_bytes(3, 'little') + b'\x17' + bytes(inner), 0, len(pe), length

m.patch_inner = patch_inner
m.main(src, efi, dst)
