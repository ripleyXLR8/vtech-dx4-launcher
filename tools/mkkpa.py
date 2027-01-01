"""Build a minimal .kpa app around a program: only the host's 0x600-byte header and info block are reused (they
hold the encrypted check block and mask, which cannot be made without VTech's key); every section is ours.

Usage: py mkkpa.py <host.kpa> <out.kpa> <program.bin> <app_id> <title> <icon.png>
The host must be a GAME app (58-575203-200-317 is the reference). Layout written:
  0x000-0x5ff  host header, app ID patched at 0x23f
  0x600-0x9ff  info block: table 2 @+0x80 (u16 n, n x {u16 lang, u16 id, u32 off, u32 size}, its byte size @+6),
               table 1 @+0xc (u16 7, 7 x {u16 id, u32 off, u32 size}), ID @+0x21c, size of file - 0x600 @+0x3fc
  0xa00-...    masked payload (word ^ mask[i] ^ sector): 0x8000 program, 0x8012-0x8018 menu strings
               (one per language), 0x801b icons. Offsets are relative to the info block, 512-byte aligned.
"""
import os, struct, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kpa_tool import W128, candidates, decode, sane

host_path, out, prog_path, app_id, title, icon_png = sys.argv[1:7]
host = open(host_path, 'rb').read()
off = struct.unpack_from('<I', host, 13)[0]
INFO = 0x600
assert host[:6] == b'VTKiDi' and off == INFO + 0x400 and host[INFO + 0x202:INFO + 0x206] == b'GAME', 'host must be a GAME app'
mask = next(m for m in candidates(host, off) if sane(decode(host, off, m)))
assert len(app_id) == 17

def align(n):
    return (n + 0x1ff) & ~0x1ff

# Section contents.
prog = open(prog_path, 'rb').read()
t = title.encode('latin-1')
strings = [t] + [b'Homebrew launcher'] * 26                  # same count as the host's string tables
table = b''
pos = 2 * len(strings)
for s in strings:
    table += struct.pack('<H', pos)
    pos += len(s) + 1
text = table + b''.join(s + b'\0' for s in strings)

# Follow the host's own section layout: table 1 holds the localized menu-title sections plus the icon,
# table 2 holds common resources (code, plus any extra title sections the host puts there). Hosts differ
# (e.g. 58-575200-200-317 has 6 title sections and icon 0x801a; 58-575203-200-317 has icon 0x801b).
hinfo = host[INFO:INFO + 0x400]
n1 = struct.unpack_from('<H', hinfo, 0xc)[0]
t1_host = [struct.unpack_from('<HII', hinfo, 0xe + 10 * i) for i in range(n1)]
assert t1_host, 'host has no section table 1'
icon_sid = t1_host[-1][0]                                    # last entry is the icon (largest section)
lang_sids = [sid for sid, _, _ in t1_host[:-1]]
n2 = struct.unpack_from('<H', hinfo, 0x80)[0]
extra_title_sids = [struct.unpack_from('<HHII', hinfo, 0x82 + 12 * i)[1] for i in range(n2)]
extra_title_sids = [sid for sid in extra_title_sids if 0x8012 <= sid <= 0x8018]
print('host layout: title sections', [hex(x) for x in lang_sids], 'icon', hex(icon_sid),
      'extra title sections', [hex(x) for x in extra_title_sids])

big = Image.open(icon_png).convert('RGBA').resize((128, 128), Image.NEAREST)
small = big.resize((64, 64), Image.NEAREST)
abgr = lambda im: b''.join(bytes((a, b, g, r)) for r, g, b, a in
                               getattr(im, 'get_flattened_data', im.getdata)())
icon = struct.pack('<HHII', 64, 64, 0x200, 0x4000) + struct.pack('<HHII', 128, 128, 0x4200, 0x10000)
icon = icon.ljust(0x200, b'\0') + abgr(small) + b''.join(
    abgr(big.crop((x, y, x + 64, y + 64))) for y in (0, 64) for x in (0, 64))

# Payload layout (offsets from the info block; the payload starts at +0x400).
sections, pos = {}, 0x400
for sid, data in ([(0x8000, prog)] + [(sid, text) for sid in lang_sids + extra_title_sids]
                  + [(icon_sid, icon)]):
    sections[sid] = (pos, data)
    pos += align(len(data))
total = INFO + pos

d = bytearray(host[:off]) + bytearray(total - off)
d[0x23f:0x23f + 17] = app_id.encode()
info = bytearray(0x400)
info[:] = d[INFO:INFO + 0x400]
info[0xc:0x80] = bytes(0x74)
info[0x80:0x200] = bytes(0x180)
t1 = lang_sids + [icon_sid]
t2 = [0x8000] + extra_title_sids
struct.pack_into('<H', info, 0xc, len(t1))
for i, sid in enumerate(t1):
    struct.pack_into('<HII', info, 0xe + 10 * i, sid, sections[sid][0], len(sections[sid][1]))
struct.pack_into('<H', info, 0x80, len(t2))
for i, sid in enumerate(t2):
    struct.pack_into('<HHII', info, 0x82 + 12 * i, 0, sid, sections[sid][0], len(sections[sid][1]))
struct.pack_into('<H', info, 6, 2 + 12 * len(t2))
info[0x21c:0x21c + 17] = app_id.encode()
struct.pack_into('<I', info, 0x3fc, total - INFO)
d[INFO:INFO + 0x400] = info

plain = bytearray(total - off)
for sid, (o, data) in sections.items():
    plain[o - 0x400:o - 0x400 + len(data)] = data
for s in range(off // 512, total // 512):
    i = (s - off // 512) * 512
    d[s * 512:(s + 1) * 512] = W128.pack(*(w ^ mask[j] ^ s for j, w in enumerate(W128.unpack_from(plain, i))))

assert decode(bytes(d), off, mask) == bytes(plain) and d[:0x23f] == host[:0x23f]
open(out, 'wb').write(d)
print('ok', out, len(d), 'bytes; id', app_id, 'title', title)
