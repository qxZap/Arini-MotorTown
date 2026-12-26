"""merge_pak.py -- fold other staging folders into the island's for ONE pak (15 Dec 2026, the user: ship one mod).

    python merge_pak.py add  <dst_stage> <src_stage> [...]   before repak: src files dst lacks are hard-linked in
    python merge_pak.py undo <dst_stage>                     after repak: exactly those files are taken out again

modp.bat runs both around its repak, so the island's staging folder is never left carrying another mod's files.
On a path both ship, the DESTINATION copy is kept: the island pak (qxZap_Arini_P) sorted after BoaterTown_P, so in
game its copy already won (the Harbor Depot ModA5551A and ModE7DA8F classes). The list of what was added sits beside
the folder (<dst_stage>.merged.txt), never inside it, so it is not packed.
"""
import os
import shutil
import sys


def manifest(dst):
    return os.path.normpath(dst) + ".merged.txt"


def undo(dst):
    m = manifest(dst)
    if not os.path.exists(m):
        return 0
    with open(m, encoding="utf-8") as f:
        rels = [ln.rstrip("\n") for ln in f if ln.strip()]
    for rel in rels:
        p = os.path.join(dst, rel)
        if os.path.exists(p):
            os.remove(p)
        d = os.path.dirname(p)
        while d and os.path.normpath(d) != os.path.normpath(dst) and os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
            d = os.path.dirname(d)
    os.remove(m)
    assert not any(os.path.exists(os.path.join(dst, r)) for r in rels), "undo left merged files behind"
    print(f"  merge undone: {len(rels)} file(s) out of {dst}")
    return len(rels)


def add(dst, srcs):
    undo(dst)   # a pack that failed half-way left its merge in place
    added, kept = [], []
    for src in srcs:
        if not os.path.isdir(src):
            sys.exit(f"merge_pak: no staging folder {src} -- build it first (bash build_boats.sh)")
        for root, _, files in os.walk(src):
            for fn in files:
                rel = os.path.relpath(os.path.join(root, fn), src)
                to = os.path.join(dst, rel)
                if os.path.exists(to):
                    kept.append(rel)
                    continue
                os.makedirs(os.path.dirname(to), exist_ok=True)
                try:
                    os.link(os.path.join(root, fn), to)
                except OSError:
                    shutil.copy2(os.path.join(root, fn), to)
                added.append(rel)
        with open(manifest(dst), "w", encoding="utf-8") as f:   # written per source, so undo always knows
            f.write("\n".join(added) + "\n")
    assert all(os.path.exists(os.path.join(dst, r)) for r in added)
    print(f"  merged {len(added)} file(s) from {', '.join(srcs)} into {dst}; {len(kept)} already there, kept the island's:")
    for r in kept:
        print(f"    {r}")
    return added, kept


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "undo":
        undo(sys.argv[2])
    elif len(sys.argv) >= 4 and sys.argv[1] == "add":
        add(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(__doc__)
