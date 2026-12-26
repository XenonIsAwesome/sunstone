#!/usr/bin/env python3
"""Says where blocks are in a world: find_blocks.py REGION_FOLDER BLOCK_ID [BLOCK_ID ...]

Prints how many of each there are and the first few places. Only reads the world.
"""
import glob
import gzip
import io
import struct
import sys
import zlib


def read(f, kind):
    if kind in (1, 2, 3, 4, 5, 6):
        form = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}[kind]
        return struct.unpack(form, f.read(struct.calcsize(form)))[0]
    if kind == 7:
        return f.read(read(f, 3))
    if kind == 8:
        return f.read(read(f, 2) & 0xFFFF).decode("utf-8", "replace")
    if kind == 9:
        of = f.read(1)[0]
        return [read(f, of) for _ in range(read(f, 3))]
    if kind == 10:
        out = {}
        while k := f.read(1)[0]:
            name = read(f, 8)
            out[name] = read(f, k)
        return out
    return [read(f, 3 if kind == 11 else 4) for _ in range(read(f, 3))]


def chunks(folder):
    for path in glob.glob(folder + "/r.*.mca"):
        with open(path, "rb") as file:
            data = file.read()
        for i in range(1024 if len(data) >= 8192 else 0):
            at = int.from_bytes(data[i * 4 : i * 4 + 3], "big") * 4096
            if not at:
                continue
            end = at + 4 + int.from_bytes(data[at : at + 4], "big")
            how, body = data[at + 4], data[at + 5 : end]
            # LZ4 and chunks kept in files of their own are passed over.
            if how not in (1, 2, 3):
                continue
            body = gzip.decompress(body) if how == 1 else zlib.decompress(body) if how == 2 else body
            f = io.BytesIO(body)
            f.read(3)
            yield read(f, 10)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    wanted = set(sys.argv[2:])
    found = {}
    for chunk in chunks(sys.argv[1]):
        for section in chunk.get("sections", []):
            states = section.get("block_states", {})
            palette = states.get("palette", [])
            names = [e if isinstance(e, str) else e.get("Name", e.get("id")) for e in palette]
            if not wanted.intersection(names):
                continue
            bits = max(4, (len(palette) - 1).bit_length())
            each = 64 // bits
            longs = states.get("data")
            for i in range(4096):
                n = (longs[i // each] >> (i % each * bits)) & ((1 << bits) - 1) if longs else 0
                if names[n] in wanted:
                    place = (chunk["xPos"] * 16 + (i & 15), section["Y"] * 16 + (i >> 8), chunk["zPos"] * 16 + (i >> 4 & 15))
                    found.setdefault(names[n], []).append((place, palette[n]))
    for name in sorted(wanted):
        places = found.get(name, [])
        print(name, len(places))
        for place, entry in places[:5]:
            print("   at", *place, "" if isinstance(entry, str) else entry.get("Properties", entry.get("properties", "")))


main()
