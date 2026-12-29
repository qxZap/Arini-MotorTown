#!/usr/bin/env python3
"""
import_meshes.py - Imports static meshes from static_meshes.json into
map_work_changes.json["static_meshes"]["imported"], applying offsets.
Skips SM_SkySphere. Copies missing assets into the mod pak directory.

Usage:
    python import_meshes.py
"""

import json
import collections
import hashlib
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from mesh_shards import ShardWriter, iter_entries, has_shards, split_json_file

# ---------------------------------------------------------------------------
# Paths — pulled from env (see mt_paths.py and build.bat)
# ---------------------------------------------------------------------------
# MARKERS: place a mesh in the editor, name it, get an actor.
#
# The name is the whole interface. Everything else -- position, height,
# rotation -- comes from where you put the mesh, so nothing has to be typed
# into a config and nothing can drift out of sync with the scene.
#
#     BusStop_<Name>      a working bus stop, displayed as "<Name>"
#     Home_<Name>         a POI people live at        (POI_House_C)
#     Work_<Name>         a POI people work at        (POI_Office_C)
#     Zone_<Key>_<NN>     one CORNER of zone <Key>'s polygon, in order NN
#
# Underscores in <Name> become spaces, so Home_Old_Harbour reads "Old Harbour".
#
# THE MESH ITSELF is still placed for BusStop/Home/Work -- the shelter, the
# house, the office is the thing you see. Zone corners are survey markers, not
# scenery, so their mesh is consumed and never shipped: put a cone or a cube
# down, name it, and it will not appear in game.
#
# A zone needs at least three corners. Order comes from the trailing number
# (Zone_Arini_01, Zone_Arini_02, ...), which is also the winding order of the
# polygon, so walk the boundary in one direction rather than dotting corners
# about at random. The volume the game tests against is derived from the
# corners' bounding box, so the polygon is the only thing to author.
MARKER_PREFIXES = {
    "BusStop_": "busstop",
    "Home_":    "home",
    "Work_":    "work",
    "WorkShop_":  "shop",        # 2 Dec 2026: a commercial workplace (POI_Commerical_C, sic)
    "WorkPlant_": "industry",    # an industrial workplace (POI_Industry_C)
    "Zone_":    "zone",
}
# Roles whose mesh is a marker only and must not reach the world.
MARKER_ONLY_ROLES = {"zone", "busstop"}

# A FOLDER can name the zone instead, which keeps one zone's pieces together
# in the content browser rather than spread through a flat list:
#
#     .../Zones/Arini/Border_01      corner 1 of Arini
#     .../Zones/Arini/Home_Fisher_Row
#     .../Zones/Arini/BusStop_Old_Harbour
#
# The folder under Zones/ IS the zone key, so a border needs only its number
# and nothing repeats the zone's name. Everything else keeps its own prefix --
# the folder just says which zone it belongs to.
ZONES_FOLDER = "Zones"
BORDER_PREFIX = "Border_"


def zone_folder(asset_path: str) -> str | None:
    """Zone key from a .../Zones/<Key>/... path, or None."""
    parts = asset_path.rsplit(".", 1)[0].split("/")
    for i, seg in enumerate(parts[:-1]):
        if seg == ZONES_FOLDER and i + 1 < len(parts) - 1:
            return parts[i + 1].replace("_", " ").strip() or None
    return None


def marker_role(asset_path: str, actor_label: str = ""):
    """(role, label, order) for a marker mesh, or None if it is ordinary.

    Takes a full asset path ("/Game/.../BusStop_Old_Harbour.BusStop_Old_
    Harbour") because that is what the shard entries carry -- the object name
    is the part after the last DOT, not the last slash.

    The OUTLINER LABEL wins when it names a role. Naming the mesh means
    duplicating an asset per stop; renaming the actor is one click, and 25
    buses dropped in as plain SM_Veh_Bus_01 named nothing at all because the
    asset path never sees an outliner rename. Falls back to the asset name so
    meshes that ARE named BusStop_* keep working.
    """
    if actor_label:
        hit = _role_from_name(actor_label, asset_path)
        if hit:
            return hit
    return _role_from_name(asset_path.rsplit("/", 1)[-1].rsplit(".", 1)[-1],
                           asset_path)


def _role_from_name(obj: str, asset_path: str):

    def _order_of(rest: str):
        # Trailing _<digits> is winding order, not part of the name.
        head, sep, tail = rest.rpartition("_")
        return (head, int(tail)) if sep and tail.isdigit() else (rest, None)

    # Border_NN inside a Zones/<Key>/ folder: the folder supplies the key.
    if obj.startswith(BORDER_PREFIX):
        zone = zone_folder(asset_path)
        if zone:
            _, order = _order_of(obj[len(BORDER_PREFIX):])
            if order is None and obj[len(BORDER_PREFIX):].isdigit():
                order = int(obj[len(BORDER_PREFIX):])
            return "zone", zone, order
        return None          # a Border_ outside any zone folder names nothing

    for prefix, role in MARKER_PREFIXES.items():
        if not obj.startswith(prefix):
            continue
        rest = obj[len(prefix):]
        order = None
        if role == "zone":
            rest, order = _order_of(rest)
        # Underscores AND camelCase both become spaces, so EarlyBridge reads
        # "Early Bridge" without having to be typed Early_Bridge. Runs of
        # capitals are left alone -- "BPStation" is not "B P Station".
        label = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", rest.replace("_", " ")).strip()
        label = re.sub(r"\s+", " ", label)
        if not label:
            # A bare "Home_" is fine. The label is only READ for a bus stop,
            # where it becomes the station name, and for a zone, where it is
            # the key -- a home or a workplace never displays it, so demanding
            # one turned "the name does not matter" into a silent no-op that
            # dropped 149 houses on the floor.
            if role in ("home", "work"):
                return role, role.capitalize(), order
            return None
        return role, label, order
    return None




def zone_fill_boxes(pts, bands: int = 12):
    """Cover a polygon with axis-aligned boxes that tile without overlapping.

    THE CONSTRAINT: the map draws a volume's axis-aligned BOUNDING BOX, not its
    geometry. Proven by tracing the border with rotated boxes -- a turned strip's
    AABB is nearly as wide as it is long, and twelve of them rendered as twelve
    huge overlapping squares across half the map.

    That rules out anything per-EDGE. A box covering a diagonal edge has the
    same enormous bounding box whether or not it is rotated, so "a square on
    each border segment" and "a rotated strip on each border segment" are the
    same picture.

    What is left is horizontal bands. Each is already axis-aligned, so it draws
    as itself; they meet edge to edge without overlapping, so there are no
    doubled translucencies and no gaps; and their left and right ends follow the
    real outline, so the silhouette steps along the border instead of squaring
    it off. Bands are UNIFORM in height rather than cut at each corner's Y --
    corner-cut bands produced slivers a few metres tall next to bands a
    kilometre tall, which is what made the first attempt look like debris.

    Returns (cx, cy, width, height) per box.
    """
    ys = [q[1] for q in pts]
    y0, y1 = min(ys), max(ys)
    if y1 <= y0 or bands < 1:
        return []
    step = (y1 - y0) / bands
    n = len(pts)
    out = []
    for b in range(bands):
        by0, by1 = y0 + b * step, y0 + (b + 1) * step
        mid = (by0 + by1) / 2.0
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, cy_ = pts[(i + 1) % n]
            if (ay > mid) == (cy_ > mid):
                continue
            xs.append(ax + (mid - ay) * (bx - ax) / (cy_ - ay))
        xs.sort()
        for xa, xb in zip(xs[0::2], xs[1::2]):
            if xb > xa:
                out.append(((xa + xb) / 2.0, mid, xb - xa, by1 - by0))
    return out


def bus_stop_label(asset_path: str) -> str | None:
    """Station name for a BusStop_* mesh, or None if it is not one."""
    r = marker_role(asset_path)
    return r[1] if r and r[0] == "busstop" else None

from mt_paths import (GAME_CONTENT as _GAME_CONTENT, COOKED_CONTENT as _COOKED,
                      MOD_CONTENT_ROOT as _MOD_CONTENT_ROOT,
                      remap_asset_path as _remap_asset_path)
GAME_CONTENT = str(_GAME_CONTENT)
# COOKED_CONTENT is the UE editor's cooked output for THIS mod's Unreal
# project (where editor-cooked .uasset/.ubulk files land before they're
# copied into the mod tree). Optional — only needed when authoring meshes
# in-editor. Resolved by mt_paths (process env OR .env), so a standalone
# `python import_meshes.py` honors .env just like the full build does.
COOKED_CONTENT = str(_COOKED) if _COOKED else ""
MOD_CONTENT = str(_MOD_CONTENT_ROOT)

# ---------------------------------------------------------------------------
# Vanilla-asset detection. An asset that already ships in the base game must
# NOT be re-copied into the mod pak — doing so bloats the pak with redundant
# copies of vanilla meshes/materials (e.g. the container ship) and can even
# shadow the real game asset. The extracted vanilla_extract/ folder is sparse
# (bootstrap only pulls a few bundles), so checking it alone gives false
# negatives. The authority is the real game pak: list it once with the
# vendored repak + AES key and treat every Content path in it as vanilla.
# ---------------------------------------------------------------------------
from mt_paths import REPAK as _REPAK, GAME_PAKDIR as _GAME_PAKDIR, MT_AES_KEY as _MT_AES_KEY

_VANILLA_PAK_SET = None  # frozenset of Content-relative paths (no extension)


def _vanilla_pak_assets():
    """Content-relative asset paths (no extension) present in the base game
    pak. Cached for the run. Empty set if repak/pak unavailable (falls back
    to the vanilla_extract filesystem check only)."""
    global _VANILLA_PAK_SET
    if _VANILLA_PAK_SET is not None:
        return _VANILLA_PAK_SET

    pak = None
    for name in ("MotorTown-Windows.pak", "MotorTown.pak"):
        cand = os.path.join(str(_GAME_PAKDIR), name)
        if os.path.exists(cand):
            pak = cand
            break
    if not pak or not os.path.exists(str(_REPAK)):
        print("  vanilla-pak check unavailable (repak or game pak missing) — "
              "only vanilla_extract/ is used to detect shipped assets")
        _VANILLA_PAK_SET = frozenset()
        return _VANILLA_PAK_SET

    marker = "MotorTown/Content/"
    drop_ext = (".uasset", ".umap", ".uexp", ".ubulk")
    s = set()
    try:
        out = subprocess.run(
            [str(_REPAK), "--aes-key", _MT_AES_KEY, "list", pak],
            capture_output=True, text=True, timeout=600,
        )
        for line in out.stdout.splitlines():
            line = line.strip().replace("\\", "/")
            i = line.find(marker)
            if i == -1:
                continue
            rel = line[i + len(marker):]
            for ext in drop_ext:
                if rel.endswith(ext):
                    rel = rel[:-len(ext)]
                    break
            if rel:
                s.add(rel)
    except Exception as e:
        print(f"  warning: could not list game pak ({e}) — vanilla-pak skip disabled")
    _VANILLA_PAK_SET = frozenset(s)
    print(f"  vanilla game pak: {len(_VANILLA_PAK_SET)} assets (these won't be re-shipped)")
    return _VANILLA_PAK_SET


