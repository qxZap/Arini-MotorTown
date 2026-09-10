#!/usr/bin/env python3
"""probe_pak.py -- a scratch pak for testing ONE change at a time.

    python probe_pak.py seed DataAsset/Vehicles/Vehicles_Truck.uasset
    python probe_pak.py deploy
    python probe_pak.py remove
    python probe_pak.py status

WHY THIS EXISTS
    Chasing a single unknown through the full pipeline costs a build, a layer
    rebuild and a game restart per attempt, and it moves several things at
    once. Getting Golima's utility slots to appear took eight rounds of that
    and the answer was still not in hand. This is the small loop instead: copy
    the asset the game actually loads into _probe/, edit it by hand or with one
    injector command, deploy in about a second, and look.

    It is also the BACKUP. _probe/ holds only the delta -- the handful of files
    under test -- so whatever is being tried is visible as a folder rather than
    buried in a 1.1 GB pak, and nothing in the real staging directories is
    touched.

HOW IT WINS
    Unreal decides overrides by the digits before _P -- the patch index -- and
    a higher index wins outright, filename order never gets consulted (see
    SERVER.md and pak-patch-index). `deploy` reads every installed pak, takes
    the highest index in use and emits one above it, so the probe beats the
    island, its compats and every mod. It ALSO gets a leading run of z's one
    longer than any installed pak, which changes nothing mechanically and
    everything for reading a Paks folder: a probe called Arini_* looks like it
    loads first, and that doubt is worth more to remove than the eight
    characters cost.

    That also means the probe SHADOWS the real build for the assets it ships.
    Run `remove` when finished, or the next real build will look like it did
    nothing.

WORKFLOW
    seed    copy the effective (as-loaded) copy of an asset into _probe/
    deploy  pack _probe/ and drop it in the game's Paks
    remove  delete the deployed probe, leaving _probe/ on disk
    status  what is staged, what is deployed, which index it holds
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from mt_paths import GAME_PAKDIR, REPAK, effective_asset

PROBE = Path(__file__).resolve().parent / "_probe"
CONTENT = PROBE / "MotorTown" / "Content"
NAME = "Arini_Probe"
SIDECARS = (".uasset", ".uexp", ".ubulk", ".umap")


def repak() -> str:
    """A repak that can read Oodle-compressed mods.

    The bundled one refuses the only oo2core DLL on this machine, and it fails
    by returning nothing rather than by erroring -- which is how a scan for
    "who ships UtilityParts" silently skipped MoreTuning.
    """
    return os.environ.get("MTMI_REPAK_OODLE") or str(REPAK)


def deployed() -> Path | None:
    for p in Path(GAME_PAKDIR).glob(f"*{NAME}*_P.pak"):
        return p
    return None


def zrun() -> int:
    """One more leading z than the longest run any installed pak uses.

    Strictly redundant -- the patch index already decides, and filename order
    is only consulted between EQUAL indices. It is here because a name that
    starts with "A" reads like it loads first even when it does not, and a
    build nobody trusts gets re-litigated every time it is used.
    """
    best = 0
    for p in Path(GAME_PAKDIR).glob("*.pak"):
        if NAME in p.name:
            continue
        best = max(best, len(re.match(r"z*", p.stem, re.I).group(0)))
    return best + 1


def next_index() -> int:
    """One above the highest patch index any installed pak claims."""
    best = 0
    for p in Path(GAME_PAKDIR).glob("*.pak"):
        if NAME in p.name:
            continue
        m = re.search(r"_(\d+)_P$", p.stem)
        if m:
            best = max(best, int(m.group(1)))
    return best + 1


def seed(rel: str) -> int:
    rel = rel.strip("/").replace("\\", "/")
    # Never seed from the probe itself. effective_asset picks the last pak by
    # name, and the probe is last by name on purpose -- so without this a
    # second seed silently inherits whatever the previous experiment left in
    # that asset. It did: a Crane0 query from one test rode along into the
    # next and rejected the very winch part that test was trying to fit.
    import mt_paths
    mt_paths._EXCLUDE_PAKS = list(mt_paths._EXCLUDE_PAKS) + [NAME.lower()]
    src = Path(effective_asset(rel))
    if not src.is_file():
        print(f"  {rel} not found", file=sys.stderr)
        return 1
    dst = CONTENT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    stem = src.with_suffix("")
    n = 0
    for ext in SIDECARS:
        s = Path(str(stem) + ext)
        if s.is_file():
            shutil.copy2(s, dst.parent / s.name)
            n += 1
    print(f"  seeded {rel} from {src.parent.name}/{src.name}  ({n} file(s))")
    print(f"  edit it under {dst.parent}, then: python probe_pak.py deploy")
    return 0


def deploy() -> int:
    if not CONTENT.is_dir() or not any(CONTENT.rglob("*")):
        print("  _probe is empty -- seed something first", file=sys.stderr)
        return 1
    old = deployed()
    if old:
        try:
            old.unlink()
        except PermissionError:
            # The game holds every mounted pak open. Say so plainly -- the
            # traceback that used to come out of here reads like the tool
            # broke.
            print(f"  {old.name} is locked -- CLOSE THE GAME and run deploy again",
                  file=sys.stderr)
            return 1
    idx = next_index()
    out = Path("z" * zrun() + f"_{NAME}_{idx}_P.pak")
    subprocess.run([repak(), "pack", str(PROBE), str(out)],
                   capture_output=True, text=True)
    if not out.is_file():
        print("  packing failed", file=sys.stderr)
        return 1
    target = Path(GAME_PAKDIR) / out.name
    shutil.copy2(out, target)
    files = sorted(p.relative_to(CONTENT).as_posix()
                   for p in CONTENT.rglob("*.uasset"))
    print(f"  {target.name}  (patch index {idx}, and last by name too)")
    for f in files:
        print(f"    {f}")
    print("  REMEMBER: this shadows the real build for those assets. "
          "python probe_pak.py remove when done.")
    return 0


def remove() -> int:
    p = deployed()
    if not p:
        print("  no probe deployed")
        return 0
    p.unlink()
    print(f"  removed {p.name} -- _probe/ kept on disk")
    return 0


def status() -> int:
    staged = sorted(p.relative_to(CONTENT).as_posix()
                    for p in CONTENT.rglob("*.uasset")) if CONTENT.is_dir() else []
    print(f"  staged in _probe: {len(staged)}")
    for f in staged:
        print(f"    {f}")
    p = deployed()
    print(f"  deployed: {p.name if p else 'nothing'}")
    print(f"  next index would be: {next_index()}")
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "seed":
        if len(sys.argv) < 3:
            print("  seed needs a Content-relative asset path", file=sys.stderr)
            return 2
        return max(seed(a) for a in sys.argv[2:])
    if cmd == "deploy":
        return deploy()
    if cmd == "remove":
        return remove()
    if cmd == "status":
        return status()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
