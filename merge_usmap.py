#!/usr/bin/env python3
"""merge_usmap.py -- a usmap with a fresh dump's layouts and an older dump's extra classes.

    python merge_usmap.py <base.usmap> <older.usmap> <out.usmap>
    python merge_usmap.py --self-test <any.usmap>

The in-game dump (mt_loader writes Binaries/Win64/Mappings.usmap) sees only the
classes loaded when it ran, so it can lack blueprint classes an older full dump
had -- ParkingSpace_Small_02_C, which bp_registry clones, among them. UAssetAPI
reads an export of an unmapped class raw. So: every struct and enum of <base>
as-is (its layouts are the current ones), plus those only <older> has.
Uncompressed usmap v4 only, which is what both dumpers write.
"""
from __future__ import annotations

import struct
import sys


class R:
    def __init__(self, d: bytes):
        self.d, self.p = d, 0

    def u(self, f):
        v = struct.unpack_from(f, self.d, self.p)
        self.p += struct.calcsize(f)
        return v[0]


def read_type(r: R, names):
    t = r.u("<B")
    if t == 26:
        return (t, read_type(r, names), names[r.u("<i")])
    if t == 9:
        return (t, names[r.u("<i")])
    if t in (8, 25, 28):
        return (t, read_type(r, names))
    if t == 24:
        return (t, read_type(r, names), read_type(r, names))
    return (t,)


def parse(path):
    d = open(path, "rb").read()
    r = R(d)
    magic, ver = r.u("<H"), r.u("<B")
    assert ver == 4, f"{path}: usmap v{ver}, expected 4"
    assert r.u("<i") == 0, "versioned usmap not supported"
    assert r.u("<B") == 0, "compressed usmap not supported"
    r.u("<I"), r.u("<I")
    names = []
    for _ in range(r.u("<I")):
        n = r.u("<h")
        names.append(d[r.p:r.p + n].decode("utf-8"))
        r.p += n
    N = lambda: (lambda i: None if i < 0 else names[i])(r.u("<i"))  # noqa: E731
    enums = []
    for _ in range(r.u("<i")):
        en = N()
        enums.append((en, [(r.u("<q"), N()) for _ in range(r.u("<h"))]))
    structs = []
    for _ in range(r.u("<i")):
        sn, sup, tot, cnt = N(), N(), r.u("<H"), r.u("<H")
        props = [(r.u("<H"), r.u("<B"), N(), read_type(r, names)) for _ in range(cnt)]
        structs.append((sn, sup, tot, props))
    return magic, enums, structs, d[r.p:]


def write(path, magic, enums, structs, tail=b""):
    names, index = [], {}

    def ni(n):
        if n is None:
            return -1
        if n not in index:
            index[n] = len(names)
            names.append(n)
        return index[n]

    body = bytearray()
    put = lambda f, v: body.extend(struct.pack(f, v))  # noqa: E731

    def wtype(t):
        put("<B", t[0])
        if t[0] == 26:
            wtype(t[1]); put("<i", ni(t[2]))
        elif t[0] == 9:
            put("<i", ni(t[1]))
        elif t[0] in (8, 25, 28):
            wtype(t[1])
        elif t[0] == 24:
            wtype(t[1]); wtype(t[2])

    put("<i", len(enums))
    for en, vals in enums:
        put("<i", ni(en)); put("<h", len(vals))
        for v, n in vals:
            put("<q", v); put("<i", ni(n))
    put("<i", len(structs))
    for sn, sup, tot, props in structs:
        put("<i", ni(sn)); put("<i", ni(sup)); put("<H", tot); put("<H", len(props))
        for idx, ad, pn, t in props:
            put("<H", idx); put("<B", ad); put("<i", ni(pn)); wtype(t)
    nb = bytearray(struct.pack("<I", len(names)))
    for n in names:
        b = n.encode("utf-8")
        nb += struct.pack("<h", len(b)) + b
    payload = bytes(nb + body) + tail
    hdr = struct.pack("<HBiBII", magic, 4, 0, 0, len(payload), len(payload))
    open(path, "wb").write(hdr + payload)


def merge(base, older, out):
    magic, en, st, tail = parse(base)
    _, eo, so, _ = parse(older)
    have_s, have_e = {s[0] for s in st}, {e[0] for e in en}
    add_s = [s for s in so if s[0] not in have_s]
    add_e = [e for e in eo if e[0] not in have_e]
    write(out, magic, en + add_e, st + add_s, tail)
    print(f"{out}: {len(st)} structs + {len(add_s)} from older, {len(en)} enums + {len(add_e)}")
    for s in add_s[:12]:
        print("   +", s[0])


def self_test(path):
    import os
    import tempfile
    a = parse(path)
    out = os.path.join(tempfile.mkdtemp(), "rt.usmap")
    write(out, a[0], a[1], a[2], a[3])
    b = parse(out)
    assert a[1:3] == b[1:3], "round trip changed the content"
    print("self-test ok (round trip identical)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--self-test"]:
        self_test(sys.argv[2])
    elif len(sys.argv) == 4:
        merge(*sys.argv[1:])
    else:
        sys.exit(__doc__)