def _is_vanilla(relative_path):
    """True if the asset already ships in the base game (extracted folder OR
    the game pak) and therefore must not be copied into the mod."""
    if os.path.exists(os.path.join(GAME_CONTENT, relative_path + ".uasset")):
        return True
    return relative_path in _vanilla_pak_assets()

# ---------------------------------------------------------------------------
# Offsets applied to every imported mesh/actor. Your custom build is
# authored in one spot in the editor and shifted into a chosen region of
# Jeju. Configure per-map in .env (MTMI_OFFSET_X/Y/Z and ..._PITCH/ROLL/
# YAW); mt_paths supplies the defaults below for the current "new map".
# ---------------------------------------------------------------------------
from mt_paths import (
    IMPORT_OFFSET_X as OFFSET_X,
    IMPORT_OFFSET_Y as OFFSET_Y,
    IMPORT_OFFSET_Z as OFFSET_Z,
    IMPORT_OFFSET_PITCH as OFFSET_PITCH,
    IMPORT_OFFSET_ROLL as OFFSET_ROLL,
    IMPORT_OFFSET_YAW as OFFSET_YAW,
)

# Which group inside map_work_changes.json["static_meshes"] to write to
TARGET_GROUP = "imported"

# 22 Nov 2026 perf pass, both opt-in; inject_foliage_cells.py instances whatever they divert (cellmesh_* shards).
# MTMI_ROCKS_IN_CELLS=1: the MTMI_FOLIAGE_AS_ACTORS set (rocks) stops being one always-loaded actor per instance.
# MTMI_PLACED_SIZE_TIERS=1: allowlisted small placed props follow, drawn to 400 m / 1 km / 2 km by world radius.
ROCKS_IN_CELLS = os.environ.get("MTMI_ROCKS_IN_CELLS", "") == "1"
_MD = pathlib.Path(__file__).resolve().parent / "dc_work" / "metropolis" / "stage" / "mangalia_draw.json"
_MANGALIA_DRAW = (json.loads(_MD.read_text(encoding="utf-8"))["ld"]
                  if os.environ.get("MTMI_MANGALIA_DRAW", "1") != "0" and _MD.exists() else {})
SIZE_TIERS = os.environ.get("MTMI_PLACED_SIZE_TIERS", "") == "1"
TIER_CULL = ((400, 40000), (1500, 100000), (4000, 200000))       # radius below this (cm) -> cull end
CELL_PROPS = pathlib.Path(__file__).resolve().parent / "dc_work" / "perf_next" / "cell_props.json"


def placed_cull(entry: dict, radii: dict) -> int | None:
    """Cull end of a placed mesh that may move into a cell; None = it stays always loaded."""
    radius = radii.get(entry["asset_path"].split(".")[0])
    if radius is None:
        return None
    r = radius * max(abs(entry["ScaleX"]), abs(entry["ScaleY"]), abs(entry["ScaleZ"]))
    return next((end for limit, end in TIER_CULL if r < limit), None)

# MTMI_SMA_CELLS=1 (24 Dec 2026, RAM pass): placed StaticMeshActors that are only seen up close leave the always-loaded
# persistent level for the foliage render cell of their 256 m tile (Landscape grid, resident to the Landscape range,
# >= 1.5 km on every quality). They stay real StaticMeshActors (inject-static into that cell, inject_foliage_cells.py),
# so materials, per-object window variation, LDMaxDrawDistance and collision are exactly as before. What stays
# persistent: markers and the harbour (below), MotorTownRoad actors (never meshes here), anything drawn at any
# distance (draw_distance 0: racetracks, far forest, city proxy), LD draw over SMA_DRAW_MAX, MTMI_SMA_KEEP paths, and
# tall/wide meshes without an LD draw (seen from far) unless MTMI_SMA_GROUND says they are flat ground/road/quay.
# Needs the foliage stage: off when the layer ships no foliage (server) -- build.bat also clears it for
# --skip-foliage-cells. AGENTS.md "Placed meshes into cells".
SMA_CELLS = os.environ.get("MTMI_SMA_CELLS", "") == "1" and os.environ.get("MTMI_NO_FOLIAGE", "") != "1"
SMA_KEEP = tuple(s.strip().lower() for s in os.environ.get(
    "MTMI_SMA_KEEP", "/metropolis/terrain,/racetrack/,/farforest/,/cityproxy/,/dc/meshes/landscape/,/env/ground/").split(",") if s.strip())
SMA_GROUND = tuple(s.strip().lower() for s in os.environ.get(
    "MTMI_SMA_GROUND", "road,ground,path,bridge,pontoon,portedge,pier,quay,dock,ramp,pavement,sidewalk").split(",") if s.strip())
SMA_FAR_HEIGHT = float(os.environ.get("MTMI_SMA_FAR_HEIGHT", "3000"))     # cm of world height: taller is seen from far
SMA_FAR_RADIUS = float(os.environ.get("MTMI_SMA_FAR_RADIUS", "10000"))    # cm of world bounds radius: wider likewise
SMA_MAX_RADIUS = 51200.0      # a cell is picked by pivot: bigger than one Landscape square could stand outside its reach
SMA_DRAW_MAX = float(os.environ.get("MTMI_SMA_DRAW_MAX", "300000"))       # LD draw beyond this outlives the cell


def sma_cell_reason(entry: dict, extent) -> str:
    """'cell' if this placed mesh may live in a streaming cell, else why it stays persistent.
    extent = the mesh's (x, y, z) bounds half-size in cm, or None when unknown."""
    path = entry["asset_path"].lower()
    if entry.get("draw_distance") == 0:
        return "keep:draw-any-distance"
    if any(s in path for s in SMA_KEEP):
        return "keep:path"
    ld = float(entry.get("ld_draw_distance") or 0)
    if ld > SMA_DRAW_MAX:
        return "keep:ld-far"
    if extent is None:
        return "keep:no-bounds"
    sx, sy, sz = (abs(float(entry.get(k, 1.0))) for k in ("ScaleX", "ScaleY", "ScaleZ"))
    radius = math.sqrt((extent[0] * sx) ** 2 + (extent[1] * sy) ** 2 + (extent[2] * sz) ** 2)
    if radius >= SMA_MAX_RADIUS:
        return "keep:huge"
    if ld == 0 and not any(s in path.rsplit("/", 1)[-1] for s in SMA_GROUND) and (
            2 * extent[2] * sz >= SMA_FAR_HEIGHT or radius >= SMA_FAR_RADIUS):
        return "keep:seen-from-far"
    return "cell"


