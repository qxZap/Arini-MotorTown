#!/usr/bin/env python3
"""
inject_foliage_cells.py — ship foliage as instanced cells, not actors.

One StaticMeshActor per foliage instance is unshippable: each costs >=2
UObjects against UE's hard 2,162,688 cap, so ~3.4M instances crash the
game on load (see AGENTS.md "Foliage Instance Transform Model"). As
InstancedFoliageActor cells the same instances cost ~12 UObjects per
256 m tile, because instances are transforms in a buffer.

This groups the editor's foliage export by actor-partition tile, and for
each tile emits a WP cell holding an IFA whose FISMC carries the tile's
instances. Cells are registered in MainGrid exactly like the BP-actor
cells already are.

    python inject_foliage_cells.py --main-in <umap> --main-out <umap> \
        --gen-dir <mod _Generated_> [--limit N] [--mesh-filter SM_x]

--limit caps how many tiles are emitted (--limit 1 is the single-cell
render proof). Run it BETWEEN build.bat's cell stage and its mesh
injection, so the registrations land in the small map.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from build_jobs import pmap, workers

from mesh_shards import iter_entries
from mt_paths import (CELLS_DIR, MAPPINGS, WORK_DIR, REPO_ROOT_P, MOD_CONTENT_ROOT, MAP_WORK_MESHES_DIR,
                      IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z,
                      remap_asset_path)
from clone_bp_actors import cell_spec, make_cell_name, register_cells_batch

INJECTOR = REPO_ROOT_P / "MTBPInjector" / "bin" / "Release" / "net8.0" / "MTBPInjector.exe"
SHARDS = Path(os.environ.get("MTMI_PARTS_DIR") or REPO_ROOT_P / "static_meshes_parts")   # MTMI_PARTS_DIR: A/B test builds (22 Dec)

# UE's actor-partition grid for foliage. Vanilla Jeju uses 25600 for every
# single IFA — see AGENTS.md. Don't change this without re-deriving it.
GRID = 25600.0

# A minimal vanilla foliage cell: 1 IFA + 1 root + exactly 1 FISMC and no
# foreign actors, so cloning it drags nothing else into the map. Its name is
# 25 chars, which RegisterCell's byte-rename requires (equal length).
FOLIAGE_TEMPLATE = "ABCFGRNDLFUV5MG84AKVMPYBD"

# Per-mesh settings captured by ue.py. Collision comes from each MESH's own
# BodySetup.DefaultInstance — the preset set in the Static Mesh editor — so
# a mesh cooked with no collision is pass-through and one cooked solid
# blocks, per mesh, with no override list to maintain. Cull distances come
# from the foliage component, which is where those actually live.
SETTINGS_FILE = SHARDS / "foliage_settings.json"

# Only used when a mesh has NO collision setting at all from ue.py, which
# means a stale export. Warned about loudly rather than applied quietly.
SOLID_PROFILE = "BlockAll"

# Outward padding on each foliage cell's reported content bounds, in uu.
# One grid tile (25600) makes a cell stream in a full tile early, so its trees
# are resident before they enter view. 0 disables. Set MTMI_FOLIAGE_CELL_PAD.
CELL_PAD = float(os.environ.get("MTMI_FOLIAGE_CELL_PAD", "25600"))

# MTMI_FOLIAGE_COLLIDABLE_ONLY=1: ship only foliage that COLLIDES.
#
# A dedicated server does not render, so a mesh cooked NoCollision -- all the
# grass, corn and wheat -- does nothing there but cost memory. That is
# 1,524,740 of 3,478,884 instances, 44% of the total.
#
# READ THIS BEFORE REACHING FOR IT ON A SERVER BUILD. It does NOT make a
# foliage server start. What stops the server is 143 seconds of building one
# physics body per COLLIDING instance on the game thread, which outlasts the
# Steam game-server logon; the instances this flag drops have no physics bodies
# at all, so it removes none of that. Measured, not assumed -- see SERVER.md
# section 5. It saves memory and nothing else.
#
# Client builds must NEVER set this -- there the grass is the point.
COLLIDABLE_ONLY = os.environ.get("MTMI_FOLIAGE_COLLIDABLE_ONLY", "") == "1"

# MTMI_FOLIAGE_NO_INSTANCES=1: register every foliage cell, place nothing in it.
#
# For the DEDICATED SERVER. A client and a server must agree on which world
# partition cells exist: the client streams a cell in, makes it visible and
# tells the server so, and a server that has never heard of that package has
# no good answer. Shipping no foliage at all (MTMI_NO_FOLIAGE) leaves the
# server missing 2,511 of the client's 2,565 cells, which is the largest
# client/server disagreement this build has.
#
# So the cells ship -- same names, same bounds, same components, same mesh
# references -- with zero instances in them. There is nothing to render on a
# server and nothing to collide with, so the instances were only ever cost:
# one Chaos body per colliding instance is what keeps a foliage server off
# Steam entirely (SERVER.md section 5). Empty cells have none of them.
#
# Bounds still come from the REAL instance positions, so the cell a client
# streams and the cell the server holds describe the same piece of world.
NO_INSTANCES = os.environ.get("MTMI_FOLIAGE_NO_INSTANCES", "") == "1"

# MTMI_FOLIAGE_SPLIT_COLLISION=1: physics bodies only near players.
#
# A colliding instance costs ~2,185 B of physics body on top of ~415 B of
# instance data (measured in the editor, 3 Nov 2026), and foliage cells stay
# resident out to the Landscape loading range -- so ~170k tree bodies sat in
# RAM at any moment, almost none of them anywhere a vehicle could reach.
#
# With the split, the visible foliage ships NoCollision in the long-range
# Landscape cells, and every solid mesh is repeated, hidden, in a second cell
# per tile on MainGrid level 1 (25600 cells = our tile, 25600 loading range).
# Bodies then exist within ~400 m of a player and nowhere else.
SPLIT_COLLISION = os.environ.get("MTMI_FOLIAGE_SPLIT_COLLISION", "") == "1"


def is_floor_tile(mesh):
    """20 Nov 2026 (user: "you walk through the seafloor in places"): a seabed floor tile is ONE instance 0.5-4 km wide. A
    collision cell streams from its instances' positions (the tile centre) + COLL_PAD, so a tile's collision was gone a few
    hundred metres from its centre. The ~1,000 floor tiles keep their collision in the long-range render cells instead.
    24 Dec 2026 (user: "the park bridge has collision only on some parts"): Mangalia's street-surface tiles are the same
    case -- one 512 m instance each, whose collision cell streamed only near its pivot. On land the terrain 6 cm under it
    hid that; the lake boardwalk rides in tile 04_04 with water under it, so you fell through wherever that cell was out."""
    return "/SM_SB_Floor_" in str(mesh) or "/SM_MP_Surf_" in str(mesh)
# MTMI_SEABED_SHORT_CELLS=1 (22 Nov 2026 perf pass): seabed PROPS -- everything under /DC/Seabed/ except the floor
# tiles -- leave the Landscape render cells (resident to ~4.3 km) for one cell per tile on MainGrid level 1, the grid the
# collision cells use: resident within the MainGrid loading range + MTMI_SEABED_CELL_PAD of their instances (~0.5 km),
# visible AND carrying their own collision (so no hidden duplicate in the collision cell). Underwater nothing is seen
# past ~25 m and the per-mesh culls stop every prop by 450 m, so the 4 km residency only cost RAM: worst spot measured
# 972k resident props -> 109k. The floor tiles stay where they are (long range, their own collision).
SEABED_SHORT = os.environ.get("MTMI_SEABED_SHORT_CELLS", "") == "1"
SEABED_PAD = float(os.environ.get("MTMI_SEABED_CELL_PAD", "25600"))
# MTMI_SEABED_CELL_TILES=4 (22 Nov 2026, test): one seabed prop cell per 4 x 4 tiles (1 km, MainGrid L2) instead of one per
# tile: ~4,400 cells for ~19,300. One cell per grid square, which is what the level warning further down needs.
SEABED_LEVELS = {1: 1, 2: 2, 4: 3}          # tiles per side -> MainGrid GridLevels index
SEABED_TILES = int(os.environ.get("MTMI_SEABED_CELL_TILES", "1"))
if SEABED_TILES not in SEABED_LEVELS:
    raise SystemExit(f"MTMI_SEABED_CELL_TILES must be 1, 2 or 4, not {SEABED_TILES}")


# MTMI_FOLIAGE_SHORT_MESHES (22 Dec 2026 RAM pass): small land meshes (lowercase path substrings) that ride the seabed
# props' short-range cells instead of the 4.1 km Landscape ones. Grass drew to 400 m but stayed resident to ~4.5 km: 747k
# resident clumps at the worst spot, ~99k in short cells. A short cell is only GUARANTEED resident within the MainGrid
# loading range (256 m), so every mesh listed here must cull by 25600 -- checked in main().
SHORT_MESHES = tuple(x.strip().lower() for x in os.environ.get("MTMI_FOLIAGE_SHORT_MESHES", "").split(",") if x.strip())


def short_square(tile):
    """The MainGrid level square a tile's short cell belongs to. 27 Dec 2026 (user: "things on buildings disappear when I get
    close"): 0.7.21 cooks levels above 0 half a square off the world origin (non-aligned), so the old tile // side squares
    straddled four real ones and were keyed to one: content lay up to 512 m outside the square that loads it, and 45% of
    the ground had its props unloaded while you stood on it. Side 1 cannot line up (128 m off, inside the 256 m range)."""
    return tuple((t + SEABED_TILES // 2) // SEABED_TILES for t in tile[:2])


def is_seabed_prop(mesh):
    """True for everything that goes into the short-range cells (seabed props, and the MTMI_FOLIAGE_SHORT_MESHES)."""
    if not SEABED_SHORT or is_floor_tile(mesh):
        return False
    low = str(mesh).lower()
    return "/dc/seabed/" in low or any(s in low for s in SHORT_MESHES)


# How much earlier a collision cell streams in than its contents' own bounds.
COLL_PAD = float(os.environ.get("MTMI_FOLIAGE_COLLISION_PAD", "12800"))

# What the Landscape grid ships with when MTMI_LANDSCAPE_LOADING_RANGE is
# unset. Foliage cells live on that grid, so this -- not MainGrid's 25600 --
# is the distance a cell stays resident to.
LANDSCAPE_RANGE_VANILLA = 409600.0

# asset_path -> collision profile, read from the cooked mesh at build time.
# Authoritative over foliage_settings.json: that file is an editor snapshot
# and goes stale the moment a mesh is re-cooked without re-exporting.
mesh_collision: dict[str, str] = {}


def read_shipped_collision(mesh_paths: dict, im, vanilla_ok=False) -> dict:
    """Ask the injector what each shipped mesh says about its own collision.

    One subprocess for the whole set. A mesh we cannot read is simply absent
    from the result, and comp_settings falls back to the editor snapshot.
    """
    disk_to_asset = {}
    for apath in set(mesh_paths.values()):
        rel = im.game_path_to_disk(apath) if apath else None
        if not rel:
            continue
        p = MOD_CONTENT_ROOT / (rel + ".uasset")
        if not p.is_file() and vanilla_ok:
            p = Path(im.GAME_CONTENT) / (rel + ".uasset")      # a placed vanilla mesh is never copied into the mod
        if p.is_file():
            disk_to_asset[str(p)] = apath
    if not disk_to_asset:
        return {}
    listing = WORK_DIR / "mesh_collision_list.txt"
    listing.parent.mkdir(parents=True, exist_ok=True)
    listing.write_text("\n".join(disk_to_asset), encoding="utf-8")
    r = subprocess.run([str(INJECTOR), "mesh-collision", "--list", str(listing),
                        "--mappings", str(MAPPINGS)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"    WARNING: mesh-collision failed ({r.returncode}) — falling back "
              f"to the editor snapshot for collision", file=sys.stderr)
        if r.stderr:
            print(r.stderr.strip()[:500], file=sys.stderr)
        return {}
    out = {}
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 2 or not parts[1]:
            continue
        apath = disk_to_asset.get(parts[0])
        if apath:
            out[apath] = parts[1]
    solid = sum(1 for v in out.values() if v != "NoCollision")
    print(f"  collision read from {len(out)} shipped mesh(es): "
          f"{solid} solid, {len(out) - solid} pass-through")
    return out

# Fallback instance cull distances, applied ONLY when the editor exported 0.
# Default 0 = pass the editor's value through untouched, so 0 keeps its UE
# meaning of "never cull" and foliage draws to the horizon. That is the
# intended look here, and Nanite makes the distant geometry affordable.
# Set these to e.g. 20000/50000 (the vanilla foliage values) to reinstate a
# fade instead. A non-zero editor value always wins over both.
CULL_START_DEFAULT = int(os.environ.get("MTMI_FOLIAGE_CULL_START", "0"))
CULL_END_DEFAULT   = int(os.environ.get("MTMI_FOLIAGE_CULL_END", "0"))

# Per-mesh cull overrides: "substr:start:end,substr:start:end".
# Grass does not need the same draw distance as a tree, and grass is where
# the geometry is: the merged Clump meshes hold 16/64/256/1024 blades EACH,
# so ~870k clump instances are ~217M drawn meshes. Halving grass draw
# distance quarters the grass area on screen, which is the cheapest large
# win available without repainting.
CULL_OVERRIDES = []
for _rule in os.environ.get("MTMI_FOLIAGE_CULL_OVERRIDES", "").split(","):
    _p = _rule.split(":")
    if len(_p) == 3 and _p[0].strip():
        try:
            CULL_OVERRIDES.append((_p[0].strip().lower(), int(_p[1]), int(_p[2])))
        except ValueError:
            pass

# Meshes that cast no shadow (substrings of the path): flat ground such as Mangalia's street surface, whose 1 cm paint
# and kerb steps threw small black slivers under low headlights (15 Dec 2026).
NO_SHADOW = tuple(x.strip().lower() for x in os.environ.get("MTMI_FOLIAGE_NO_SHADOW", "").split(",") if x.strip())
# water3 (25 Dec 2026, the user: foliage casting shadows where it is not drawn): the distance-field scene keeps every
# instance whatever its cull distance, so a mesh culled before the sun's DF shadow range (DistanceFieldShadowDistance,
# 300 m) shadowed the ground from instances that are gone. Such meshes leave DF lighting (bAffectDistanceFieldLighting
# false); inside the CSM range (~42 m) they still cast. 0 = off.
DF_SHADOW_CM = int(os.environ.get("MTMI_FOLIAGE_DF_SHADOW_CM", "30000"))

# Meshes promoted to persistent-level StaticMeshActors by import_meshes
# (MTMI_FOLIAGE_AS_ACTORS). Same env var on both sides so the two paths
# can't disagree about who owns a mesh.
AS_ACTORS = tuple(
    x.strip().lower()
    for x in os.environ.get("MTMI_FOLIAGE_AS_ACTORS", "").split(",")
    if x.strip()
)


def resolve_cull(mesh_path: str, src: dict) -> tuple[int, int]:
    """The cull pair a mesh will actually ship with.

    One function because there used to be two routes to this answer and they
    disagreed. The build applied the per-mesh overrides; the margin check below
    read only foliage_settings.json and the flat default, so it judged a build
    against numbers that build was not using -- and cried "2.4s is not long
    enough" about a pak whose cells carried 55,000, worth 7.8s. A check that
    reports on values other than the shipped ones is worse than no check.
    """
    cs = src.get("instance_start_cull_distance") or 0
    ce = src.get("instance_end_cull_distance") or 0
    cs = cs if cs > 0 else CULL_START_DEFAULT
    ce = ce if ce > 0 else CULL_END_DEFAULT
    low = (mesh_path or "").lower()
    for sub, ostart, oend in CULL_OVERRIDES:
        if sub in low:
            return ostart, oend
    return cs, ce


def load_settings() -> dict:
    """asset_key -> {collision_profile_name, instance_*_cull_distance, ...}."""
    if not SETTINGS_FILE.is_file():
        print(f"  WARNING: {SETTINGS_FILE.name} missing — re-run ue.py to capture "
              f"your foliage settings — collision and materials cannot be "
              f"resolved without it.", file=sys.stderr)
        return {}
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"  WARNING: could not read {SETTINGS_FILE.name}: {e}", file=sys.stderr)
        return {}


def _cull_test(mesh: str, z_local: float, cull, rng) -> bool:
    """True if this instance should be dropped from the build.

    Z is the EDITOR-space value straight out of the export, deliberately:
    that's the number you read off the viewport, so a sea level of -145 in
    the editor is -145 here. The world offset is applied afterwards.

    Feathering fades removal out over a band above zmax so the treeline
    isn't a razor-straight cut at exactly the waterline.
    """
    meshes, zmax, feather = cull
    if not meshes or zmax is None:
        return False
    low = mesh.lower()
    if not any(m in low for m in meshes):
        return False
    if z_local <= zmax:
        return True
    if feather <= 0:
        return False
    over = z_local - zmax
    return over < feather and rng.random() < (1.0 - over / feather)


# Racetrack footprints (1 Dec 2026): no foliage (and so no tree collision) on a circuit, its run-offs, pits, roads and
# docks. dc_work/racetrack/design/foliage_exclusion.py writes the zones as discs (editor cm, radius <= 50 m) along
# each footprint; an instance inside any disc is dropped here, at build time -- never by deleting foliage in the level.
EXCLUDE_FILE = Path(os.environ.get("MTMI_FOLIAGE_EXCLUDE",
                                   str(Path(__file__).resolve().parent / "dc_work" / "racetrack" / "foliage_exclusion.json")))
_EXCL = None
_EXCL_R = None
# 2 Dec 2026: the island's GROUND ships as foliage too (SM_DarkDirtLowHillA patches, scale 10): culling those on the
# footprints left the circuits floating over the bare base terrain in game
_GROUND = ("LowHill", "Ground", "FloatingIsland", "Landscape", "Hills_")
_NEVER = ("SM_SB_", "SM_MP_")        # 1 Dec 2026: a seabed floor TILE's pivot fell on the GPA footprint and the tile went


def _excluded(x: float, y: float, key: str = "") -> bool:
    """inside a racetrack exclusion: a disc of a chain, or a set cell of a raster (each optionally limited to asset
    keys containing one of its "keys", e.g. trees and big rocks get a wider margin for their crowns)."""
    global _EXCL, _EXCL_R
    if _EXCL is None:
        _EXCL, _EXCL_R = {}, []
        if EXCLUDE_FILE.is_file():
            data = json.load(open(EXCLUDE_FILE, encoding="utf-8"))
            for ch in data.get("chains", []):
                keys = tuple(ch.get("keys", ()))
                for px, py, r in ch["pts"]:
                    _EXCL.setdefault((int(px // 5000), int(py // 5000)), []).append((px, py, r * r, keys))
            for rs in data.get("rasters", []):           # 1 Dec 2026: the placed meshes' exact footprints
                import numpy as np
                z = np.load(EXCLUDE_FILE.parent / rs["file"])
                grid = np.unpackbits(z["bits"])[:int(z["ny"]) * int(z["nx"])].reshape(int(z["ny"]), int(z["nx"])).astype(bool)
                _EXCL_R.append((rs["x0"], rs["y0"], rs["cell"], grid, tuple(rs.get("keys", ()))))
    if key.startswith(_NEVER):                            # the seabed and Metropolis scatter are not ours to cull
        return False
    if any(g in key for g in _GROUND):                    # the ground itself: the circuits were built on it
        return False
    for x0, y0, cell, grid, keys in _EXCL_R:
        if keys and not any(k in key for k in keys):
            continue
        i, j = int((y - y0) // cell), int((x - x0) // cell)
        if 0 <= i < grid.shape[0] and 0 <= j < grid.shape[1] and grid[i, j]:
            return True
    if not _EXCL:
        return False
    cx, cy = int(x // 5000), int(y // 5000)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for px, py, r2, keys in _EXCL.get((cx + dx, cy + dy), ()):
                if (x - px) ** 2 + (y - py) ** 2 < r2 and (not keys or any(k in key for k in keys)):
                    return True
    return False


# Mangalia (1 Dec 2026, dc_work/metropolis): the island stands on Arini's seabed; seabed scatter under its land is dropped
# (footprint.py) -- only while the island ships (its mp_ shard is installed), or the sea there would lose its floor props
_MANGALIA = None


def _under_mangalia(x: float, y: float, z: float, shard: str = "", key: str = "") -> bool:
    """buried under its land, or a shipped seabed row its own new seabed replaces (footprint.replaced)"""
    global _MANGALIA
    if _MANGALIA is None:
        _MANGALIA = False
        if (SHARDS / "mp_Mangalia_00000.jsonl").is_file():
            sys.path.insert(0, str(Path(__file__).resolve().parent / "dc_work" / "metropolis"))
            import footprint
            _MANGALIA = footprint
    if not _MANGALIA or not shard.startswith(("sbfol", "sbsm", "zsm")) or shard.startswith("sbfol_mangalia"):
        return False        # only the SHIPPED seabed: the island's own tiles and props sit at or under its ground by design
    return _MANGALIA.buried(x, y, z) or _MANGALIA.replaced(shard, key, x, y)


def parse_shards(job: tuple) -> tuple[dict, dict, dict]:
    """(groups, culled, folders as painted) of these shards. Runs in a worker process, so it takes all it needs."""
    shards, mesh_filter, cull = job
    groups: dict[tuple, list] = collections.defaultdict(list)
    # Fixed seed: the feather band must be reproducible, or every rebuild
    # would eat a slightly different set of trees.
    rng = random.Random(1337)
    culled = collections.Counter()
    # Folders as PAINTED, before any remap — the remap guard needs to know
    # what the level actually contains, not what we rewrote it to.
    src_folders: collections.Counter = collections.Counter()
    for shard in shards:
        with open(shard, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                e = json.loads(line)
                # Group by the full asset PATH. Two mesh folders (Nature =
                # winter, NatureGreen = green) hold identically-named meshes,
                # so keying by asset_key silently merged them and shipped one
                # folder for both -- 1.3M winter instances rendered green.
                key = remap_asset_path(e.get("asset_path", "")) or e.get("asset_key")
                if mesh_filter and e.get("asset_key") != mesh_filter:
                    continue
                # Handled by import_meshes as persistent-level actors so they
                # can never pop in — must not also become cell foliage, or
                # they'd ship twice.
                if AS_ACTORS and any(a in str(e.get("asset_key","")).lower() for a in AS_ACTORS):
                    continue
                if _cull_test(str(e.get("asset_key","")), e["Z"], cull, rng):
                    culled[str(e.get("asset_key",""))] += 1
                    continue
                if _excluded(e["X"], e["Y"], str(e.get("asset_key", ""))):
                    culled["racetrack:" + str(e.get("asset_key", ""))] += 1
                    continue
                if _under_mangalia(e["X"], e["Y"], e["Z"], Path(shard).name, str(e.get("asset_key", ""))):
                    culled["under Mangalia:" + str(e.get("asset_key", ""))] += 1
                    continue
                x = e["X"] + IMPORT_OFFSET_X
                y = e["Y"] + IMPORT_OFFSET_Y
                z = e["Z"] + IMPORT_OFFSET_Z
                tile = (int(x // GRID), int(y // GRID), int(z // GRID))
                groups[(tile, key)].append((
                    x, y, z,
                    e.get("Pitch", 0.0), e.get("Yaw", 0.0), e.get("Roll", 0.0),
                    e.get("ScaleX", 1.0), e.get("ScaleY", 1.0), e.get("ScaleZ", 1.0)))
                ap_raw = e.get("asset_path", "")
                if "/" in ap_raw:
                    src_folders[ap_raw.rsplit("/", 2)[-2]] += 1
    return dict(groups), culled, src_folders


def load_tiles(mesh_filter: str | None, cull=((), None, 0.0)) -> tuple[dict, dict, dict]:
    """Group every foliage instance by (tile, mesh). Streamed line by line —
    the export runs to millions of entries and must never be json.load'ed
    whole. Instances are held as bare tuples, not dicts: at 3.4M entries the
    dict form costs several GB for no benefit.

    One worker per shard, joined in shard order, so every group and the order of the groups are the serial run's.
    A feathered cull draws from one random stream across all shards: that one stays in a single worker."""
    # 19 Nov 2026: sbfol_* = the seabed scatter (dc_work/seabed_v2/game), its own prefix so ue.py's export (which clears fol_*) leaves it
    shards = sorted(list(SHARDS.glob("fol_*.jsonl")) + list(SHARDS.glob("sbfol_*.jsonl"))
                    + list(SHARDS.glob("mpfol_*.jsonl")))   # 1 Dec 2026: Constanta's street furniture (dc_work/metropolis/city.py)
    groups: dict[tuple, list] = collections.defaultdict(list)
    culled, src_folders = collections.Counter(), collections.Counter()

    def join(part):
        g, c, f = part
        for k, inst in g.items():
            groups[k].extend(inst)
        culled.update(c)
        src_folders.update(f)

    meshes, zmax, feather = cull
    n = workers(0.8)
    if n == 1 or len(shards) < 2 or (meshes and zmax is not None and feather > 0):
        join(parse_shards((shards, mesh_filter, cull)))
    else:
        with ProcessPoolExecutor(min(n, len(shards))) as pool:
            for part in pool.map(parse_shards, [([shard], mesh_filter, cull) for shard in shards]):
                join(part)
    paths = {key: key for _tile, key in groups}
    if culled:
        print(f"  culled {sum(culled.values()):,} instance(s) below Z={cull[1]} "
              f"(feather {cull[2]}): "
              + ", ".join(f"{k} {v:,}" for k, v in culled.most_common()))
    return groups, paths, src_folders


def load_cell_meshes() -> tuple[dict, dict, dict]:
    """The meshes import_meshes moved out of the map (MTMI_ROCKS_IN_CELLS / MTMI_PLACED_SIZE_TIERS). Stage 2's shards
    decide, not the env, so the two stages cannot ship a mesh twice or not at all. World coordinates already.
    Returns key -> instances, key -> mesh path, key -> cull end; the key differs from any painted group of that mesh."""
    groups, paths, culls = collections.defaultdict(list), {}, {}
    for e in iter_entries(MAP_WORK_MESHES_DIR, prefix="cellmesh"):
        end = e.get("cull_end")
        key = f"{e['asset_path']}#cell{end or ''}"
        paths[key] = e["asset_path"]
        if end:
            culls[key] = end
        groups[key].append(tuple(float(e[k]) for k in
                                 ("X", "Y", "Z", "Pitch", "Yaw", "Roll", "ScaleX", "ScaleY", "ScaleZ")))
    return groups, paths, culls


def load_sma_rows() -> list:
    """Placed StaticMeshActors import_meshes moved out of the persistent level (MTMI_SMA_CELLS, smacell_* shards). They are
    inject-static'ed, as actors, into the render cell of their tile below. World coordinates already."""
    return list(iter_entries(MAP_WORK_MESHES_DIR, prefix="smacell"))


