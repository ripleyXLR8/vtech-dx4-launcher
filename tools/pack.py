"""Put a homebrew program image into the code section (0x8000) of an existing .kpa, re-masked.

Usage: py pack.py <host.kpa> <program.bin> <out.kpa>
Everything outside the code bytes is kept: AES header, info block, sizes, other sections.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kpa_tool import W128, candidates, decode, sane

host, prog, out = sys.argv[1:4]
d = bytearray(open(host, 'rb').read())
p = open(prog, 'rb').read()
off = struct.unpack_from('<I', d, 13)[0]
mask = next(m for m in candidates(bytes(d), off) if sane(decode(bytes(d), off, m)))

# Code section 0x8000 must start at the payload offset and be large enough (table 2 of the info block).
info = off - 0x400
n = struct.unpack_from('<H', d, info + 0x80)[0]
sec = {sid: (o + info, size) for _, sid, o, size in (struct.unpack_from('<HHII', d, info + 0x82 + 12 * i) for i in range(n))}
start, size = sec[0x8000]
assert start == off and len(p) <= size, (hex(start), hex(size), len(p))

plain = bytearray(decode(bytes(d), off, mask))
if '--keep-sizes' in sys.argv:
    # Keep the host's init/total sizes so the loader reads exactly as for the original app.
    load, entry, init, total = struct.unpack_from('<4I', plain)
    p = bytearray(p)
    p[8:16] = struct.pack('<2I', max(init, len(p)), max(total, len(p)))
    p = bytes(p)
plain[:len(p)] = p
for s in range(off // 512, len(d) // 512):
    i = (s - off // 512) * 512
    words = W128.unpack_from(plain, i)
    d[s * 512:(s + 1) * 512] = W128.pack(*(w ^ mask[j] ^ s for j, w in enumerate(words)))

# Self-check: decoding the result gives our program, and every byte outside it is unchanged.
orig = open(host, 'rb').read()
check = decode(bytes(d), off, mask)
assert check[:len(p)] == p and check[len(p):] == decode(orig, off, mask)[len(p):] and d[:off] == orig[:off]
assert len(d) == len(orig)
open(out, 'wb').write(d)
print('ok', out, len(d), 'bytes; program', len(p), 'bytes at', hex(off))