def mesh_extents(asset_paths) -> dict:
    """package path -> (x, y, z) half-size of the cooked mesh's bounds, for every one MTBPInjector can find on disk."""
    from mt_paths import MOD_CONTENT_ROOT, GAME_CONTENT, MAPPINGS
    roots = [str(MOD_CONTENT_ROOT), str(GAME_CONTENT)] + ([os.environ["MT_FMODEL_EXPORT"]] if os.environ.get("MT_FMODEL_EXPORT") else [])
    files = {}
    for p in asset_paths:
        rel = game_path_to_disk(p)
        for root in roots if rel else ():
            f = os.path.join(root, rel.replace("/", os.sep) + ".uasset")
            if os.path.isfile(f):
                files[os.path.normcase(os.path.abspath(f))] = p.split(".")[0]
                break
    if not files:
        return {}
    lst = os.path.join(tempfile.gettempdir(), f"mtmi_sma_bounds_{os.getpid()}.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        fh.write("\n".join(files))
    inj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
    r = subprocess.run([inj, "dump-mesh-bounds", "--mappings", str(MAPPINGS), "--list", lst, "--xyz"], capture_output=True, text=True)
    os.remove(lst)
    out = {}
    for line in r.stdout.splitlines():
        m = re.match(r"(.+?)\t.*\sextent ([-\d.]+),([-\d.]+),([-\d.]+)\s*$", line)
        key = m and files.get(os.path.normcase(os.path.abspath(m.group(1))))
        if key:
            out[key] = tuple(float(v) for v in m.groups()[1:])
    return out

from bp_registry import REGISTRY as _BP_REGISTRY, asset_keys as _bp_asset_keys

# Meshes intentionally excluded (never placed as static meshes or BP actors).
# Scaffolding that belongs to the EDITOR scene, not to the game: the sky
# sphere, and the sea plane the island floats in. Both are there so the level
# looks like a world to work in and so map.py has something to photograph --
# the sea plane in particular is what the capture paints magenta and keys out,
# and shipping it put a flat purple sheet across the water in game.
#
# Excluded here rather than fixed in the editor on purpose. The mesh is
# legitimately part of the scene and should stay in it; what is wrong is
# exporting it, so the build is where it gets dropped.
#
# NOTHING ELSE GETS DROPPED. The harbour's vessels used to be listed here on
# the theory that a boat-shaped prop invites you to board it. That was not a
# call this build gets to make: the user placed them, so they ship. Both keys
# below break the RENDER rather than merely reading oddly, which is the only
# bar for being in this set.
SKIP_KEYS = {
    "SM_SkySphere", "SM_Env_Unreal_Water_DC",
    # 25 Dec 2026: Explorer is self-contained (ExploreLab_P + mt_plugin_Explore.dll, which spawns its merchant); the
    # BTExplorerShop_Agigea marker in Mangalia_Port must not ship as the island's merchant nor as a placeholder mesh
    "ExplorerShop",
}

# Takeaway homes shipped: Takeaway_Home_001 .. this number (27 Dec 2026). 0 = none, 2 = the test pair, 999 = all. Whether 66
# more delivery points weigh on the world map (crash 806FB3C3287F) is unproven, hence the pair first.
HOMES = int(os.environ.get("MTMI_HOMES", "2"))

# Placeholder asset_keys (from bp_registry) become blueprint_actors entries
# instead of static meshes. Registry keys are the single source of truth.
BP_CLASS_FROM_KEY = {
    key: {"blueprint_path": entry["bp_path"], "blueprint_class": entry["bp_class"]}
    for key, entry in _BP_REGISTRY.items()
}
PARKING_KEYS = _bp_asset_keys()

SRC = "static_meshes.json"
DST = "map_work_changes.json"


def game_path_to_disk(asset_path):
    """
    Convert a UE game path to a relative disk path under Content/.
    e.g. "/Game/Models/Foo/Bar" -> "Models/Foo/Bar"
         "/Engine/Foo/Bar"      -> None (engine asset, skip)
    """
    # Strip .ExportName suffix if present
    dot = asset_path.rfind("/")
    dot_pos = asset_path.find(".", dot)
    if dot_pos != -1:
        asset_path = asset_path[:dot_pos]

    # /Game/ maps to MotorTown/Content/ on disk
    if asset_path.startswith("/Game/"):
        return asset_path[len("/Game/"):]
    return None


_VEHICLE_PATH_CACHE = {}
_BT_ROWS = None


def _boatertown_row(veh_key):
    """25 Dec 2026: Boater Town's own vehicle rows (the race cars, the Biceps, the Paddock Hauler, the rescue cage) live in
    BoaterTown_P staging's Vehicles_BoaterTown, which ships INSIDE the island's own pak -- and the installed-table lookup
    excludes our own output pak, so those dealer placeholders were all skipped ("not found in game content"). The staged
    table answers; its row only counts when the row's blueprint is staged too (else the spawner would reference nothing)."""
    global _BT_ROWS
    if _BT_ROWS is None:
        _BT_ROWS = {}
        here = pathlib.Path(__file__).resolve().parent
        stage = here / "BoaterTown_P" / "MotorTown" / "Content"
        table = stage / "DataAsset" / "Vehicles" / "Vehicles_BoaterTown.uasset"
        try:
            from mt_paths import MAPPINGS
            from unlock_vehicles import INJECTOR
            if table.is_file() and INJECTOR.is_file():
                r = subprocess.run([str(INJECTOR), "dump-table", "--uasset", str(table), "--mappings", str(MAPPINGS),
                                    "--fields", "VehicleClass"], capture_output=True, text=True)
                for line in r.stdout.splitlines():
                    q = line.split("\t")
                    if len(q) == 2 and q[1].strip().startswith("/Game/") and \
                            (stage / (q[1].strip()[len("/Game/"):] + ".uasset")).is_file():
                        _BT_ROWS[q[0].strip()] = q[1].strip()
        except Exception as e:
            print(f"  spawner: Boater Town staged table unreadable ({e})", file=sys.stderr)
    path = _BT_ROWS.get(veh_key)
    if path:
        print(f"  spawner: '{veh_key}' is a Boater Town row (staged Vehicles_BoaterTown) -> {path}")
    return path


def resolve_vehicle_path_by_key(veh_key):
    """Find a vehicle BP's /Game path from a Spawn_/Dealership_ placeholder key.

    The key is a DataTable ROW name — what the game itself calls the
    vehicle, and what the roster lists. The row's VehicleClass field names
    the actor to place, so that is the authority and it is asked first:
    a row's asset is often named differently (`Police_01` is
    `/Game/Cars/Models/Police/Police`, `Nuke_Police` is `.../Nuke/NukePolice`,
    `Trailer_30ft_Log_01` is `.../Trailer_9m_Flat_01/Trailer_9m_Log_01`), and
    guessing from the name silently places a spawner that references nothing.

    Tables are read mod-aware, so a vehicle any installed mod adds resolves
    with no code change here.

    A filename scan of the extracted content is the fallback, for an asset
    that ships without a table row at all.

    Returns None if neither finds it (caller skips placing that spawner)."""
    if veh_key in _VEHICLE_PATH_CACHE:
        return _VEHICLE_PATH_CACHE[veh_key]
    path = None
    # Vehicles this mod DECLARES come first. Their row only exists in the mod
    # tree, which the installed-pak lookup below cannot see until the pak has
    # shipped -- so on a first build the spawner would resolve nothing and the
    # placeholder would be silently dropped. vehicles.json knows the answer
    # without needing the table.
    try:
        import json as _j
        from build_vehicles import same_length_name
        _cfg = _j.loads(pathlib.Path("vehicles.json").read_text(encoding="utf-8"))             if pathlib.Path("vehicles.json").exists() else {}
        for _v in (_cfg.get("vehicles") or []):
            if _v.get("new_id") != veh_key:
                continue
            # skip=true: the vehicle is not built, so its placeholder must not
            # become a spawner either -- it would reference a class that never
            # ships. Return outright rather than falling through: the table
            # lookup below reads INSTALLED paks, and a previous build of ours
            # still carries the row, so it would happily resolve the vehicle
            # we just decided not to ship.
            if _v.get("skip"):
                print(f"  spawner: '{veh_key}' is skip=true in vehicles.json "
                      f"-- placeholder dropped")
                _VEHICLE_PATH_CACHE[veh_key] = None
                return None
            from unlock_vehicles import vehicle_class_by_row as _byrow
            _base = _byrow().get(_v.get("base", ""))
            if _base:
                _short = _base[_base.rfind("/") + 1:]
                path = _base[:_base.rfind("/") + 1] + same_length_name(veh_key, _short)
                print(f"  spawner: '{veh_key}' is mod-declared -> {path}")
            break
    except Exception as _e:
        print(f"  spawner: vehicles.json lookup skipped ({_e})", file=sys.stderr)
    try:
        if path:
            raise StopIteration
        from unlock_vehicles import vehicle_class_by_row
        path = vehicle_class_by_row().get(veh_key)
    except StopIteration:
        pass
    except Exception as e:
        print(f"  spawner: vehicle-table lookup unavailable ({e}) — "
              f"falling back to a filename scan", file=sys.stderr)
    if not path:
        path = _boatertown_row(veh_key)
    if not path:
        from mt_paths import GAME_CONTENT
        for base in (GAME_CONTENT / "Cars", GAME_CONTENT):
            if not base.is_dir():
                continue
            matches = list(base.rglob(f"{veh_key}.uasset"))
            if matches:
                rel = matches[0].relative_to(GAME_CONTENT).with_suffix("")
                path = "/Game/" + str(rel).replace("\\", "/")
                print(f"  spawner: '{veh_key}' has no vehicle-table row — "
                      f"matched an asset by name instead ({path})")
                break
    _VEHICLE_PATH_CACHE[veh_key] = path
    return path


# Matches /Game package references stored in a cooked .uasset's import/name
# table (UE asset names are restricted to [A-Za-z0-9_], paths use '/').
_GAME_REF_RE = re.compile(rb"/Game/[A-Za-z0-9_/]+")

# Run-wide dedup + counter for dependency assets pulled from cooked output.
_DEP_VISITED = set()
_DEP_COPIED = []


def _extract_game_refs(uasset_path):
    """Return the set of /Game package paths (as Content-relative disk paths,
    no extension) referenced by a cooked .uasset header. Used to follow a
    mesh's material/texture/function dependencies."""
    refs = set()
    try:
        with open(uasset_path, "rb") as f:
            data = f.read()
    except Exception:
        return refs
    for m in _GAME_REF_RE.findall(data):
        p = m.decode("ascii", "ignore")[len("/Game/"):]
        if p:
            refs.add(p)
    return refs


# Copy accounting for the run, so a recook reports what actually moved.
_COPY_STATS = {"updated": 0, "same": 0}


def _sha(path, _buf=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(_buf):
            h.update(chunk)
    return h.digest()


def _copy_if_changed(src, dst):
    """Copy src->dst only when the CONTENT differs. Returns True if written.

    A recook rewrites every cooked file, so mtime always changes while most
    assets are byte-identical — copying blindly churns hundreds of MB through
    the mod tree and dirties them all in git for nothing. Size is checked
    first so the hash only runs on same-size candidates.
    """
    try:
        if os.path.exists(dst):
            s, d = os.stat(src), os.stat(dst)
            # copy2 keeps mtime, so same size + same mtime = the file we copied last run; hashing 2,500 pairs cost ~18 s
            if s.st_size == d.st_size and (s.st_mtime_ns == d.st_mtime_ns or _sha(src) == _sha(dst)):
                _COPY_STATS["same"] += 1
                return False
        shutil.copy2(src, dst)
        _COPY_STATS["updated"] += 1
        return True
    except Exception:
        return False


def _copy_one(relative_path, script_dir):
    """Copy a single asset's .uasset/.uexp/.ubulk from cooked output into the
    mod tree. Returns True if the .uasset was copied."""
    mod_target = os.path.join(script_dir, MOD_CONTENT, relative_path)
    os.makedirs(os.path.dirname(mod_target), exist_ok=True)
    did = False
    for ext in (".uasset", ".uexp", ".ubulk"):
        src = os.path.join(COOKED_CONTENT, relative_path + ext)
        if os.path.exists(src):
            if _copy_if_changed(src, mod_target + ext) and ext == ".uasset":
                did = True
    return did


def copy_cooked_dependencies(relative_path, script_dir):
    """Follow a cooked asset's /Game references and copy any that are missing
    from the game files but present in cooked output (custom materials, the
    textures/shaders and material functions they reference, etc.), recursively.
    Vanilla deps already in the game files are left alone."""
    if not COOKED_CONTENT:
        return
    stack = [relative_path]
    while stack:
        cur = stack.pop()
        cooked_uasset = os.path.join(COOKED_CONTENT, cur + ".uasset")
        for ref in _extract_game_refs(cooked_uasset):
            if ref in _DEP_VISITED or ref == relative_path:
                continue
            _DEP_VISITED.add(ref)
            # Already shipped in the base game (extracted folder OR game pak)
            # -> nothing to do; don't bloat the mod with a vanilla copy.
            if _is_vanilla(ref):
                continue
            # Only pull custom assets that exist in cooked output (skips
            # /Game refs that resolve to engine/other non-cooked content).
            if not os.path.exists(os.path.join(COOKED_CONTENT, ref + ".uasset")):
                continue
            if _copy_one(ref, script_dir):
                _DEP_COPIED.append(ref)
                stack.append(ref)   # recurse into this dep's own references


def copy_asset_to_mod(relative_path, script_dir):
    """
    If the asset doesn't exist in extracted game files, copy it from
    cooked content (or game content) into the mod pak directory.
    Copies .uasset, .uexp, .ubulk — skips silently if any don't exist.

    Returns a status so main() can summarize:
      'in_game' — already in vanilla content, nothing to do
      'copied'  — copied from cooked output
      'unset'   — not in game and MTMI_COOKED_CONTENT not configured
      'missing' — not in game and not found in cooked output
    A custom mesh that returns 'unset'/'missing' will NOT be in the pak and
    its StaticMeshActor will reference a null mesh in game (access-violation
    crash when that area streams in), so these are tracked and surfaced.
    """
    mod_target = os.path.join(script_dir, MOD_CONTENT, relative_path)

    # Already in the base game (extracted folder OR the real game pak)?
    # Then never ship a copy — the game already has it. This is what keeps
    # vanilla meshes/materials (e.g. the container ship) out of the mod pak.
    if _is_vanilla(relative_path):
        return "in_game"

    # Asset isn't in extracted vanilla content — try the user's editor
    # cooked output. Only relevant when authoring meshes in UE; vanilla-
    # only mods never hit this path.
    if not COOKED_CONTENT:
        return "unset"
    cooked_file = os.path.join(COOKED_CONTENT, relative_path + ".uasset")
    if not os.path.exists(cooked_file):
        print(f"  missing from game AND cooked: {relative_path}")
        return "missing"

    # Default: always re-copy from cooked output, because cooked content can
    # change at any time and a stale mod copy would silently ship the old
    # mesh. --skip-cache-mesh (MTMI_SKIP_CACHE_MESH=1) opts into reusing an
    # existing mod copy for speed when you know cooked is unchanged.
    if os.environ.get("MTMI_SKIP_CACHE_MESH") == "1" and os.path.exists(mod_target + ".uasset"):
        return "cached"

    mod_dir = os.path.dirname(mod_target)
    os.makedirs(mod_dir, exist_ok=True)

    copied = []
    for ext in [".uasset", ".uexp", ".ubulk"]:
        src = os.path.join(COOKED_CONTENT, relative_path + ext)
        dst = mod_target + ext
        if os.path.exists(src):
            _copy_if_changed(src, dst)
            copied.append(ext)

    # Pull the mesh's custom material/shader/texture dependencies from cooked
    # output too — a cooked mesh references materials that aren't in the
    # vanilla game files, so they must ship alongside it or it renders with
    # the wrong/placeholder material in game.
    copy_cooked_dependencies(relative_path, script_dir)

    # Per-asset copy log is noisy; main() prints a summary instead.
    return "copied"


LEVEL_OWNED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dc_work", "metropolis", "level_owned.json")


def level_owned(parts_dir):
    """Generated rows an editor level has taken over (26 Dec 2026, dc_work/metropolis/SCENE_SYNC.md).

    Returns (all shards listed, {shard: "all" or set of actor labels to skip}). An entry counts only once the level's export
    is newer than the hand-over, so a build from an older export still ships the generated row. Unlike the label rule in
    _iter_source_entries it works per level, and a row the user deleted in the editor stays deleted."""
    import glob
    listed, skip = set(), {}
    if os.path.isfile(LEVEL_OWNED):
        with open(LEVEL_OWNED, encoding="utf-8") as f:
            for e in json.load(f):
                listed.add(e["shard"])
                files = glob.glob(os.path.join(parts_dir, e["export"] + "_*.jsonl"))
                if not files or min(map(os.path.getmtime, files)) < e["applied"]:
                    print(f"  {e['shard']}: no export of {e['export']} since the level took it over, generated rows still used")
                elif e["labels"] == "all":
                    skip[e["shard"]] = "all"
                elif skip.get(e["shard"]) != "all":
                    skip.setdefault(e["shard"], set()).update(e["labels"])
    return listed, skip


def _iter_source_entries(parts_dir, single_file, skip_foliage=False):
    """Yield raw editor-export entries one at a time (bounded memory).

    Source preference:
      1. Sharded export dir (static_meshes_parts/) — what the new ue.py
         writes. Streamed shard-by-shard.
      2. Legacy single static_meshes.json. If it's large (> 200 MB) it is
         stream-split into shards first (a plain json.load on a multi-GB
         file is exactly the MemoryError this whole change fixes); small
         files are loaded directly.

    skip_foliage: when True, HISM foliage is excluded — the "fol_*" shards
    are not read (or the "foliage" group is skipped in a small legacy file).
    Placed StaticMeshActors ("sm_*" / "actors") are always kept. Used to
    test a far smaller, game-loadable build (millions of foliage actors in
    the persistent level are the suspected world-load crash).
    """
    # Optional foliage downsample: keep only every Nth fol_* entry (actors in
    # sm_* are always kept in full). Lets us fit under UAssetAPI's ~2 GB write
    # limit / test a loadable foliage density in the persistent level.
    every_n = 0
    try:
        every_n = int(os.environ.get("MTMI_FOLIAGE_EVERY_N", "0"))
    except ValueError:
        every_n = 0

    # Foliage that must NEVER pop in. Cells stream by distance, so anything
    # solid enough to crash a vehicle (rocks) can materialise in front of you.
    # Meshes matching these substrings are routed to the persistent level as
    # ordinary StaticMeshActors instead, which is always loaded. Costs ~2
    # UObjects each, so keep the list to genuinely small, hazardous sets.
    as_actors = tuple(
        s.strip().lower()
        for s in os.environ.get("MTMI_FOLIAGE_AS_ACTORS", "").split(",")
        if s.strip()
    )

    def _is_actor_foliage(entry):
        if not as_actors:
            return False
        key = str(entry.get("asset_key", "")).lower()
        return any(a in key for a in as_actors)

    excl = ("fol", "sbfol", "mpfol") if skip_foliage else None      # sbfol_*: the seabed scatter, foliage like fol_* (19 Nov 2026)
    # mp_<Label>_*.jsonl: content a script placed in the open level before it was saved (Metropolis, 1 Dec 2026), so a
    # build can ship it from the last export. Once the saved level's export (sm_*) carries actors labelled <Label>_*, the
    # level is the source and the shard is skipped -- never both (two copies of a delivery point share one key).
    import glob as _glob
    # smmang_*: the per-district Mangalia exports (from_editor, 16 Dec 2026)
    sm_text = "".join(open(p, encoding="utf-8").read() for p in _glob.glob(os.path.join(parts_dir, "sm_*.jsonl"))
                      + _glob.glob(os.path.join(parts_dir, "smmang_*.jsonl")))
    listed, owned = level_owned(parts_dir)
    owned_labels = set().union(*(v for v in owned.values() if v != "all"))
    for p in _glob.glob(os.path.join(parts_dir, "mp_*_*.jsonl")):
        lab = os.path.basename(p).split("_")[1]
        if "mp_" + lab in listed:
            how = owned.get("mp_" + lab)
            if how == "all":
                excl = tuple(excl or ()) + ("mp_" + lab,)
            if how:
                print(f"  {os.path.basename(p)}: {'every row' if how == 'all' else f'{len(how):,} rows'} now edited in a level, skipped here")
            continue
        if f'"actor_label": "{lab}_' in sm_text:
            excl = tuple(excl or ()) + ("mp_" + lab,)
            print(f"  {os.path.basename(p)}: the level carries {lab}_* now, shard skipped")
    if has_shards(parts_dir):
        msg = f"  reading sharded export from {parts_dir}"
        if skip_foliage:
            msg += " (skipping foliage / fol_* shards)"
        elif every_n > 1:
            msg += f" (foliage downsampled: every {every_n}th fol_* entry)"
        print(msg)
        if as_actors:
            how = "instanced in cells" if ROCKS_IN_CELLS else "kept as persistent actors (never pops in)"
            print(f"  foliage {how}: {', '.join(as_actors)}")
        if not skip_foliage and every_n > 1:
            yield from iter_entries(parts_dir, prefix="sm")
            for i, e in enumerate(iter_entries(parts_dir, prefix="fol")):
                if i % every_n == 0:
                    yield e
            return
        for e in iter_entries(parts_dir, exclude_prefixes=excl):
            if not (e.get("world_coords") and e.get("actor_label") in owned_labels):      # world_coords: a shard row, not the level's
                yield e
        if skip_foliage and as_actors:
            n = 0
            # 1 Dec 2026: the promoted rocks bypass inject_foliage_cells, so they get its racetrack footprint cull here
            # (rocks were standing on the circuits)
            from inject_foliage_cells import _excluded as _rt_excluded
            n_rt = 0
            for e in iter_entries(parts_dir, prefix="fol"):
                if _is_actor_foliage(e):
                    if _rt_excluded(e["X"], e["Y"], str(e.get("asset_key", ""))):
                        n_rt += 1
                        continue
                    n += 1
                    yield {**e, "_promoted": True}
            if n_rt:
                print(f"  {n_rt:,} promoted foliage instance(s) dropped: on a racetrack footprint")
            print(f"  +{n:,} foliage instance(s) "
                  + ("sent to instanced cells" if ROCKS_IN_CELLS else "promoted to persistent actors"))
        return
    if not os.path.exists(single_file):
        print(f"  ERROR: no export found — neither {parts_dir} nor {single_file} exists")
        return
    size = os.path.getsize(single_file)
    BIG = 200 * 1024 * 1024  # 200 MB
    if size > BIG:
        print(f"  {single_file} is {size / 1e9:.2f} GB — stream-splitting into "
              f"group-aware shards (one-time, avoids loading it whole)...")
        n = split_json_file(single_file, parts_dir)
        print(f"  split into shards: {n} entries under {parts_dir} (actors=sm_*, foliage=fol_*)")
        yield from iter_entries(parts_dir, exclude_prefixes=excl)
    else:
        with open(single_file, "r", encoding="utf-8") as f:
            src = json.load(f)
        for group_name, items in src.get("static_meshes", {}).items():
            if skip_foliage and group_name == "foliage":
                continue
            if isinstance(items, list):
                yield from items


def span_box(near, far, width_m=30.0, margin_m=15.0, below_m=4.0, above_m=12.0, offset_m=None, yaw_deg=0.0):
    """InteractionCube transform, relative to the actor root at `near`, covering `near` and `far` (dicts with X/Y/Z/Yaw):
    a box along the near->far line, `margin_m` past both ends, `width_m` across, from `below_m` under the lower marker to
    `above_m` over the higher one. The cube mesh is a 1 m cube centred on its origin (/Game/Objects/InteractionCube),
    so scale = size in metres. near == far (a span to its own marker): 2 x margin_m along world yaw `yaw_deg` (27 Dec 2026)."""
    import math
    dx, dy = far["X"] - near["X"], far["Y"] - near["Y"]
    yaw = math.radians(near.get("Yaw", 0.0))
    lo, hi = min(near["Z"], far["Z"]) - below_m * 100, max(near["Z"], far["Z"]) + above_m * 100
    cx, cy, cz = dx / 2, dy / 2, (lo + hi) / 2 - near["Z"]
    if offset_m:   # 20 Dec 2026: [east, south] world metres added to the box centre (grow one side, e.g. Hallim east+south)
        cx, cy = cx + offset_m[0] * 100, cy + offset_m[1] * 100
    loc = [round(cx * math.cos(yaw) + cy * math.sin(yaw), 1), round(-cx * math.sin(yaw) + cy * math.cos(yaw), 1), round(cz, 1)]
    rel_yaw = round((math.degrees(math.atan2(dy, dx)) if dx or dy else yaw_deg) - near.get("Yaw", 0.0), 2)
    return {"loc": loc, "rot": [0.0, rel_yaw, 0.0],
            "scale": [round(math.hypot(dx, dy) / 100 + 2 * margin_m, 2), float(width_m), round((hi - lo) / 100, 2)]}


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # The editor export lives in the repo (sharded static_meshes_parts/, or
    # legacy static_meshes.json). The map_work_changes.json intermediate and
    # the streamed mesh sidecar live in the temp work dir so they don't
    # clutter the repo. Paths come from mt_paths so build.bat, convert2 and
    # clone_bp_actors all agree on them.
    from mt_paths import (
        STATIC_MESHES_JSON, STATIC_MESHES_DIR, MAP_WORK_JSON, MAP_WORK_MESHES_DIR,
    )
    dst_path = str(MAP_WORK_JSON)

    # Re-read the prior intermediate (if any) so hand-added _comment
    # entries and non-regenerated keys survive. Fresh temp = empty base.
    # Guard against a stale, pre-streaming dst that inlined millions of
    # mesh entries — loading that would re-trigger the MemoryError.
    dst = {}
    if os.path.exists(dst_path):
        try:
            if os.path.getsize(dst_path) <= 100 * 1024 * 1024:
                with open(dst_path, "r", encoding="utf-8") as f:
                    dst = json.load(f)
            else:
                print(f"  prior {dst_path} is large — skipping re-read "
                      f"(hand-authored _comment entries won't be preserved this run)")
        except Exception as e:
            print(f"  prior {dst_path} unreadable ({e}) — starting fresh")
            dst = {}

    # The giant static_meshes.imported array is streamed to JSONL sidecar
    # shards, never held in memory. Only the small keyed groups (parking,
    # delivery, dealers) accumulate in lists.
    mesh_writer = ShardWriter(str(MAP_WORK_MESHES_DIR), prefix="mesh")
    # Opened with the knobs off too: that is what clears the last run's cellmesh_* shards.
    cell_writer = ShardWriter(str(MAP_WORK_MESHES_DIR), prefix="cellmesh")
    sma_writer = ShardWriter(str(MAP_WORK_MESHES_DIR), prefix="smacell")      # opened always: clears the last run's
    sma_pending = []
    if (ROCKS_IN_CELLS or SIZE_TIERS) and os.environ.get("MTMI_FOLIAGE_SPLIT_COLLISION") != "1":
        raise SystemExit("MTMI_ROCKS_IN_CELLS / MTMI_PLACED_SIZE_TIERS need MTMI_FOLIAGE_SPLIT_COLLISION=1")
    prop_radii = json.loads(CELL_PROPS.read_text(encoding="utf-8"))["meshes"] if SIZE_TIERS else {}
    parking = []
    # Marker meshes -- see marker_role() and the streaming loop below.
    bus_stop_meshes: list[tuple[str, float, float, float, float]] = []
    poi_meshes: list[tuple[str, str, float, float, float, float]] = []
    zone_marks: dict[str, list[tuple[int | None, float, float, float]]] = {}
    delivery = []
    dp_markers = {}     # every DeliveryPoint_* placeholder, configured or not (a "span" reaches to one)
    placed_dealers = []   # from "Dealership_<VehicleKey>" scene placeholders
    skipped = 0
    copied_paths = set()
    _unset_assets = []    # custom meshes skipped: MTMI_COOKED_CONTENT not set
    _missing_assets = []  # custom meshes skipped: not in game or cooked
    # Delivery-point configuration is the authority for whether a scene
    # placeholder gets placed: bp_registry loads delivery_points.json into
    # the registry at import time, and we check membership below. No need to
    # re-read the JSON here.

    skip_foliage = os.environ.get("MTMI_SKIP_FOLIAGE") == "1"
    if skip_foliage:
        print("  MTMI_SKIP_FOLIAGE=1 — dropping HISM foliage, keeping placed StaticMeshActors only")
    # Mangalia (1 Dec 2026): while its shard ships, seabed actors buried under its land (treasure spawners, wreck loot)
    # are dropped -- dc_work/metropolis/footprint.py; inject_foliage_cells does the same for the seabed scatter
    _buried = None
    if os.path.isfile(os.path.join(str(STATIC_MESHES_DIR), "mp_Mangalia_00000.jsonl")):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "dc_work", "metropolis"))
        import footprint as _fp
        _buried = _fp.buried
    for entry in _iter_source_entries(str(STATIC_MESHES_DIR), str(STATIC_MESHES_JSON), skip_foliage):
            if _buried and not entry.get("world_coords") and str(entry.get("asset_key", "")).startswith(("SM_SB_", "Treasure")) and (
                    _buried(float(entry.get("X", 0)), float(entry.get("Y", 0)), float(entry.get("Z", 0)))
                    or _fp.replaced("", str(entry.get("asset_key", "")), float(entry.get("X", 0)), float(entry.get("Y", 0)))):
                skipped += 1
                continue
            # SKIP_KEYS: completely ignore (unless also in PARKING_KEYS)
            if entry.get("asset_key") in SKIP_KEYS and entry.get("asset_key") not in PARKING_KEYS:
                skipped += 1
                continue

            # Vehicle-spawner placeholder: "Dealership_<VehicleKey>" or the
            # shorter "Spawn_<VehicleKey>" — same behaviour, two spellings.
            # Split ONLY on the first underscore so vehicle keys with their
            # own underscores survive (Spawn_Cotra_20_3L -> "Cotra_20_3L").
            # Places an MTDealerVehicleSpawnPoint for that vehicle at the
            # marker's location; the placeholder's own mesh is NOT shipped or
            # rendered (position marker only — same idea as DeliveryPoint_*).
            _ak = entry.get("asset_key")
            _pfx = next((q for q in ("Dealership_", "Spawn_")
                         if isinstance(_ak, str) and _ak.startswith(q)), None)
            if _pfx and len(_ak) > len(_pfx):
                veh_key = _ak[len(_pfx):]
                veh_path = resolve_vehicle_path_by_key(veh_key)
                if not veh_path:
                    print(f"  spawner: vehicle '{veh_key}' not found in game content "
                          f"(from placeholder '{_ak}') — skipped")
                    continue
                w = bool(entry.get("world_coords", False))
                dox, doy, doz = (0, 0, 0) if w else (OFFSET_X, OFFSET_Y, OFFSET_Z)
                dop, dorr, doyw = (0, 0, 0) if w else (OFFSET_PITCH, OFFSET_ROLL, OFFSET_YAW)
                placed_dealers.append({
                    "vehicle_path": veh_path,
                    "vehicle_key": veh_key,
                    "X": round(float(entry.get("X", 0)) + dox, 4),
                    "Y": round(float(entry.get("Y", 0)) + doy, 4),
                    "Z": round(float(entry.get("Z", 0)) + doz, 4),
                    "Pitch": round(float(entry.get("Pitch", 0)) + dop, 4),
                    "Roll": round(float(entry.get("Roll", 0)) + dorr, 4),
                    "Yaw": round(float(entry.get("Yaw", 0)) + doyw, 4),
                })
                continue  # never ship the placeholder mesh

            # Copy missing assets to mod (once per unique path). Skip DC/Actors
            # placeholders — they're scene-only markers that the BP-clone pass
            # replaces at runtime, so shipping their .uasset adds nothing.
            raw_path = entry.get("asset_path", "")
            rel_path = game_path_to_disk(raw_path)
            if (rel_path and rel_path not in copied_paths
                    and not rel_path.startswith(("DC/Actors", "DC/Editor"))):   # DC/Editor: BoatBay_ previews/arrows, editor-only (18 Dec 2026)
                status = copy_asset_to_mod(rel_path, script_dir)
                copied_paths.add(rel_path)
                if status == "unset":
                    _unset_assets.append(rel_path)
                elif status == "missing":
                    _missing_assets.append(rel_path)

            # A marker's Blueprint clone may be given a mesh of ours (29 Dec 2026, the police doors): no row names it, so ship it here.
            _reg = _BP_REGISTRY.get(entry.get("asset_key")) or {}
            for own in re.findall(r"=/Game/(DC/[\w/]+)", json.dumps([_reg.get("actor_edits"), _reg.get("component_edits")])):
                if own not in copied_paths:
                    copied_paths.add(own)
                    st = copy_asset_to_mod(own, script_dir)
                    if st in ("unset", "missing"):
                        (_unset_assets if st == "unset" else _missing_assets).append(own)

            # Scene-export coords from ue.py are editor-local — apply the
            # global OFFSETs to get world coords. Hand-authored entries can
            # opt out via "world_coords": true (then X/Y/Z/Pitch/Roll/Yaw
            # are taken verbatim).
            world = bool(entry.get("world_coords", False))
            ox, oy, oz = (0, 0, 0) if world else (OFFSET_X, OFFSET_Y, OFFSET_Z)
            op, orr, oy_ = (0, 0, 0) if world else (OFFSET_PITCH, OFFSET_ROLL, OFFSET_YAW)
            base_entry = {
                "X": round(float(entry.get("X", 0)) + ox, 4),
                "Y": round(float(entry.get("Y", 0)) + oy, 4),
                "Z": round(float(entry.get("Z", 0)) + oz, 4),
                "Pitch": round(float(entry.get("Pitch", 0)) + op, 4),
                "Roll": round(float(entry.get("Roll", 0)) + orr, 4),
                "Yaw": round(float(entry.get("Yaw", 0)) + oy_, 4),
            }

            key = entry.get("asset_key")
            # Accept either prefix form: DeliveryPoint_<KEY> or
            # Delivery_Point_<KEY> (the scene-side underscore separator
            # differs by author preference).
            dp_key = None
            if isinstance(key, str):
                for prefix in ("DeliveryPoint_", "Delivery_Point_"):
                    if key.startswith(prefix):
                        dp_key = key[len(prefix):]
                        break
            if dp_key is not None:
                dp_markers[dp_key] = base_entry
                # Slim entry — only the placement data + the key reference.
                # The actual delivery-point config (label, recipes,
                # marker/icon, storage cap) stays in delivery_points.json.
                # A scene placeholder is only PLACED if its key resolves to a
                # real, registered delivery point. Unconfigured placeholders
                # (and any that collide with non-DP top-level JSON keys like
                # new_cargos / _doc) fall through and are left empty — no
                # actor is created for them. This is what lets you drop a
                # batch of DeliveryPoint_* markers in the editor and only
                # wire up the ones you've actually configured, without the
                # rest breaking the build.
                if f"DeliveryPoint_{dp_key}" in _BP_REGISTRY:
                    dp_entry = dict(base_entry)
                    dp_entry["delivery_key"] = dp_key
                    # Every delivery point uses its OWN placeholder mesh
                    # (DeliveryPoint_South_Barn, DeliveryPoint_Valley_Trailer,
                    # ...), and those meshes do not share a pivot height. A
                    # placeholder whose origin sits at its centre lands the
                    # actor half-buried; one with the origin above the mesh
                    # lands it floating. That is why some points sit perfectly
                    # and others are metres out with identical editor
                    # placement. `z_offset` in delivery_points.json nudges one
                    # without re-authoring the mesh or re-exporting the scene.
                    dz = (_BP_REGISTRY[f"DeliveryPoint_{dp_key}"] or {}).get("z_offset")
                    if dz:
                        dp_entry["Z"] = round(dp_entry["Z"] + float(dz), 4)
                        print(f"  delivery: '{dp_key}' z_offset {float(dz):+.0f} "
                              f"-> Z {dp_entry['Z']:,.0f}")
                    delivery.append(dp_entry)
                else:
                    print(f"  delivery: '{dp_key}' has no config in delivery_points.json — placeholder left empty (skipped)")
            elif key == "TakeawayHome" and int(re.sub(r"\D", "", str(entry.get("actor_label"))) or 0) > HOMES:
                skipped += 1
            elif key in PARKING_KEYS:
                base_entry.update(BP_CLASS_FROM_KEY[key])
                # Carry the registry key through so clone_bp_actors can look
                # up the exact entry — multiple entries may share the same
                # blueprint_class (e.g. FarmCorn + FarmTransformer both use
                # Farm_Corn_C), so a class-based lookup is ambiguous.
                base_entry["asset_key"] = key
                if key == "BusTerminal":      # 28 Dec 2026: bus_routes.json finds a terminal by its name
                    base_entry["actor_label"] = entry.get("actor_label") or ""
                if entry.get("actor_guid"):   # 23 Dec 2026: a fixed actor FGuid (the dive shops: ItemSellers keys sellers by it)
                    base_entry["actor_guid"] = entry["actor_guid"]
                elif key in ("DiveShop", "BoatShop", "ExplorerShop", "PolShop_Uniform") and entry.get("actor_label"):
                    # 24 Dec 2026: an editor-placed shop (a copied folder too) gets the same label-derived FGuid as
                    # dc_work/suits/suits.py shop_guid, so its ItemSellers entry stays valid across builds
                    base_entry["actor_guid"] = hashlib.sha1(("MTLiveMap-ActorGuid|" + entry["actor_label"]).encode()).hexdigest()[:32].upper()
                # a placeholder's scale is normally discarded (free for authoring); a generated row that sizes its actor
                # (15 Dec 2026: Mangalia's parking spaces, scaled to their stalls) says so with bp_scale
                if entry.get("bp_scale"):
                    for _k in ("ScaleX", "ScaleY", "ScaleZ"):
                        base_entry[_k] = float(entry.get(_k, 1.0))
                parking.append(base_entry)
            else:
                # MTMI_MESH_REMAP ("from=to,from=to") rewrites the mesh a
                # placement points at, without repainting the level. Was wired
                # only into foliage; static meshes need it too -- swapping the
                # number signs onto the game's own copies is a one-line env
                # change rather than 31 edits in the editor. The object NAME is
                # unchanged by a folder-to-folder rule, so asset_key stays
                # correct; remap_asset_path falls back to the original whenever
                # the target does not exist, so a partially populated folder is
                # safe.
                base_entry["asset_path"] = _remap_asset_path(raw_path)
                base_entry["asset_key"] = entry.get("asset_key", "")
                base_entry["ScaleX"] = float(entry.get("ScaleX", 1.0))
                base_entry["ScaleY"] = float(entry.get("ScaleY", 1.0))
                base_entry["ScaleZ"] = float(entry.get("ScaleZ", 1.0))
                # 2 Dec 2026: an injected mesh is culled at 1 km (inject-static's blob writes CachedMaxDrawDistance 100000),
                # which cut the circuits' 250 m track chunks off in game; their pieces draw at any distance
                # 18 Dec 2026: the far forest tiles (dc_work/farforest) exist only to be seen from afar
                # 24 Dec 2026: Mangalia Airport's platform (dc_work/metropolis/airport), 1.9 km of runway seen from the air
                if base_entry["asset_path"].startswith(("/Game/Racetrack/", "/Game/DC/FarForest/", "/Game/DC/Metropolis/CityProxy/",
                                                        "/Game/DC/Metropolis/Airport/")):
                    base_entry["draw_distance"] = 0
                # 22 Dec 2026: Mangalia's placed meshes draw to a finite distance (LDMaxDrawDistance, scaled in game by
                # r.ViewDistanceScale: Low 0.4 .. Epic 1.0) -- before, none had one: UE resets the blob's cached 1 km to the
                # LD value (0) at world init, and the city lies outside Jeju's CullDistanceVolume, so all ~60k drew at any
                # distance. Per mesh from dc_work/metropolis/stage/mangalia_draw.json (city_proxy.py); the far skyline is
                # the CityProxy tiles. MTMI_MANGALIA_DRAW=0 = the old behaviour.
                if _MANGALIA_DRAW and str(entry.get("actor_label") or "").startswith("Mangalia"):
                    _ld = _MANGALIA_DRAW.get(base_entry["asset_path"].split(".")[0])
                    if _ld:
                        base_entry["draw_distance"] = base_entry["ld_draw_distance"] = float(_ld)
                # the far forest follows the player's Effects quality (r.DetailMode: Low 0, Medium/High 1, Epic/Cine 3):
                # MTMI_FARFOREST_DETAIL = the lowest r.DetailMode that draws it (default 1: off on Low only; -1 = always)
                if base_entry["asset_path"].startswith("/Game/DC/FarForest/"):
                    _dm = int(os.environ.get("MTMI_FARFOREST_DETAIL", "1"))
                    if _dm >= 0:
                        base_entry["detail_mode"] = _dm
                # A mesh named BusStop_<Something> is a station: the stop actor
                # takes its place, named after the suffix, and the marker mesh
                # itself is dropped -- whatever you point at is a stand-in for
                # aiming, not scenery to keep next to the real shelter.
                # Collected here rather than by re-reading the shard, so the
                # coordinates are the same ones the mesh itself was written
                # with. Home_/Work_ markers DO stay: those are houses and
                # offices you placed to be looked at.
                if base_entry["asset_path"].startswith("/Game/DC/Editor/"):
                    continue          # 17 Nov 2026: editor-only guides (BoatBay_ arrows, read by kit_cars.py), never shipped
                _mk = marker_role(base_entry["asset_path"],
                                  str(entry.get("actor_label") or ""))
                if _mk:
                    _role, _label, _order = _mk
                    _x, _y, _z = base_entry["X"], base_entry["Y"], base_entry["Z"]
                    _yaw = base_entry.get("Yaw", 0.0)
                    if _role == "busstop":
                        bus_stop_meshes.append((_label, _x, _y, _z, _yaw))
                    elif _role in ("home", "work", "shop", "industry"):
                        poi_meshes.append((_role, _label, _x, _y, _z, _yaw))
                    elif _role == "zone":
                        zone_marks.setdefault(_label, []).append((_order, _x, _y, _z))
                    if _role in MARKER_ONLY_ROLES or entry.get("marker_only"):
                        continue          # a survey marker, not scenery (marker_only: a generated POI at a door)
                # Streamed to JSONL sidecar shards instead of held in memory.
                writer = mesh_writer
                label = str(entry.get("actor_label") or "")
                if label.startswith("Harbour_Depot_Pontoon"):
                    continue          # shelved 23 Nov 2026, user: the helicopter's pad (it is out of this release); restore = drop these 2 lines
                if entry.get("_promoted"):
                    if ROCKS_IN_CELLS:
                        writer = cell_writer
                # a marker (Home_, Work_, ...) and the editor-owned harbour stay always loaded, whatever their mesh
                elif SIZE_TIERS and not _mk and not label.startswith("Harbour_"):
                    end = placed_cull(base_entry, prop_radii)
                    if end:
                        base_entry["cull_end"] = end
                        writer = cell_writer
                if writer is mesh_writer and SMA_CELLS and not _mk and not label.startswith("Harbour_"):
                    sma_pending.append(base_entry)       # decided after the loop, once the mesh bounds are known
                    continue
                writer.write(base_entry)

    # --- Hand-placed meshes (fog_placements.json) --------------------------
    # Placing fog by editor export means it lands wherever the scene happens to
    # put it, which is not necessarily anywhere you ever drive. These entries
    # are authored by hand in EDITOR coordinates -- the numbers you read off the
    # transform panel -- and go through the same offset and the same shard
    # stream as everything else, so "put fog here" stops depending on the
    # export. `world: true` on an entry skips the offset for coordinates
    # already read in world space.
    n_placed = 0
    try:
        fog_json = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fog_placements.json")
        if os.path.exists(fog_json):
            with open(fog_json, "r", encoding="utf-8") as f:
                spec = json.load(f)
            default_mesh = spec.get("mesh") or ""
            for e in spec.get("placements") or []:
                if not isinstance(e, dict) or str(e.get("name", "")).startswith("_"):
                    continue
                path = e.get("mesh") or default_mesh
                if not path:
                    print("  [fog] entry with no mesh and no default 'mesh' — skipped", file=sys.stderr)
                    continue
                is_world = bool(e.get("world"))
                sc = float(e.get("scale", 1.0))
                mesh_writer.write({
                    "X": round(float(e["X"]) + (0.0 if is_world else OFFSET_X), 4),
                    "Y": round(float(e["Y"]) + (0.0 if is_world else OFFSET_Y), 4),
                    "Z": round(float(e["Z"]) + (0.0 if is_world else OFFSET_Z), 4),
                    "Pitch": float(e.get("Pitch", 0.0)),
                    "Roll":  float(e.get("Roll", 0.0)),
                    "Yaw":   float(e.get("Yaw", 0.0)),
                    "asset_path": path,
                    "asset_key": e.get("name") or path[(path.rfind("/") + 1):],
                    "ScaleX": sc, "ScaleY": sc, "ScaleZ": sc,
                })
                n_placed += 1
            if n_placed:
                print(f"  [fog] placed {n_placed} hand-authored mesh(es) from fog_placements.json")
    except Exception as exc:
        print(f"  [fog] fog_placements.json ignored: {exc}", file=sys.stderr)

    if sma_pending:
        ext = mesh_extents({e["asset_path"] for e in sma_pending})
        split = collections.Counter()
        for e in sma_pending:
            why = sma_cell_reason(e, ext.get(e["asset_path"].split(".")[0]))
            (sma_writer if why == "cell" else mesh_writer).write(e)
            fam = e["asset_path"].split(".")[0].rsplit("/", 2)[-2]
            split[(why, fam)] += 1
        print(f"  MTMI_SMA_CELLS: {sma_writer.count:,} placed mesh(es) into streaming cells, "
              f"{len(sma_pending) - sma_writer.count:,} kept persistent (bounds for {len(ext)} of "
              f"{len({e['asset_path'].split('.')[0] for e in sma_pending})} meshes)")
        for (why, fam), n in sorted(split.items(), key=lambda kv: -kv[1])[:40]:
            print(f"    {n:>7,}  {why:<22} {fam}")
    mesh_writer.close()
    cell_writer.close()
    sma_writer.close()
    if cell_writer.count:
        print(f"  {cell_writer.count:,} mesh(es) moved out of the always-loaded map into instanced cells")
    imported_count = mesh_writer.count

    # --- Dealership vehicle spawn points -----------------------------------
    # Hand-authored in dealership_modifications.json (repo root). Each group's
    # entries are offset like static meshes (unless world_coords) and written
    # to dst["dealerships"], which convert2 injects as MTDealerVehicleSpawnPoint
    # actors. Groups/entries whose name starts with '_' are docs and ignored.
    dealerships = {}
    n_dealers = 0
    try:
        from mt_paths import DEALERSHIPS_JSON
        # + boat_bays_main.json: Boater Town's open-sea ship bays, written by kit_cars.py bays (24 Dec 2026)
        for _dfile in (DEALERSHIPS_JSON, os.path.join(os.path.dirname(os.path.abspath(__file__)), "boat_bays_main.json")):
          if not os.path.exists(_dfile):
            continue
          with open(_dfile, "r", encoding="utf-8") as f:
                dsrc = json.load(f)
          for group_name, items in (dsrc.get("dealerships") or {}).items():
                if group_name.startswith("_") or not isinstance(items, list):
                    continue
                out_group = []
                for entry in items:
                    if not isinstance(entry, dict) or (entry and all(k.startswith("_") for k in entry)):
                        continue
                    if not entry.get("vehicle_path"):
                        print(f"  dealership in '{group_name}': entry missing vehicle_path — skipped")
                        continue
                    world = bool(entry.get("world_coords", False))
                    ox, oy, oz = (0, 0, 0) if world else (OFFSET_X, OFFSET_Y, OFFSET_Z)
                    op, orr, oyw = (0, 0, 0) if world else (OFFSET_PITCH, OFFSET_ROLL, OFFSET_YAW)
                    out_group.append({
                        "vehicle_path": entry["vehicle_path"],
                        "vehicle_key": entry.get("vehicle_key", ""),
                        "X": round(float(entry.get("X", 0)) + ox, 4),
                        "Y": round(float(entry.get("Y", 0)) + oy, 4),
                        "Z": round(float(entry.get("Z", 0)) + oz, 4),
                        "Pitch": round(float(entry.get("Pitch", 0)) + op, 4),
                        "Roll": round(float(entry.get("Roll", 0)) + orr, 4),
                        "Yaw": round(float(entry.get("Yaw", 0)) + oyw, 4),
                    })
                if out_group:
                    dealerships[group_name] = out_group
                    n_dealers += len(out_group)
    except Exception as e:
        print(f"  dealership_modifications.json parse error: {e} — no dealers injected")

    # Dealerships placed via "Dealership_<VehicleKey>" scene placeholders
    # (resolved + offset above) join the file-authored ones.
    if placed_dealers:
        dealerships["placed"] = placed_dealers
        n_dealers += len(placed_dealers)

    # Always clear and set — never append. The giant imported-mesh array is
    # NOT inlined here: it's streamed to JSONL sidecar shards (see
    # MAP_WORK_MESHES_DIR). We record a pointer + count instead so convert2
    # streams it back without ever loading map_work_changes.json's mesh data
    # into memory. Keeps this file small even for a 6M-entry export.
    dst["static_meshes"] = {
        "_imported_shards": {
            "dir": str(MAP_WORK_MESHES_DIR),
            "prefix": "mesh",
            "count": imported_count,
        }
    }
    # Bus stops, listed in bus_stops.json so they can be moved without an
    # editor round trip. Coordinates there are WORLD coordinates, copied from
    # the placed bridge tiles, so they go in verbatim.
    #
    # Both ways of "helping" here were wrong. Passing the tiles' editor Z of 815
    # straight through put the stops 222 m up (OFFSET_Z is -22180). Running the
    # full OFFSET_* over them instead moved them off the bridge, because only Z
    # differs between a tile's editor and world coords -- X and Y come through
    # unchanged. Reading the placed tiles and copying them ends the guessing.
    try:
        _bus = json.loads(pathlib.Path("bus_stops.json").read_text(encoding="utf-8"))
    except Exception as _e:
        _bus = None
        print(f"  busstop: bus_stops.json not read ({_e})")
    # Terminal every stop points at via AdditionalDestinations, so passengers
    # spawning out on the bridge have somewhere reachable to go.
    _link = (_bus or {}).get("link_terminal") or ""
    if _bus:
        _bp = _bus.get("bp_path")
        for st in _bus.get("stops") or []:
            w = st.get("world")
            if not (isinstance(w, (list, tuple)) and len(w) >= 3):
                print(f"  busstop: '{st.get('name')}' world must be [X, Y, Z] — skipped")
                continue
            parking.append({
                "X": round(float(w[0]), 4),
                "Y": round(float(w[1]), 4),
                "Z": round(float(w[2]), 4),
                "Pitch": 0.0, "Roll": 0.0,
                "Yaw": round(float(w[3]) if len(w) > 3 else 0.0, 4),
                "world_coords": True,
                "blueprint_path": _bp,
                "blueprint_class": _bp.rsplit("/", 1)[-1] + "_C",
                "asset_key": "BusStop",
                "actor_label": st.get("name") or "",
                "bus_link": _link,
            })
            print(f"  busstop: '{st.get('name')}' at world "
                  f"({w[0]:,.0f}, {w[1]:,.0f}, {w[2]:,.0f})")

    # Bus terminals: static_meshes_parts/mp_BusTerminals until the level Mangalia_Highland's export takes over (SCENE_SYNC.md).

    # Stations named by their mesh. Same actor as above, but the position and
    # the label both come from the mesh, so placing one in the editor is the
    # whole workflow -- no coordinates to copy out.
    _bp_default = (_bus or {}).get("bp_path") or "/Game/Objects/Mission/Bus/BusStop_01"
    for label, bx, by, bz, byaw in bus_stop_meshes:
        parking.append({
            "X": bx, "Y": by, "Z": bz,
            "Pitch": 0.0, "Roll": 0.0, "Yaw": byaw,
            "world_coords": True,
            "blueprint_path": _bp_default,
            "blueprint_class": _bp_default.rsplit("/", 1)[-1] + "_C",
            "asset_key": "BusStop",
            "actor_label": label,
            "bus_link": _link,
        })
        print(f"  busstop: '{label}' from mesh at world ({bx:,.0f}, {by:,.0f}, {bz:,.0f})")
    if bus_stop_meshes:
        print(f"  busstop: {len(bus_stop_meshes)} station(s) placed from "
              f"BusStop_* mesh names")

    # Zones, from zones.json. World coordinates; size comes from the brush
    # scale rather than from geometry, because the volume is a unit box.
    try:
        _zn = json.loads(pathlib.Path("zones.json").read_text(encoding="utf-8"))
    except Exception as _e:
        _zn = None
        print(f"  zone: zones.json not read ({_e})")
    # Zone_<Key>_<NN> markers define the polygon directly. The volume the game
    # tests against is the corners' bounding box, so placing the corners is the
    # whole job -- no centre, no scale, nothing to keep in sync by hand. A key
    # authored this way REPLACES any entry of the same name in zones.json.
    _zones = list((_zn or {}).get("zones") or [])
    for _zkey, _marks in zone_marks.items():
        if len(_marks) < 3:
            print(f"  zone: '{_zkey}' has {len(_marks)} corner(s), needs 3 — skipped")
            continue
        _marks.sort(key=lambda m: (m[0] is None, m[0] if m[0] is not None else 0))
        _pts = [[m[1], m[2]] for m in _marks]
        _xs = [q[0] for q in _pts]; _ys = [q[1] for q in _pts]
        _cx, _cy = (min(_xs) + max(_xs)) / 2, (min(_ys) + max(_ys)) / 2
        _cz = sum(m[3] for m in _marks) / len(_marks)
        _prev = next((q for q in _zones if str(q.get("key") or q.get("name")) == _zkey), None)
        if _prev:
            _zones.remove(_prev)
            print(f"  zone: '{_zkey}' markers override the zones.json entry")
        _zones.append({
            "name": (_prev or {}).get("name", _zkey),
            "key": _zkey,
            # Centre. Markers give the bounding-box centre by default, but an
            # explicit `world` in zones.json WINS -- the volume and the map
            # label both hang off this point, and the box centre of a sprawling
            # polygon can easily land on some quarry nobody would name the zone
            # after.
            "world": (_prev or {}).get("world") or [_cx, _cy, _cz],
            # 200 uu unit box, matching how the vanilla volumes are scaled.
            # The bounding-box scale assumes a 200-unit BOX brush. A polygon
            # brush has its own footprint, so an explicit scale in zones.json
            # wins unless scale_from_markers is on.
            "scale": ((_prev or {}).get("scale")
                      if (_prev or {}).get("scale") and not (_prev or {}).get("scale_from_markers")
                      else [max(1.0, (max(_xs) - min(_xs)) / 200),
                            max(1.0, (max(_ys) - min(_ys)) / 200),
                            (_prev or {}).get("scale", [0, 0, 600])[2]]),
            "outline_points": _pts,
            "color": (_prev or {}).get("color"),
            # Carry the rest of the zones.json entry through. Rebuilding the
            # dict from scratch silently dropped fill_boxes, so turning it off
            # in the config changed nothing and the build kept shipping 12
            # volumes -- a revert that reverted only the file.
            **{k: v for k, v in (_prev or {}).items()
               if k not in ("name", "key", "world", "scale", "outline_points", "color")},
        })
        print(f"  zone: '{_zkey}' from {len(_pts)} marker(s), "
              f"centre ({_cx:,.0f}, {_cy:,.0f}), "
              f"{(max(_xs)-min(_xs))/100000:.1f} x {(max(_ys)-min(_ys))/100000:.1f} km")
    # MTMI_ZONE_FILL (default on): tile the zone's polygon with rotated boxes.
    #
    # A zone's fill is its brush and the brush is a BOX, so one volume can only
    # ever draw a rectangle -- which against a diagonal coastline reads as a
    # rectangle dropped on the map. Tiling gives the shape back: a turned box
    # per edge traces the outline exactly, and inset bands fill behind it.
    #
    # Set MTMI_ZONE_FILL=0 for a single volume instead. Do that if a real brush
    # is ever authored for the zone -- one volume with proper geometry beats any
    # number of boxes, and this exists only because we cannot author one.
    _zone_fill = os.environ.get("MTMI_ZONE_FILL", "1").strip().lower() not in ("0", "false", "no")
    _zones_out = []
    for z in _zones:
        _pp = z.get("outline_points")
        # "fill": false = one volume (1 Dec 2026): the band tiles carry no name, and a zone with RESIDENTS is drawn by the
        # world map's Town layer per volume -- Mangalia's nameless bands crashed the game the moment the map showed them
        if not (_zone_fill and _pp and len(_pp) >= 3) or z.get("fill") is False:
            _zones_out.append(z)
            continue
        _boxes = zone_fill_boxes([(float(a), float(b)) for a, b in _pp],
                                 bands=int(z.get("fill_bands") or 12))
        _zh = (z.get("scale") or [0, 0, 600])[2]
        _zz = (z.get("world") or [0, 0, 0])[2]
        for _cx, _cy, _w, _h in _boxes:
            _zones_out.append({
                "name": z.get("name"), "key": z.get("key"),
                "world": [_cx, _cy, _zz],
                "scale": [max(1.0, _w / 200.0), max(1.0, _h / 200.0), _zh],
                "color": z.get("color"),
                "_fill_only": True,
            })
        # One named volume carries the outline and the label; the tiles are
        # anonymous, or the map would show a caption per box.
        _zones_out.append({**z, "scale": [1.0, 1.0, _zh]})
        print(f"  zone: '{z.get('key')}' tiled with {len(_boxes)} band(s) "
              f"stepping along the border")
    for z in _zones_out:
        w = z.get("world")
        if not (isinstance(w, (list, tuple)) and len(w) >= 3):
            print(f"  zone: '{z.get('name')}' world must be [X, Y, Z] — skipped")
            continue
        sc = z.get("scale") or [1000, 1000, 500]
        parking.append({
            "X": float(w[0]), "Y": float(w[1]), "Z": float(w[2]),
            "Pitch": 0.0, "Roll": 0.0, "Yaw": float(z.get("yaw") or 0.0),
            "world_coords": True,
            "ScaleX": float(sc[0]), "ScaleY": float(sc[1]), "ScaleZ": float(sc[2]),
            "blueprint_path": "/Script/MotorTown",
            "blueprint_class": "MTAreaVolume",
            "asset_key": "AreaVolume",
            "actor_label": "" if z.get("_fill_only") else (z.get("name") or z.get("key") or "Zone"),
            "zone_key": z.get("key") or z.get("name"),
            "outline": z.get("outline"),
            "outline_points": z.get("outline_points"),
            "zone_color": z.get("color"),
        })
        print(f"  zone: '{z.get('name')}' key={z.get('key')} at "
              f"({w[0]:,.0f}, {w[1]:,.0f}, {w[2]:,.0f}) scale {sc}")

    # Points of interest -- homes and workplaces for the zone's residents.
    try:
        _pj = json.loads(pathlib.Path("pois.json").read_text(encoding="utf-8"))
    except Exception as _e:
        _pj = None
        print(f"  poi: pois.json not read ({_e})")
    _POI_KIND = {"house": ("POIHouse", "/Game/Objects/PointOfInterest/POI_House", "POI_House_C"),
                 "office": ("POIOffice", "/Game/Objects/PointOfInterest/POI_Office", "POI_Office_C"),
                 "commercial": ("POICommercial", "/Game/Objects/PointOfInterest/POI_Commerical", "POI_Commerical_C"),
                 "industry": ("POIIndustry", "/Game/Objects/PointOfInterest/POI_Industry", "POI_Industry_C")}
    _n_poi = 0
    for q in (_pj or {}).get("pois") or []:
        w = q.get("world")
        kind = str(q.get("kind", "house")).lower()
        if kind not in _POI_KIND:
            print(f"  poi: '{q.get('name')}' unknown kind '{kind}' — skipped")
            continue
        if not (isinstance(w, (list, tuple)) and len(w) >= 3):
            print(f"  poi: '{q.get('name')}' world must be [X, Y, Z] — skipped")
            continue
        key, bp, cls = _POI_KIND[kind]
        parking.append({
            "X": float(w[0]), "Y": float(w[1]), "Z": float(w[2]),
            "Pitch": 0.0, "Roll": 0.0, "Yaw": float(q.get("yaw", 0.0)),
            "world_coords": True,
            "blueprint_path": bp,
            "blueprint_class": cls,
            "asset_key": key,
        })
        _n_poi += 1
    # Home_* / Work_* markers. Position, height and facing all come from the
    # mesh, so these need no entry in pois.json at all.
    for _role, _label, _x, _y, _z, _yaw in poi_meshes:
        key, bp, cls = _POI_KIND[{"home": "house", "work": "office", "shop": "commercial", "industry": "industry"}[_role]]
        parking.append({
            "X": _x, "Y": _y, "Z": _z,
            "Pitch": 0.0, "Roll": 0.0, "Yaw": _yaw,
            "world_coords": True,
            "blueprint_path": bp, "blueprint_class": cls,
            "asset_key": key,
        })
        _n_poi += 1
        print(f"  poi: '{_label}' ({_role}) from mesh at ({_x:,.0f}, {_y:,.0f}, {_z:,.0f})")
    if _n_poi:
        print(f"  poi: {_n_poi} point(s) of interest placed")

    dst.setdefault("blueprint_actors", {})[TARGET_GROUP] = parking
    dst["dealerships"] = dealerships
    # Preserve hand-authored comment entries (dicts whose keys all start
    # with '_') across import_meshes runs. Anyone editing the file by
    # hand to annotate a placement keeps those notes after the next pull.
    prior_comments = [
        x for x in (dst.get("delivery_points") or [])
        if isinstance(x, dict) and x and all(k.startswith("_") for k in x.keys())
    ]
    # Delivery points placed by explicit WORLD coordinates rather than by an
    # editor placeholder. A DP entry in delivery_points.json may carry
    # "world": [X, Y, Z] — useful for dropping one at a measured spot (a
    # bridge landing, a road junction) without an editor round trip. These
    # coords are FINAL: the import offset is not applied, because they were
    # read off the running game, not authored in editor space.
    placed_keys = {d.get("delivery_key") for d in delivery}
    for reg_key, reg in _BP_REGISTRY.items():
        if not reg_key.startswith("DeliveryPoint_"):
            continue
        dp_key = reg_key[len("DeliveryPoint_"):]
        w = reg.get("world")
        if not w or dp_key in placed_keys:
            continue
        if not (isinstance(w, (list, tuple)) and len(w) >= 3):
            print(f"  delivery: '{dp_key}' world must be [X, Y, Z] — skipped")
            continue
        delivery.append({
            "X": round(float(w[0]), 4), "Y": round(float(w[1]), 4),
            "Z": round(float(w[2]), 4),
            "Pitch": 0.0, "Roll": 0.0, "Yaw": float(w[3]) if len(w) > 3 else 0.0,
            "world_coords": True,
            "delivery_key": dp_key,
        })
        print(f"  delivery: '{dp_key}' placed at world ({w[0]:,.0f}, {w[1]:,.0f}, {w[2]:,.0f}) "
              f"— explicit coords, no placeholder needed")

    # 18 Nov 2026: "beside": [key, dx, dy] -- a point that sits next to another point's marker and moves with it
    # (a harbour's _Unload beside its quay; two points on one spot would fight over the interaction)
    by_key = {d.get("delivery_key"): d for d in delivery}
    for reg_key, reg in _BP_REGISTRY.items():
        b = reg.get("beside")
        dp_key = reg_key[len("DeliveryPoint_"):]
        if not reg_key.startswith("DeliveryPoint_") or not b or dp_key in by_key:
            continue
        ref = by_key.get(b[0])
        if ref is None:
            print(f"  delivery: '{dp_key}' beside '{b[0]}', which is not placed -- skipped", file=sys.stderr)
            continue
        e = dict(ref)
        e["X"] = round(e["X"] + float(b[1]), 4); e["Y"] = round(e["Y"] + float(b[2]), 4)
        e["delivery_key"] = dp_key
        delivery.append(e); by_key[dp_key] = e
        print(f"  delivery: '{dp_key}' placed beside '{b[0]}'")
    # 23 Nov 2026: "span" -- one harbour point for trucks AND ships: its InteractionCube (the area a vehicle must be in)
    # is stretched from the point's own marker to another marker (the ship berth), see span_box()
    for reg_key, reg in _BP_REGISTRY.items():
        sp = reg.get("span")
        d = by_key.get(reg_key[len("DeliveryPoint_"):]) if reg_key.startswith("DeliveryPoint_") and sp else None
        if d is None:
            continue
        far = dp_markers.get(sp["to"])
        if far is None:
            print(f"  delivery: '{d['delivery_key']}' spans to '{sp['to']}', which has no marker -- default area", file=sys.stderr)
            continue
        d["interaction_box"] = span_box(d, far, sp.get("width", 30.0), sp.get("margin", 15.0), offset_m=sp.get("offset_m"), yaw_deg=sp.get("yaw", 0.0))
        b = d["interaction_box"]
        print(f"  delivery: '{d['delivery_key']}' area {b['scale'][0]:.0f} x {b['scale'][1]:.0f} x {b['scale'][2]:.0f} m "
              f"to '{sp['to']}'")
    dst["delivery_points"] = prior_comments + delivery

    # Local fog volumes, authored as real LocalFogVolume actors in the editor
    # and exported to a sidecar by ue.py. MT's build has the engine class
    # (it is in the .usmap) but places none itself, so we rebuild each one
    # at inject time. Radius comes from the actor's scale.
    # fog_volumes_extra.json (20 Dec 2026): generated volumes (forest veil) that are in no level, so an editor
    # export, which rewrites fog_volumes.json, cannot drop them.
    fog = []
    for fog_path in (STATIC_MESHES_DIR / "fog_volumes.json", STATIC_MESHES_DIR / "fog_volumes_extra.json"):
        if not fog_path.is_file():
            continue
        try:
            fog += json.loads(fog_path.read_text(encoding="utf-8")) or []
        except Exception as e:
            print(f"  fog: {fog_path} unreadable ({e}) — its fog volumes are not injected",
                  file=sys.stderr)
    for f_ in fog:
        world = bool(f_.get("world_coords", False))
        fx, fy, fz = (0, 0, 0) if world else (OFFSET_X, OFFSET_Y, OFFSET_Z)
        f_["X"] = round(float(f_.get("X", 0)) + fx, 4)
        f_["Y"] = round(float(f_.get("Y", 0)) + fy, 4)
        f_["Z"] = round(float(f_.get("Z", 0)) + fz, 4)
    dst["fog_volumes"] = fog
    if fog:
        print(f"  fog: {len(fog)} local fog volume(s) from the editor")

    # A configured DP that never got placed is a silent loss: no actor, no
    # marker, and nothing in the log to say so. Happens when the shard export
    # under static_meshes_parts/ is older than delivery_points.json — the
    # placeholder simply isn't in the stream yet. Name the missing ones.
    configured = {k[len("DeliveryPoint_"):] for k in _BP_REGISTRY
                  if k.startswith("DeliveryPoint_")}
    unplaced = sorted(configured - {d.get("delivery_key") for d in delivery})
    if unplaced:
        print(f"  WARNING: {len(unplaced)} configured delivery point(s) had no "
              f"placeholder in the export and were NOT placed: {', '.join(unplaced)}",
              file=sys.stderr)
        print(f"           Re-export the scene from the editor, or give them "
              f"\"world\": [X, Y, Z] in delivery_points.json.", file=sys.stderr)

    with open(dst_path, "w", encoding="utf-8") as f:
        json.dump(dst, f, indent=4, ensure_ascii=False)

    print(f"Imported {imported_count} meshes (streamed to {MAP_WORK_MESHES_DIR}) + {len(parking)} parking lots + {len(delivery)} delivery points + {n_dealers} dealers, skipped {skipped}")
    if _DEP_COPIED:
        print(f"Pulled {len(_DEP_COPIED)} custom material/dependency asset(s) from cooked output")
    if _COPY_STATS["updated"] or _COPY_STATS["same"]:
        print(f"Cooked->mod: {_COPY_STATS['updated']} file(s) updated, "
              f"{_COPY_STATS['same']} already identical (sha256)")
    print(f"Offsets: X={OFFSET_X}, Y={OFFSET_Y}, Z={OFFSET_Z}")
    print(f"Target: {TARGET_GROUP} (cleared and set)")

    # Loud summary for custom meshes that WON'T be in the pak. A placed
    # StaticMeshActor whose mesh is missing references null at load and
    # the game access-violation-crashes when that area streams in — so
    # this must be impossible to miss in the build log.
    if _unset_assets:
        bar = "!" * 64
        print(bar)
        print(f"WARNING: {len(_unset_assets)} custom mesh(es) NOT shipped — MTMI_COOKED_CONTENT is not set.")
        print("These StaticMeshActors will reference a null mesh and can CRASH the")
        print("game (EXCEPTION_ACCESS_VIOLATION) when their area streams in. Set")
        print("MTMI_COOKED_CONTENT in .env to your UE editor's cooked Content folder.")
        for p in _unset_assets[:10]:
            print(f"  - {p}")
        if len(_unset_assets) > 10:
            print(f"  ... and {len(_unset_assets) - 10} more")
        print(bar)
    if _missing_assets:
        bar = "!" * 64
        print(bar)
        print(f"WARNING: {len(_missing_assets)} custom mesh(es) NOT found in game OR cooked output.")
        print("They won't be in the pak; their actors will reference null and may")
        print("crash on stream-in. Re-cook them in the UE editor, or remove them")
        print("from the scene before exporting.")
        for p in _missing_assets[:10]:
            print(f"  - {p}")
        if len(_missing_assets) > 10:
            print(f"  ... and {len(_missing_assets) - 10} more")
        print(bar)


if __name__ == "__main__":
    main()