def sma_home(tile: tuple, land_xy: dict) -> tuple:
    """The tile whose render cell takes an actor standing in `tile`: the one with land foliage at the same (tx, ty) if
    there is one (a cell is keyed by X/Y only; land_xy maps (tx, ty) -> that tile), else `tile` itself."""
    return land_xy.get(tile[:2], tile)


def place_cell_meshes(by_tile: dict, cell_groups: dict, is_solid) -> tuple[dict, dict]:
    """tile -> extra (key, instances) for its render cell, and the same for its collision cell.

    One home per grid square, an existing foliage cell wherever there is one, so no second cell lands on a key:
    render = one component per mesh per Landscape square (512 m, resident 4.1 km), collision = per MainGrid L1
    square (256 m) by pivot. WP picks cells by grid square, not content bounds: a body is there from 256 m away
    from its square, whatever the pads say, so only meshes far smaller than that may come here."""
    render_home, solid_home = {}, {}
    for t in sorted(by_tile):
        land = [m for m, _ in by_tile[t] if not is_seabed_prop(m)]
        if land:
            render_home.setdefault((t[0] // 2, t[1] // 2), t)
        if any(not is_floor_tile(m) and is_solid(m) for m in land):
            solid_home.setdefault(t[:2], t)
    render, solid = (collections.defaultdict(lambda: collections.defaultdict(list)) for _ in range(2))
    for key in sorted(cell_groups):
        for r in cell_groups[key]:
            t = tuple(int(v // GRID) for v in r[:3])
            render[render_home.setdefault((t[0] // 2, t[1] // 2), t)][key].append(r)
            solid[solid_home.setdefault(t[:2], t)][key].append(r)
    return tuple({t: list(v.items()) for t, v in d.items()} for d in (render, solid))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--main-in", required=True)
    ap.add_argument("--main-out", required=True)
    ap.add_argument("--gen-dir", required=True)
    ap.add_argument("--limit", type=int, default=0, help="max tiles to emit (0 = all)")
    ap.add_argument("--mesh-filter", help="only this asset_key (proof runs)")
    ap.add_argument("--cull-meshes", default="",
                    help="comma-separated substrings; instances of matching "
                         "meshes below --cull-zmax are dropped from the build. "
                         "Non-destructive: your level is untouched.")
    ap.add_argument("--cull-zmax", type=float, default=None,
                    help="EDITOR-space Z at/below which matching instances are "
                         "dropped (e.g. -145 for sea level).")
    ap.add_argument("--cull-feather", type=float, default=0.0,
                    help="soften the cut: removal probability fades from 1 at "
                         "--cull-zmax to 0 this many units above it.")
    args = ap.parse_args()

    def comp_settings(mesh: str) -> dict:
        """Everything we stamp onto this mesh's component.

        Collision comes from the MESH and nothing else. ue.py reads the
        mesh's own BodySetup.DefaultInstance -- the collision preset set in
        the Static Mesh editor -- so a mesh cooked with no collision is
        pass-through and one cooked solid blocks. There is deliberately no
        override list: this is a framework, and a per-mesh setting the
        author already made is a better answer than a list of exceptions
        every user has to maintain.

        Values are always stated explicitly, never left to inherit: extra
        IFAs are cloned from the primary FISMC after it has been mutated,
        so an unset field would silently pick up the previous mesh's.
        """
        # `mesh` is the full asset path. ue.py keys settings by path too,
        # but an export made before that change keys by short name — accept
        # both so a stale settings file still resolves.
        src = settings.get(mesh)
        if src is None:
            short = mesh.rsplit("/", 1)[-1].split(".")[0]
            src = settings.get(short)
            if src is not None and not _warned_legacy:
                print(f"    note: foliage_settings.json is keyed by mesh NAME "
                      f"(pre-path export). Two folders sharing a name cannot be "
                      f"told apart — re-run ue.py for per-folder settings.",
                      file=sys.stderr)
                _warned_legacy.append(True)
        src = src or {}
        # The cooked mesh wins. The editor snapshot is only a fallback for
        # meshes the injector could not read.
        prof = mesh_collision.get(mesh) or src.get("collision_profile_name")
        if not prof:
            print(f"    WARNING: {mesh} has no collision setting from the cooked "
                  f"mesh or ue.py — defaulting to {SOLID_PROFILE}", file=sys.stderr)
            prof = SOLID_PROFILE
        out = {"collision": prof}
        cs, ce = resolve_cull(mesh, src)
        if mesh in cell_culls:
            cs, ce = cell_culls[mesh] * 9 // 10, cell_culls[mesh]
        out["cull_start"] = str(cs)
        out["cull_end"] = str(ce)
        if any(k in mesh.lower() for k in NO_SHADOW):
            out["cast_shadow"] = "0"       # absent = the class default (casts), so other cells keep their hash
        if DF_SHADOW_CM and ce < DF_SHADOW_CM:
            out["df_shadow"] = "0"         # absent = the class default (in DF lighting), so other cells keep their hash
        mats = src.get("override_materials")
        if mats:
            out["materials"] = json.dumps(mats)
        return out

    if not INJECTOR.is_file():
        print(f"MTBPInjector not built: {INJECTOR}", file=sys.stderr)
        return 1
    if not (CELLS_DIR / f"{FOLIAGE_TEMPLATE}.umap").is_file():
        print(f"foliage template cell missing: {FOLIAGE_TEMPLATE}", file=sys.stderr)
        return 1

    gen_dir = Path(args.gen_dir)
    gen_dir.mkdir(parents=True, exist_ok=True)

    cull = (tuple(m.strip().lower() for m in args.cull_meshes.split(",") if m.strip()),
            args.cull_zmax, args.cull_feather)
    groups, mesh_paths, src_folders = load_tiles(args.mesh_filter, cull)
    cell_groups, cell_paths, cell_culls = ({}, {}, {}) if args.mesh_filter else load_cell_meshes()
    sma_rows = load_sma_rows()
    lamp_file = WORK_DIR / "lamp_cells.json"
    lamp_rows = json.loads(lamp_file.read_text(encoding="utf-8")) if lamp_file.is_file() else []
    if sma_rows and (args.mesh_filter or args.limit):
        print("  ERROR: --mesh-filter/--limit would drop the placed meshes MTMI_SMA_CELLS moved here", file=sys.stderr)
        return 1
    if cell_groups and not SPLIT_COLLISION:
        print("  ERROR: meshes were moved into cells, which needs MTMI_FOLIAGE_SPLIT_COLLISION=1", file=sys.stderr)
        return 1
    mesh_paths.update(cell_paths)
    if not groups and not cell_groups and not sma_rows and not lamp_rows:
        print("  no foliage entries — nothing to do")
        return 0

    # A remap rewrites paths blindly. If its DESTINATION folder is already
    # painted in the level, the two sets collapse into one and the
    # distinction you authored by hand is silently destroyed — e.g.
    # NatureGreen/=Nature/ turned every green tree white. Refuse rather
    # than ship 2.3M wrong instances.
    for rule in os.environ.get("MTMI_MESH_REMAP", "").split(","):
        if "=" not in rule:
            continue
        src_f, dst_f = (x.strip().strip("/").split("/")[-1] for x in rule.split("=", 1))
        if src_f in src_folders and dst_f in src_folders:
            print(
                f"\n  ERROR: MTMI_MESH_REMAP says {src_f} -> {dst_f}, but BOTH are"
                f" painted in the level ({src_folders[src_f]:,} and"
                f" {src_folders[dst_f]:,} instances)."
                f"\n  Applying it would collapse them into one set and lose the"
                f" distinction you authored."
                f"\n  Clear MTMI_MESH_REMAP in .env, or remove one set from the"
                f" level.", file=sys.stderr)
            return 1

    # Ship the meshes our cells reference. import_meshes only copies assets
    # for entries it actually processes, and the foliage entries are dropped
    # there (--skip-foliage) precisely because we place them here instead —
    # so nothing else copies these. Without it a cell points at a mesh that
    # is not in the pak and its instances render nothing.
    import import_meshes as im
    script_dir = str(REPO_ROOT_P)

    # Re-exporting from the editor while a build runs silently splices two
    # different scenes into one pak: the mesh stage already read the old
    # shards, this stage would read the new ones. Stage 2 writes
    # map_work_changes.json when it finishes, so any shard newer than that
    # file arrived mid-build.
    stage2 = WORK_DIR / "map_work_changes.json"
    if stage2.is_file():
        cutoff = stage2.stat().st_mtime
        fresh = [p.name for p in SHARDS.glob("*.jsonl") if p.stat().st_mtime > cutoff]
        if fresh:
            print(f"  ERROR: the editor export changed mid-build — {len(fresh)} shard(s) "
                  f"written after the mesh stage finished ({', '.join(sorted(fresh)[:4])}"
                  f"{'...' if len(fresh) > 4 else ''}).", file=sys.stderr)
            print(f"         This pak would mix meshes from the old scene with foliage "
                  f"from the new one. Re-run build.bat with the editor export finished.",
                  file=sys.stderr)
            return 1

    settings = load_settings()
    for key, apath in cell_paths.items():
        if apath in settings:
            settings[key] = settings[apath]
    _warned_legacy: list = []
    shipped = collections.Counter()
    for key, apath in sorted(mesh_paths.items()):
        rel = im.game_path_to_disk(apath) if apath else None
        if not rel:
            shipped["no path"] += 1
            print(f"    WARNING: no asset_path for {key}", file=sys.stderr)
            continue
        shipped[im.copy_asset_to_mod(rel, script_dir)] += 1
    print("  meshes: " + ", ".join(f"{v} {k}" for k, v in sorted(shipped.items())))

    # Collision is read from the mesh we are about to SHIP, not from the
    # editor snapshot in foliage_settings.json. Re-cook a tree with a new
    # collision box and the change reaches the game on the next build --
    # no scene re-export, and nothing quietly reverting your edit.
    painted_paths = {k: v for k, v in mesh_paths.items() if k not in cell_paths}
    mesh_collision.update(read_shipped_collision(painted_paths, im))
    if cell_paths:
        # Kept under the moved meshes' own keys: what a painted copy of the same mesh ships with must not change.
        found = read_shipped_collision(cell_paths, im, vanilla_ok=True)
        mesh_collision.update({key: found[p] for key, p in cell_paths.items() if p in found})

    empty_meshes: set[str] = set()

    # SERVER builds: ship no INSTANCES for foliage that cannot collide. It
    # renders on nobody and blocks nothing, so on a dedicated server a
    # NoCollision instance is pure cost.
    #
    # The meshes stay in `groups`, emptied rather than removed. Removing them
    # deleted every tile that held nothing but grass -- 2,565 cells became
    # 2,407 -- and a cell the client has and the server does not is what drops
    # players off the island (section 5a of SERVER.md). The cell must exist
    # even when there is nothing left to put in it.
    if COLLIDABLE_ONLY:
        drop = {k for k, v in mesh_collision.items() if v == "NoCollision"}
        if drop:
            before_i = sum(len(v) for v in groups.values())
            # NOT removed from `groups`: cell bounds are computed from real
            # instance positions further down, and a tile whose every mesh was
            # emptied here would have none left to compute them from. The set
            # is applied at write time instead.
            empty_meshes.update(drop)
            after_i = sum(len(v) for k, v in groups.items() if k[1] not in drop)
            print(f"  collidable-only: emptied {len(drop)} mesh(es), "
                  f"{before_i - after_i:,} of {before_i:,} instance(s) "
                  f"({(before_i - after_i) / max(before_i, 1) * 100:.0f}%) "
                  f"-- cells kept")
            for d in sorted(drop):
                print(f"    - {d.rsplit('/', 1)[-1]}")

    # State the resolved mesh set explicitly, every build. The seasonal remap
    # is an .env value, so without this the only way to find out which set
    # shipped is to load the game and look at a tree — and a stale or cleared
    # MTMI_MESH_REMAP silently produces a different map from the same export.
    folders = collections.Counter()
    for key in sorted(mesh_paths):
        ap = mesh_paths[key]
        folders[ap.rsplit("/", 1)[0] if "/" in ap else "?"] += 1
    # INVARIANT: instances must stop drawing BEFORE their cell unloads.
    # If foliage is still drawing when its cell goes, it vanishes in one hard
    # pop, and looking back at a cell you just left shows bare ground. Cull
    # end below the loading range makes the fade happen while resident.
    #
    # The range that matters is the LANDSCAPE grid's, because that is where
    # these cells are registered (see spec["grid"] below).
    # MTMI_WP_LOADING_RANGE is MainGrid's and has never applied to foliage --
    # checking against it reported on a build nobody was making, and hid the
    # fact that foliage was resident to 4 km (996k instances, 519k physics
    # bodies, 29% of the island, at all times).
    _lr = (os.environ.get("MTMI_LANDSCAPE_LOADING_RANGE", "").strip()
           or str(LANDSCAPE_RANGE_VANILLA))
    if _lr:
        try:
            # A cell claims bounds CELL_PAD larger than its contents, so it
            # loads that much earlier. Judging the cull against the bare
            # loading range reports on a build we are not making.
            lr = float(_lr) + CELL_PAD
            worst = max((resolve_cull(mesh_paths[k], settings.get(k) or {})[1]
                         for k in mesh_paths), default=0)
            if worst == 0:
                print(f"  foliage never culls (cull end 0) — draws to the horizon "
                      f"and pops out when its cell unloads at {lr:,.0f}. Raise "
                      f"MTMI_LANDSCAPE_LOADING_RANGE to push the pop further out, or set "
                      f"MTMI_FOLIAGE_CULL_END to fade instead.")
            elif worst >= lr:
                print(f"  WARNING: cull end {worst:,.0f} >= loading range {lr:,.0f}. "
                      f"Foliage still draws when its cell unloads, so it will pop "
                      f"out instead of fading. Lower the cull or raise "
                      f"MTMI_LANDSCAPE_LOADING_RANGE.", file=sys.stderr)
            else:
                # Headroom in SECONDS, because uu does not say whether it is
                # enough. It is the whole window a cell has to come off the pak
                # between becoming eligible and becoming visible, and what
                # spends that window is the player's speed. 6,800 uu read like
                # a pass and is 2.4 s at 100 km/h -- too short, which is how
                # foliage ended up arriving in front of the car fully grown.
                head = lr - worst
                secs = head / 2777.8          # 100 km/h in uu/s
                print(f"  draw/stream margin: cull ends {worst:,.0f}, "
                      f"cell unloads {lr:,.0f} ({head:,.0f} uu = {secs:.1f}s "
                      f"at 100 km/h)")
                if secs < 5.0:
                    print(f"  WARNING: {secs:.1f}s is not long enough to stream "
                          f"a cell in. Foliage will appear already grown rather "
                          f"than fading up. Lower MTMI_FOLIAGE_CULL_END or the "
                          f"per-mesh overrides, or raise MTMI_LANDSCAPE_LOADING_RANGE.",
                          file=sys.stderr)
        except ValueError:
            pass
    # short-cell land meshes must stop drawing inside the 256 m their cell is guaranteed resident for, or they pop out
    late = sorted({mesh_paths[k] for k in mesh_paths if is_seabed_prop(k) and "/dc/seabed/" not in str(k).lower()
                   and not 0 < resolve_cull(mesh_paths[k], settings.get(k) or {})[1] <= 25600})
    if late:
        raise SystemExit("MTMI_FOLIAGE_SHORT_MESHES: these short-cell meshes cull beyond 25600 (or never): "
                         + ", ".join(late[:10]) + " -- add an MTMI_FOLIAGE_CULL_OVERRIDES rule <= 25600 before the default")

    print("  mesh set:")
    for folder, n in sorted(folders.items(), key=lambda kv: -kv[1]):
        print(f"      {n:>3} mesh(es)  {folder}")

    # Override materials are referenced by the COMPONENT, not the mesh, so
    # copy_cooked_dependencies (which follows mesh refs) never sees them.
    # Unshipped, the game silently falls back to the mesh's own material.
    matpaths = set()
    for key in mesh_paths:
        for m in (settings.get(key) or {}).get("override_materials") or []:
            if m.get("path"):
                matpaths.add(m["path"])
    if matpaths:
        ms = collections.Counter()
        for ap in sorted(matpaths):
            rel = im.game_path_to_disk(ap)
            if rel:
                ms[im.copy_asset_to_mod(rel, script_dir)] += 1
        print("  override materials: " + ", ".join(f"{v} {k}" for k, v in sorted(ms.items())))
        if ms["missing"] or ms["unset"]:
            print("  ERROR: override material(s) missing from game and cooked output "
                  "— foliage would render with the wrong material", file=sys.stderr)
            return 1
    if shipped["missing"] or shipped["unset"]:
        print("  ERROR: foliage meshes missing from both game and cooked output "
              "— their instances would render nothing", file=sys.stderr)
        return 1

    ordered = sorted(groups.items(), key=lambda kv: -len(kv[1]))
    total = sum(len(v) for _, v in ordered)
    print(f"  {total:,} instance(s) in {len(ordered):,} (tile, mesh) group(s)"
          + (f" [mesh={args.mesh_filter}]" if args.mesh_filter else ""))

    # ONE cell per tile, carrying every mesh type in that tile as its own IFA.
    # Not negotiable: WP keys a runtime cell by grid coords, and every mesh of
    # a tile resolves to the same key, so one-cell-per-(tile,mesh) collides and
    # the map keeps only the last. Measured: 2,164 of 27,613 cells reachable,
    # ~8% of the foliage rendering.
    by_tile: dict[tuple, list] = collections.defaultdict(list)
    for (tile, mesh), inst in ordered:
        by_tile[tile].append((mesh, inst))
    # Limit AFTER grouping — densest tiles first — so a capped run still
    # exercises real multi-mesh cells instead of one mesh per tile.
    if args.limit:
        keep = sorted(by_tile, key=lambda t: -sum(len(i) for _, i in by_tile[t]))[:args.limit]
        by_tile = {t: by_tile[t] for t in keep}
    print(f"  -> {len(by_tile):,} cell(s), one per tile "
          f"(avg {sum(len(v) for v in by_tile.values())/len(by_tile):.1f} mesh types each)")

    cell_render, cell_solid = place_cell_meshes(
        by_tile, cell_groups, lambda m: comp_settings(m)["collision"] != "NoCollision") if cell_groups else ({}, {})
    for tile in cell_render:
        by_tile.setdefault(tile, [])
    # MTMI_SMA_CELLS: each placed actor goes into the render cell of its tile. A tile with no land foliage gets a render
    # cell anyway, holding one EMPTY component (primary FISMC, 0 instances: what server builds ship) next to the actors.
    sma_by_tile: dict[tuple, list] = collections.defaultdict(list)
    sma_bounds: dict[tuple, list] = collections.defaultdict(list)
    if sma_rows:
        land = {}
        for t in sorted(by_tile):
            if any(not is_seabed_prop(m) for m, _ in by_tile[t]) or t in cell_render:
                land.setdefault(t[:2], t)
        for e in sma_rows:
            home = sma_home(tuple(int(float(e[k]) // GRID) for k in ("X", "Y", "Z")), land)
            if land.get(home[:2]) != home:
                key = f"smaonly#{len(land)}"
                mesh_paths[key] = e["asset_path"]
                mesh_collision[key] = "NoCollision"
                by_tile.setdefault(home, []).append((key, []))
                land[home[:2]] = home
            sma_by_tile[home].append(e)
            sma_bounds[home].append((float(e["X"]), float(e["Y"])))
        print(f"  placed meshes (MTMI_SMA_CELLS): {len(sma_rows):,} actor(s) -> {len(sma_by_tile):,} render cell(s), "
              f"{sum(1 for ms in by_tile.values() for m, _ in ms if m.startswith('smaonly#')):,} of them new")
    lamps_by_tile: dict[tuple, list] = collections.defaultdict(list)   # MTMI_LAMP_CELLS (clone_bp_actors): one home a square, as above
    if lamp_rows:
        land = {}
        for t in sorted(by_tile):
            if any(not is_seabed_prop(m) for m, _ in by_tile[t]) or t in cell_render:
                land.setdefault(t[:2], t)
        for r in lamp_rows:
            home = sma_home(tuple(int(float(r[k]) // GRID) for k in ("x", "y", "z")), land)
            if land.get(home[:2]) != home:
                key = f"smaonly#lamp{len(land)}"
                mesh_paths[key] = "/Game/PolygonGangWarfare/Meshes/Props/SM_Prop_Light_Pole_02"
                mesh_collision[key] = "NoCollision"
                by_tile.setdefault(home, []).append((key, []))
                land[home[:2]] = home
            lamps_by_tile[home].append(r)
            sma_bounds[home].append((float(r["x"]), float(r["y"])))
        print(f"  street lamps (MTMI_LAMP_CELLS): {len(lamp_rows):,} -> {len(lamps_by_tile):,} render cell(s)")
    if cell_groups:
        print(f"  cell meshes: {sum(map(len, cell_groups.values())):,} instance(s) -> "
              f"{sum(map(len, cell_render.values())):,} drawn component(s), "
              f"{sum(map(len, cell_solid.values())):,} hidden collision component(s)")

    scratch = WORK_DIR / "foliage_inst"
    scratch.mkdir(parents=True, exist_ok=True)
    pmap(Path.unlink, scratch.glob("*.jsonl"))

    def jsonl_bytes(inst: list, mesh: str = "", render: bool = True) -> bytes:
        # Cell registration, bounds and components are built from the full
        # instance set above; only what lands IN the cell is dropped here.
        # With the split, render components never collide, so collidable-only
        # empties all of them and keeps the collision cells.
        if NO_INSTANCES or (mesh in empty_meshes and not SPLIT_COLLISION) \
                or (render and SPLIT_COLLISION and COLLIDABLE_ONLY and not is_floor_tile(mesh)):
            # floor tiles keep their collision IN the render cells (is_floor_tile), so a server must keep them too
            inst = []
        line = ('{"X":%r,"Y":%r,"Z":%r,"Pitch":%r,"Yaw":%r,"Roll":%r,'
                '"ScaleX":%r,"ScaleY":%r,"ScaleZ":%r}' + os.linesep)        # linesep: the bytes a text-mode write gave
        return "".join([line % r for r in inst]).encode("utf-8")

    # Delta build (19 Nov 2026, user: "only the differences, not millions of things rebuilt every time -- and keep it
    # light"): a cell's content is a pure function of its registered template file, its job (meshes, settings) and its
    # instances, plus the injector. Each finished cell is HARD-LINKED into .foliage_cache/<cell>/<key>.* (same disk, no
    # second copy); a cell whose key is already there is linked back instead of rebuilt. MTMI_FOLIAGE_DELTA=0 rebuilds all.
    # The key is worked out from the bytes in hand, BEFORE anything is written: reading 66k fresh files back took 10
    # minutes (each open waits on the virus scanner). An unchanged cell writes no instance file and no template copy.
    delta = os.environ.get("MTMI_FOLIAGE_DELTA", "1") != "0"
    cache = Path(__file__).resolve().parent / ".foliage_cache"
    # the .dll too: the .exe is only the launcher, the same bytes whatever the code does (22 Nov 2026)
    inj_key = hashlib.sha1(Path(INJECTOR).read_bytes() + Path(INJECTOR).with_suffix(".dll").read_bytes()).hexdigest()[:12].encode()
    tpl_files = [(CELLS_DIR / f"{FOLIAGE_TEMPLATE}{ext}") for ext in (".umap", ".uexp")]
    tpl_files = [(f.suffix, f.read_bytes()) for f in tpl_files if f.is_file()]

    def seeded(name: str) -> list:
        """What registration leaves as <name>.umap/.uexp: the template with its own name swapped for this one."""
        return [(ext, b.replace(FOLIAGE_TEMPLATE.encode(), name.encode())) for ext, b in tpl_files]

    keys, hits, weight, writes = {}, set(), {}, []
    io_pool = ThreadPoolExecutor(workers())

    def make_job(name: str, tile: tuple, meshes: list, settings_for, render) -> dict:
        """One cell's make-foliage-cell job: first mesh primary, the rest as extra IFAs.
        render: bool, or mesh -> bool (the seabed cells mix render-only and colliding meshes)."""
        rf = render if callable(render) else (lambda _m: render)
        (mesh0, inst0), rest = meshes[0], meshes[1:]
        jl0 = scratch / f"{name}.jsonl"
        blobs = [(jl0, jsonl_bytes(inst0, mesh0, rf(mesh0)))]
        job = {
            "cell": str(gen_dir / f"{name}.umap"),
            "tx": str(tile[0]), "ty": str(tile[1]), "tz": str(tile[2]),
            "instances": str(jl0),
        }
        if mesh_paths.get(mesh0):
            job["mesh"] = mesh_paths[mesh0]
        job.update(settings_for(mesh0))
        extra = []
        for k, (mesh, inst) in enumerate(rest):
            jlk = scratch / f"{name}_{k + 1}.jsonl"
            blobs.append((jlk, jsonl_bytes(inst, mesh, rf(mesh))))
            ex = {"mesh": mesh_paths.get(mesh, ""), "instances": str(jlk)}
            ex.update(settings_for(mesh))
            extra.append(ex)
        if extra:
            job["extra"] = json.dumps(extra)
        cell = job["cell"]
        if delta:
            h = hashlib.sha1(inj_key)
            for _ext, b in seeded(name):
                h.update(b)
            h.update(json.dumps({k: v for k, v in job.items() if k not in ("cell", "instances", "extra")}, sort_keys=True).encode())
            h.update(blobs[0][1])
            for ex, (_path, b) in zip(extra, blobs[1:]):
                h.update(json.dumps({k: v for k, v in ex.items() if k != "instances"}, sort_keys=True).encode())
                h.update(b)
            keys[cell] = k_ = h.hexdigest()[:20]
            if all((cache / name / f"{k_}{ext}").is_file() for ext in (".umap", ".uexp")):
                hits.add(cell)
                return job
        weight[cell] = sum(len(b) for _path, b in blobs) + 20000
        for path, b in blobs:
            writes.append(io_pool.submit(path.write_bytes, b))
        while len(writes) > 2000:           # bounded: the instance data of a full build is 1.3 GB
            writes.pop(0).result()
        return job

    def add_sea_cell(sname, anchor, sea, side):
        level = SEABED_LEVELS[side]
        cx, cy = [(t + 0.5) * GRID for t in anchor[:2]] if side == 1 else [q * side * GRID for q in short_square(anchor)]
        sspec = cell_spec(sname, cx, cy, gen_dir, hier_level=level - 1, grid_levels_index=level)
        sspec["template-cell"] = FOLIAGE_TEMPLATE
        sx = [r[0] for _, inst in sea for r in inst]
        sy = [r[1] for _, inst in sea for r in inst]
        sspec["cb-min-x"] = f"{min(sx) - SEABED_PAD}"; sspec["cb-max-x"] = f"{max(sx) + SEABED_PAD}"
        sspec["cb-min-y"] = f"{min(sy) - SEABED_PAD}"; sspec["cb-max-y"] = f"{max(sy) + SEABED_PAD}"
        specs.append(sspec)
        # render=True for pass-through meshes, so a collidable-only (server) build empties them like render cells
        jobs.append(make_job(sname, anchor, sea, comp_settings, lambda m: comp_settings(m)["collision"] == "NoCollision"))
        sea_cells.append(sname)

    def add_coll_cell(tile, solid):
        cname = make_cell_name(f"folc|{tile}")
        cx, cy = (tile[0] + 0.5) * GRID, (tile[1] + 0.5) * GRID
        cspec = cell_spec(cname, cx, cy, gen_dir, hier_level=0, grid_levels_index=1)
        cspec["template-cell"] = FOLIAGE_TEMPLATE
        sx = [r[0] for _, inst in solid for r in inst]
        sy = [r[1] for _, inst in solid for r in inst]
        cspec["cb-min-x"] = f"{min(sx) - COLL_PAD}"; cspec["cb-max-x"] = f"{max(sx) + COLL_PAD}"
        cspec["cb-min-y"] = f"{min(sy) - COLL_PAD}"; cspec["cb-max-y"] = f"{max(sy) + COLL_PAD}"
        specs.append(cspec)
        jobs.append(make_job(cname, tile, solid, lambda m: {
            "collision": comp_settings(m)["collision"], "hidden": "1",
            "cull_start": "0", "cull_end": "0"}, False))
        coll_cells.append(cname)

    specs, jobs, coll_cells, sea_cells = [], [], [], []
    sea_merged: dict[tuple, dict] = {}
    for tile, meshes in by_tile.items():
        name = make_cell_name(f"fol|{tile}")
        cx, cy = (tile[0] + 0.5) * GRID, (tile[1] + 0.5) * GRID
        sea = [(m, i) for m, i in meshes if is_seabed_prop(m)]
        if sea:
            meshes = [(m, i) for m, i in meshes if not is_seabed_prop(m)]
            if SEABED_TILES == 1:
                add_sea_cell(make_cell_name(f"fols|{tile}"), tile, sea, 1)
            else:
                square = short_square(tile)       # no Z: one cell per grid square
                group = sea_merged.setdefault(square, {"anchor": tile, "by_mesh": collections.defaultdict(list)})
                for m, inst in sea:
                    group["by_mesh"][m].extend(inst)
        painted = meshes
        meshes = painted + cell_render.get(tile, [])
        if not meshes:
            continue
        # The game ships two streaming grids. MainGrid is 12800 cells with a
        # 25600 loading range -- 256 m, which is why foliage vanished the moment
        # you crossed a border. Landscape is 51200 cells with a 409600 range:
        # 4 km, and it is what the terrain itself already streams on. Foliage
        # belongs there. hier_level 1 makes extent 25600, so the grid
        # coordinate maths lands on Landscape's 51200 lattice.
        # Landscape grid, level 0: 51200 cells, half-extent 25600, and a
        # 409600 loading range that keeps every foliage cell resident for the
        # whole session. Nothing streams, so nothing pops -- which is the only
        # way to fix looking BACKWARD. World partition extends its streaming
        # shape along your velocity, loading generously ahead and dropping
        # aggressively behind, so a symmetric cull sits on top of a wildly
        # asymmetric residency and the distance you experience behind you is a
        # fraction of the number quoted.
        #
        # MainGrid's range cannot be raised to compensate: it is global, and at
        # 76800 it pulled in vanilla Jeju's 3758 building cells and ran out of
        # memory. Foliage needs its own streaming distance, which is exactly
        # what a separate grid is.
        #
        # Do NOT raise the LEVEL to get the same effect. Above level 0 a grid
        # square swallows many of our 25600 tiles -- 64 of them at level 4 --
        # so they share one square and one RuntimeCellData name, and the game
        # crashed on load.
        spec = cell_spec(name, cx, cy, gen_dir, hier_level=0, extent=25600)
        spec["grid"] = "Landscape"
        spec["template-cell"] = FOLIAGE_TEMPLATE
        # Real content bounds over EVERY mesh in the tile. The IFAs span a
        # 25600 tile but the runtime cell is 12800 wide, so the default
        # (cell-sized) bounds would cull the overhang at cell edges — exactly
        # the "missing patches" failure.
        allx = [r[0] for _, inst in meshes for r in inst] + [b[0] for b in sma_bounds.get(tile, ())]
        ally = [r[1] for _, inst in meshes for r in inst] + [b[1] for b in sma_bounds.get(tile, ())]
        # Streaming decides a cell is relevant from its BOUNDS. Report bounds
        # padded outward and the cell is pulled in before you reach it, which
        # is the cheap version of "load the neighbouring cells too" -- no extra
        # cells registered, each one just claims to start earlier. Trees then
        # finish streaming before they are close enough to notice appearing.
        # Costs resident memory: every cell stays loaded PAD further out.
        spec["cb-min-x"] = f"{min(allx) - CELL_PAD}"; spec["cb-max-x"] = f"{max(allx) + CELL_PAD}"
        spec["cb-min-y"] = f"{min(ally) - CELL_PAD}"; spec["cb-max-y"] = f"{max(ally) + CELL_PAD}"
        specs.append(spec)

        def render_settings(mesh):
            s = comp_settings(mesh)
            if SPLIT_COLLISION and not is_floor_tile(mesh):
                s["collision"] = "NoCollision"
            return s
        jobs.append(make_job(name, tile, meshes, render_settings, True))

        if SPLIT_COLLISION:
            solid = [(m, i) for m, i in painted if comp_settings(m)["collision"] != "NoCollision" and not is_floor_tile(m)]
            solid += cell_solid.pop(tile, [])
            if solid:
                add_coll_cell(tile, solid)

    # Squares where only moved meshes collide. Their cells exist whatever the profile, so client and server agree.
    for tile, solid in cell_solid.items():
        add_coll_cell(tile, solid)
    for square, group in sea_merged.items():
        add_sea_cell(make_cell_name(f"fols{SEABED_TILES}|{square}"), group["anchor"], list(group["by_mesh"].items()), SEABED_TILES)
    if sea_cells:
        print(f"  seabed props: {len(sea_cells):,} short-range cell(s) on MainGrid L{SEABED_LEVELS[SEABED_TILES]} (pad {SEABED_PAD:,.0f})")
    if SPLIT_COLLISION:
        print(f"  collision split: {len(coll_cells):,} hidden collision cell(s) on MainGrid L1, "
              f"render cells NoCollision")
    for w in writes:
        w.result()                          # a failed write fails the build
    io_pool.shutdown()
    todo = [j for j in jobs if j["cell"] not in hits]
    linked = [j for j in jobs if j["cell"] in hits]
    if delta:
        print(f"  delta: {len(linked):,} cell(s) unchanged (linked from cache), {len(todo):,} to build")
    # An unchanged cell needs no template copy; the first one always gets one, to check seeded() against the injector.
    for i, (spec, job) in enumerate(zip(specs, jobs)):
        if i and job["cell"] in hits:
            spec["seed-content"] = "0"
    print(f"  registering {len(specs):,} cell(s)...")
    if not register_cells_batch(args.main_in, args.main_out, specs, workers()):
        print("  cell registration FAILED", file=sys.stderr)
        return 1

    missing = [c for c, ok in zip((j["cell"] for j in todo), pmap(lambda j: Path(j["cell"]).is_file(), todo)) if not ok]
    if missing:
        print(f"  registration produced no file for {len(missing)} cell(s), "
              f"e.g. {missing[0]}", file=sys.stderr)
        return 1
    if jobs:
        first = Path(jobs[0]["cell"])
        if any(first.with_suffix(ext).read_bytes() != b for ext, b in seeded(first.stem)):
            print("  registration no longer seeds cells the way seeded() predicts: the delta cache keys would be wrong",
                  file=sys.stderr)
            return 1

    def link_back(j: dict) -> None:
        cell = Path(j["cell"]); src = cache / cell.stem / keys[j["cell"]]
        for ext in (".umap", ".uexp"):
            cell.with_suffix(ext).unlink(missing_ok=True)
            os.link(f"{src}{ext}", cell.with_suffix(ext))

    pmap(link_back, linked)
    if todo:
        # Several injector processes, not threads: UAssetAPI keeps static state (MainSerializer.lastType).
        n = min(workers(1.5), len(todo))
        parts, load = [[] for _ in range(n)], [0] * n
        for j in sorted(todo, key=lambda j: -weight[j["cell"]]):
            i = load.index(min(load))
            parts[i].append(j); load[i] += weight[j["cell"]]

        def emit(numbered: tuple) -> bool:
            i, part = numbered
            spec_path = WORK_DIR / f"foliage_cells_spec_{i}.json"
            spec_path.write_text(json.dumps(part), encoding="utf-8")
            r = subprocess.run([
                str(INJECTOR), "make-foliage-cell",
                "--spec", str(spec_path),
                "--mappings", str(MAPPINGS),
            ], capture_output=True, text=True)
            m = re.search(r"wrote (\d+) foliage cell", r.stdout)
            ok = r.returncode == 0 and m is not None and int(m.group(1)) == len(part)
            print(r.stdout.rstrip())
            if not ok:
                print(f"  injector {i + 1}/{n}: exit {r.returncode}, {len(part)} cell(s) asked\n{r.stderr.rstrip()}", file=sys.stderr)
            return ok

        print(f"  building {len(todo):,} cell(s) in {n} injector process(es)...")
        if not all(pmap(emit, enumerate(parts), n)):
            print("  foliage cell emission FAILED", file=sys.stderr)
            return 1

    def shipped_ok(j: dict) -> bool:
        cell = Path(j["cell"])
        return all(cell.with_suffix(ext).is_file() and cell.with_suffix(ext).stat().st_size for ext in (".umap", ".uexp"))

    lost = [j["cell"] for j, ok in zip(jobs, pmap(shipped_ok, jobs)) if not ok]
    if lost:
        print(f"  {len(lost)} foliage cell(s) are not in the output, e.g. {lost[0]}", file=sys.stderr)
        return 1
    if delta:
        def remember(j: dict) -> None:      # what was built; older keys of the same cell are dropped
            cell = Path(j["cell"]); d = cache / cell.stem; k = keys[j["cell"]]
            d.mkdir(parents=True, exist_ok=True)
            for old in d.iterdir():
                if not old.name.startswith(k): old.unlink()
            for ext in (".umap", ".uexp"):
                if cell.with_suffix(ext).is_file() and not (d / f"{k}{ext}").exists():
                    os.link(cell.with_suffix(ext), d / f"{k}{ext}")

        def forget(d: Path) -> None:        # a cell no longer shipped leaves the cache too
            for f in d.iterdir(): f.unlink()
            d.rmdir()

        pmap(remember, todo)
        live = {Path(j["cell"]).stem for j in jobs}
        pmap(forget, [d for d in (cache.iterdir() if cache.is_dir() else []) if d.name not in live and d.is_dir()])
    if sma_by_tile and not inject_sma(sma_by_tile, gen_dir):
        return 1
    if lamps_by_tile and not inject_lamps(lamps_by_tile, gen_dir):
        return 1
    print(f"  {len(jobs):,} foliage cell(s) in {gen_dir}")
    return 0


def inject_lamps(lamps_by_tile: dict, gen_dir: Path) -> bool:
    """clone-super-batch each tile's street lamps into its finished render cell; os.replace'd for the same reason as inject_sma."""
    jobs = []
    for tile, rows in sorted(lamps_by_tile.items()):
        name = make_cell_name(f"fol|{tile}")
        jobs.append({"dst-cell": str(gen_dir / f"{name}.umap"), "output": str(gen_dir / f"{name}_lamp.umap"), "spec": rows})
    n = min(workers(1.5), len(jobs))

    def run(i: int) -> str:
        part = jobs[i::n]
        spec = WORK_DIR / f"lamp_cells_{i}.json"
        spec.write_text(json.dumps(part), encoding="utf-8")
        r = subprocess.run([str(INJECTOR), "clone-super-batch", "--mappings", str(MAPPINGS), "--spec", str(spec)],
                           capture_output=True, text=True)
        if r.returncode or not all(Path(j["output"]).with_suffix(ext).is_file() for j in part for ext in (".umap", ".uexp")):
            return f"exit {r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"
        for j in part:
            for ext in (".umap", ".uexp"):
                os.replace(Path(j["output"]).with_suffix(ext), Path(j["dst-cell"]).with_suffix(ext))
        return ""

    fails = [m for m in pmap(run, range(n), n) if m]
    if fails:
        print(f"  street lamps FAILED: {fails[0]}", file=sys.stderr)
        return False
    print(f"  street lamps: {sum(map(len, lamps_by_tile.values())):,} cloned into {len(jobs):,} cell(s)")
    return True


def inject_sma(sma_by_tile: dict, gen_dir: Path) -> bool:
    """inject-static each tile's placed meshes into its built render cell. Written beside it, then os.replace'd over it:
    the cell may be a hard link into .foliage_cache, which must keep the foliage-only bytes its delta key stands for."""
    work = WORK_DIR / "sma_cells"
    work.mkdir(parents=True, exist_ok=True)

    def one(item) -> str:
        tile, rows = item
        name = make_cell_name(f"fol|{tile}")
        cell = gen_dir / f"{name}.umap"
        d = work / name
        d.mkdir(exist_ok=True)
        for f in d.glob("*"):
            f.unlink()
        (d / "sma_00000.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (d / "cfg.json").write_text(json.dumps({"static_meshes": {"_imported_shards": {"dir": str(d), "prefix": "sma"}}}),
                                    encoding="utf-8")
        tmp = gen_dir / f"{name}_sma.umap"           # same drive as the cell: os.replace cannot cross drives
        r = subprocess.run([str(INJECTOR), "inject-static", "--main", str(cell), "--output", str(tmp),
                            "--config", str(d / "cfg.json"), "--mappings", str(MAPPINGS)], capture_output=True, text=True)
        if r.returncode or f"meshes={len(rows)} " not in r.stdout:
            for ext in (".umap", ".uexp"):
                tmp.with_suffix(ext).unlink(missing_ok=True)
            return f"{name}: exit {r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"
        for ext in (".umap", ".uexp"):
            os.replace(tmp.with_suffix(ext), cell.with_suffix(ext))
        return ""

    fails = [m for m in pmap(one, sorted(sma_by_tile.items())) if m]
    if fails:
        print(f"  placed meshes: {len(fails)} cell(s) failed, e.g. {fails[0]}", file=sys.stderr)
        return False
    print(f"  placed meshes: {sum(map(len, sma_by_tile.values())):,} actor(s) injected into {len(sma_by_tile):,} cell(s)")
    return True


if __name__ == "__main__":
    sys.exit(main())
