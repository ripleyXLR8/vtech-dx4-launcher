"""Decode VTech DX4 .kpa app packages (sector XOR mask layer) and summarize them.

Usage: py kpa_tool.py <out_dir> <file.kpa> ...
Layout (see README.md): "VTKiDi" header, u32 LE @13 = payload offset; each 512-byte payload sector:
plain_word = word ^ mask[i] ^ absolute_sector_number. The mask is recovered from sectors whose
plaintext repeats (zero padding); a candidate is accepted when the decoded program header is sane.
"""
import collections, hashlib, json, os, struct, sys

W128 = struct.Struct('<128I')


def candidates(d, off):
    groups = collections.defaultdict(list)
    for s in range(off // 512, len(d) // 512):
        groups[tuple(x ^ s for x in W128.unpack_from(d, s * 512))].append(s)
    # Most repeated first; ties broken by the latest sector (padding sits at the end).
    return [m for m, v in sorted(groups.items(), key=lambda kv: (-len(kv[1]), -kv[1][-1])) if len(v) > 1]


def decode(d, off, mask):
    out = bytearray()
    for s in range(off // 512, len(d) // 512):
        out += W128.pack(*(x ^ mask[i] ^ s for i, x in enumerate(W128.unpack_from(d, s * 512))))
    return bytes(out)


def sane(p):
    load, entry, init, total = struct.unpack_from('<4I', p)
    return load % 0x1000 == 0 and 0 < init <= total < 0x1000000 and load < entry < load + init


def main(out_dir, files, known_masks=()):
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for f in files:
        d = open(f, 'rb').read()
        name = os.path.splitext(os.path.basename(f))[0]
        row = {'app': name, 'size': len(d), 'md5': hashlib.md5(d).hexdigest()}
        if d[:6] != b'VTKiDi':
            row['error'] = 'no VTKiDi magic'; rows.append(row); continue
        off = struct.unpack_from('<I', d, 13)[0]
        row.update(hdr=d[6:13].hex(), payload_off=hex(off), aes_block=d[0x11:0x21].hex())
        for mask in list(known_masks) + candidates(d, off):
            p = decode(d, off, mask)
            if sane(p):
                break
        else:
            row['error'] = 'mask not found'; rows.append(row); continue
        mb = W128.pack(*mask)
        load, entry, init, total = struct.unpack_from('<4I', p)
        row.update(mask_sha=hashlib.sha256(mb).hexdigest()[:16], load=hex(load), entry=hex(entry),
                   init=hex(init), total=hex(total))
        open(os.path.join(out_dir, name + '_payload.bin'), 'wb').write(p)
        open(os.path.join(out_dir, name + '_mask.bin'), 'wb').write(mb)
        rows.append(row)
    json.dump(rows, open(os.path.join(out_dir, 'summary.json'), 'w'), indent=1)
    for r in rows:
        print(r)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
