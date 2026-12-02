#!/usr/bin/env python3
"""worldmap_align.py -- point the game's map bounds at the map image we ship.

    python worldmap_align.py <mod content dir> [--dry-run]

WHY THIS EXISTS
    The in-game map is TWO things that must agree: a texture, and the world
    rectangle the game believes that texture covers. The rectangle lives in
    DataAsset/GameResource.uasset at DriveMaps[0].WorldMap, as a centre and a
    size.

    Shipping one without the other is the quiet failure worldmap.py warns
    about in its own output: "puts the island in the right place and every
    marker in the wrong one". The island looks fine, roads sit slightly off,
    and nothing errors.

    worldmap.py records the rectangle for the image it produced in
    worldmap_bounds.json. This applies it. Before, that was a line printed for
    a human to copy, which is exactly the kind of step that gets skipped --
    the shipped pak was 18 km out in X because a texture got refreshed and the
    bounds did not.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from mt_paths import effective_pak_entries
from pathlib import Path

from mt_paths import MAPPINGS, effective_asset

BOUNDS = Path("worldmap_bounds.json")
GAME_RESOURCE = "DataAsset/GameResource.uasset"
WORLD_MAP = "UI/InGame/Map/WorldMap/T_WorldMap_Jeju.uasset"
INJECTOR = Path("MTBPInjector/bin/Release/net8.0/MTBPInjector.exe")


def wanted() -> tuple[float, float, float] | None:
    """(centre x, centre y, size) for the image worldmap.py last produced."""
    if not BOUNDS.is_file():
        return None
    try:
        b = json.loads(BOUNDS.read_text(encoding="utf-8"))
        x0, x1 = float(b["min_x"]), float(b["max_x"])
        y0, y1 = float(b["min_y"]), float(b["max_y"])
    except Exception:
        return None
    # set-worldmap takes a centre and ONE size, so the rectangle has to be
    # square. worldmap.py makes it square; take the larger span if it is not.
    return (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    content = Path(sys.argv[1])
    dry = "--dry-run" in sys.argv

    import worldmap
    tiled = worldmap.manifest_rel() is not None
    if not tiled and not (content / WORLD_MAP).is_file():
        print("  no world map staged -- bounds left alone")
        return 0
    # Restage from the copy the game loads every build: a copy staged once and
    # kept survived the 0.7.20 update and no longer parsed (MTMap gained a field).
    target = content / GAME_RESOURCE
    src = effective_asset(GAME_RESOURCE)
    if not src.is_file():
        print(f"  {GAME_RESOURCE} not found in the game -- cannot set map bounds", file=sys.stderr)
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    for ext in (".uasset", ".uexp"):
        shutil.copyfile(src.with_suffix(ext), target.with_suffix(ext))
    w = wanted()
    if w is None:
        print("  worldmap_bounds.json missing or unreadable -- bounds left alone")
        return 0
    cx, cy, size = w

    if not INJECTOR.is_file():
        print("  injector not built -- bounds left alone", file=sys.stderr)
        return 1
    args = [str(INJECTOR), "set-worldmap", "--mappings", str(MAPPINGS),
            "--uasset", str(target)]
    if not dry:
        args += ["--center-x", f"{cx:.0f}", "--center-y", f"{cy:.0f}",
                 "--size", f"{size:.0f}"]
    r = subprocess.run(args, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.strip():
            print("    " + line.strip())
    if r.returncode != 0:
        return r.returncode
    # 18 Nov 2026: DataTableFramework must ship GameResource (it also points the Decals table at its composite) and loads
    # after us, so the game takes ITS map bounds. DTF reads them from this patch file; keep it in step with the image.
    patch = Path("dtf_patches/gameresource_worldmap.json")
    want = {"WorldMapLocation": {"X": round(cx), "Y": round(cy)}, "WorldMapSize": round(size)}
    try:
        have = json.loads(patch.read_text(encoding="utf-8"))
    except Exception:
        have = None
    if have != want and not dry:
        patch.parent.mkdir(exist_ok=True)
        patch.write_text(json.dumps(want, indent=1) + chr(10), encoding="utf-8")
        # 19 Nov 2026 (MoreTuning 7adab3513): the framework ships no GameResource any more -- Arini's own carries the
        # bounds -- so this file is informational; the pak-index check below still names anyone who outranks us
        print(f"  map bounds changed -> {patch} rewritten (informational: Arini's GameResource carries them)")
    verb = "would set" if dry else "set"
    print(f"  {verb} map bounds: centre ({cx:.0f}, {cy:.0f}) size {size:.0f}")
    # 18 Nov 2026: DataTableFramework (index 99) shipped a GameResource with the OLD bounds and won over ours (index 0):
    # the picture and the roads drawn on it no longer lined up. The game reads the patch index first, then the name.
    import re
    from mt_paths import DEPLOY_PAK_NAME
    def index(n):
        m = re.search(r"_(\d+)_P\.pak$", n, re.I)
        return int(m.group(1)) if m else 0
    mine = index(DEPLOY_PAK_NAME)
    rel = "MotorTown/Content/" + GAME_RESOURCE.replace("\\", "/")
    for name, _ in effective_pak_entries(rel):
        if index(name) > mine:          # shortcut: same-index paks that sort later by name are not caught
            print(f"  note: {name} also ships {GAME_RESOURCE} and loads after {DEPLOY_PAK_NAME}: the game uses ITS map"
                  f" bounds, which it takes from dtf_patches/gameresource_worldmap.json (kept in step below)", file=sys.stderr)
    if tiled and not dry:
        # GameResource names BOTH the tile manifest and T_WorldMap_Jeju, so ship
        # both from the same image and bounds. Dropping the texture (28 Oct) left
        # the world map drawing vanilla's picture over our bounds -- seen in game
        # 30 Oct as "everything offset, island missing".
        if not Path(worldmap.TILES_SOURCE).is_file():
            print(f"  {worldmap.TILES_SOURCE} missing -- run worldmap.py build", file=sys.stderr)
            return 1
        rc = worldmap.write_tiles(content, worldmap.TILES_SOURCE, str(BOUNDS))
        if rc:
            return rc
        # sync_cooked only refreshes files already staged, so a texture that
        # once left staging never came back. Stage the cooked one if missing.
        from mt_paths import COOKED_CONTENT
        cooked = Path(COOKED_CONTENT) / WORLD_MAP
        if not (content / WORLD_MAP).is_file() and cooked.is_file():
            (content / WORLD_MAP).parent.mkdir(parents=True, exist_ok=True)
            for ext in (".uasset", ".uexp", ".ubulk", ".uptnl"):
                if cooked.with_suffix(ext).is_file():
                    shutil.copyfile(cooked.with_suffix(ext), (content / WORLD_MAP).with_suffix(ext))
            print(f"  staged {WORLD_MAP} from the editor's cooked output")
        if not (content / WORLD_MAP).is_file():
            print(f"  WARNING: no {WORLD_MAP} staged -- the in-game map will draw vanilla's", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
