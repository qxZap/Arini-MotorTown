#!/usr/bin/env python3
"""test_cache.py -- the build cache invalidates on exactly the things that change an asset.

    python vehicle_mod/test_cache.py

A key that misses a real change ships a stale asset silently, which is the one failure
mode worth a test here.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab


def main() -> int:
    tmp = Path(__file__).with_name("_cachetest.bin")
    tmp.write_bytes(b"a")
    a = {"asset": "Cars/Models/X/X", "from": "vanilla", "blueprint": True,
         "ops": [["vehicle-mesh-component", "--loc", "1,2,3"]]}
    base = lab.asset_key(a, tmp)

    assert lab.asset_key(dict(a), tmp) == base, "same inputs must give the same key"
    assert lab.asset_key({**a, "ops": [["vehicle-mesh-component", "--loc", "1,2,4"]]}, tmp) != base, \
        "a changed coordinate must rebuild"
    assert lab.asset_key({**a, "ops": a["ops"] * 2}, tmp) != base, "an added op must rebuild"
    assert lab.asset_key({**a, "from": "ship"}, tmp) != base, "a different source must rebuild"
    assert lab.asset_key({**a, "asset": "Cars/Models/Y/Y"}, tmp) != base, "a different asset is its own key"

    tmp.write_bytes(b"bb")                      # the source copy changed: a mod update, or lab_unpack
    moved = lab.asset_key(a, tmp)
    assert moved != base, "a changed source file must rebuild"
    tmp.unlink()

    print("  ok: key is stable on identical inputs and moves on ops, source and asset changes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
