"""Give a packed homebrew .kpa its own ID, title and icon (host must be a GAME app laid out like -317).

Usage: py brand.py <in.kpa> <out.kpa> <new_id> <title> <icon.png>
Sections (info block at 0x600, table 1 @info+0xc: u16 n, then n x {u16 id, u32 off, u32 size}, off from info):
  0x8012-0x8017 = per-language strings (u16 offset table, then NUL-terminated latin-1); string 0 = menu title.
  0x801b = icons: {u16 w, h, u32 off, u32 size} x2: 64x64, then 128x128 as four 64x64 tiles (TL, TR, BL, BR);
  pixels 4 bytes A, B, G, R.
"""
import os, struct, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kpa_tool import W128, candidates, decode, sane

src, out, new_id, title, icon_png = sys.argv[1:6]
d = bytearray(open(src, 'rb').read())
off = struct.unpack_from('<I', d, 13)[0]
info = off - 0x400
mask = next(m for m in candidates(bytes(d), off) if sane(decode(bytes(d), off, m)))
plain = bytearray(decode(bytes(d), off, mask))

# ID: the two clear copies (header and info block).
old_id = d[0x23f:0x23f + 17]
assert len(new_id) == 17 and d[0x81c:0x81c + 17] == old_id, old_id
d[0x23f:0x23f + 17] = d[0x81c:0x81c + 17] = new_id.encode()

secs = {}
for i in range(struct.unpack_from('<H', d, info + 0xc)[0]):
    sid, o, size = struct.unpack_from('<HII', d, info + 0xe + 10 * i)
    secs[sid] = (o + info - off, size)

# Title: overwrite string 0 in place (offsets unchanged), padded with NULs.
t = title.encode('latin-1')
for sid in range(0x8012, 0x8018):
    o, size = secs[sid]
    s0 = o + struct.unpack_from('<H', plain, o)[0]
    s1 = o + struct.unpack_from('<H', plain, o + 2)[0]
    assert len(t) < s1 - s0, (hex(sid), s1 - s0)
    plain[s0:s1 - 1] = t.ljust(s1 - s0 - 1, b'\0')

# Icon: a 128x128 RGBA PNG (launcher_icon.py makes one), halved for the 64x64 version.
big = Image.open(icon_png).convert('RGBA').resize((128, 128), Image.NEAREST)
small = big.resize((64, 64), Image.NEAREST)

def abgr(im):
    return b''.join(bytes((a, b, g, r)) for r, g, b, a in im.get_flattened_data())

o, size = secs[0x801b]
(w1, h1, o1, n1), (w2, h2, o2, n2) = struct.unpack_from('<HHII', plain, o), struct.unpack_from('<HHII', plain, o + 12)
assert (w1, h1, n1, w2, h2, n2) == (64, 64, 0x4000, 128, 128, 0x10000)
plain[o + o1:o + o1 + n1] = abgr(small)
plain[o + o2:o + o2 + n2] = b''.join(abgr(big.crop((x, y, x + 64, y + 64))) for y in (0, 64) for x in (0, 64))

for s in range(off // 512, len(d) // 512):
    i = (s - off // 512) * 512
    d[s * 512:(s + 1) * 512] = W128.pack(*(w ^ mask[j] ^ s for j, w in enumerate(W128.unpack_from(plain, i))))
assert decode(bytes(d), off, mask) == bytes(plain)
open(out, 'wb').write(d)
print('ok', out, len(d), 'bytes; id', new_id, 'title', title)
