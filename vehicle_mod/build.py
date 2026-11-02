#!/usr/bin/env python3
"""build.py -- the vehicle mounts mod, built from mounts.json.

    python build.py            test: build ONE pak on top of your install and deploy it
    python build.py --fresh     the same, ignoring the last build's cache
    python build.py --ship     ship: build every variant in compats.json, zip each one
    python build.py --ship --install
                               the same, then put the variant matching YOUR mods in Paks
    python build.py --remove   take the test pak out of the game

mounts.json only says WHERE things go, and every point in it is exactly one mount --
nothing gets added that the file does not list. This works out HOW:

  rear_winches  one point, or a list of points; each is ONE winch. Winch N hangs off its own
                small hidden holder mesh that carries a single cooked CraneN socket (CARRIERS),
                placed so the socket lands on the point. The holder gets a weld-only physics
                body so the winch welds into the truck instead of pushing it. The row gets
                CraneN fitted with winch_part.
  utility       one MTVehicleUtilitySlotComponent per point, on free Utility slots only:
                slots the blueprint already declares, or the factory already fills, are skipped.

Each point may also carry an optional rotation -- Euler degrees in the vehicle's body space
as [pitch, yaw, roll], applied to the holder (winches) or the slot's RelativeRotation
(utility). Three accepted shapes per point:

    [x, y, z]                            position only
    [x, y, z, pitch, yaw, roll]          position + rotation in one list
    {"pos": [x, y, z], "rot": [pitch, yaw, roll]?}
                                        named form, rot optional in the dict

Why it is built this way -- measured in game, 10 Sep 2026:
  - every CraneN socket on a vehicle shows a winch, fitted or not, so a holder with three
    sockets always gives three winches -- hence one socket per holder
  - sockets ADDED to a mesh are ignored; EDITS to its existing cooked sockets are honoured
  - mesh copies under a new package path are ignored
  - the holder must be small (a whole truck body as holder killed the front winch)
  - a holder without a physics body lets the winch push the truck
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab  # noqa: E402
import tables  # noqa: E402

MOUNTS = HERE / "mounts.json"
COMPATS = HERE / "compats.json"
TANKERS = HERE.parent / "vehicles_tankers.json"   # the fuel-pump recipe, shared with the island repo
CATALOG = HERE / "catalog.json"
README = HERE / "README.md"
DOWNLOADS = Path.home() / "Downloads"      # one folder per mod name, see ship_all
# The game has exactly four winch slots -- Winch0 (the front winch, which Majas Trailerworks adds
# to these trucks) and Crane0..Crane2 -- so a vehicle takes at most three rear winches. No pak can
# add a slot: the list is compiled into the game.
#
# One holder per slot: (slot, holder mesh, its cooked socket -- renamed to the slot when the name
# differs, which ships the mesh -- and that socket's location in mesh space). All three are small
# and change nothing anywhere else:
#   Crane0  Brutus Wrecker's crane arm, used as is.
#   Crane1  the Sparrow1 drone item's display mesh, propeller socket Prop_01 renamed.
#   Crane2  the Falcon1 drone item's display mesh, propeller socket Prop_01 renamed.
#           No vehicle uses either mesh; the drones spin their propellers on their Body meshes,
#           and nothing looks up a socket on these two.
CARRIERS = [
    ("Crane0", "Cars/Models/Brutus/Wrecker_CraneArm", "Crane0", (-341.6, 0.0, 209.6)),
    ("Crane1", "Vehicles/Drones/Sparrow1/FullSet", "Prop_01", (8.1437, -9.4548, 2.1447)),
    ("Crane2", "Vehicles/Drones/Falcon1/FullSet", "Prop_01", (9.8319, -15.0881, 8.3672)),
]
DONOR_BP = str(lab.VANILLA / "Cars/Models/Golima/Golima_Semi.uasset")


def rotate(v, rot) -> list[float]:
    """v turned by an Unreal rotator (pitch, yaw, roll degrees) -- FRotationMatrix's axes."""
    p, y, r = (math.radians(a) for a in rot)
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    ax = (cp * cy, cp * sy, sp)
    ay = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    az = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    # rounded: sin(180) is 1e-16, not 0, and that noise would print into every --loc
    return [round(v[0] * ax[i] + v[1] * ay[i] + v[2] * az[i], 6) + 0.0 for i in range(3)]


def fmt(v) -> str:
    return ",".join(f"{float(x):g}" for x in v)


def find_vehicle(key: str, vehicles: list[dict]) -> dict:
    by_row = [v for v in vehicles if v["row"] == key]
    if by_row:
        return by_row[0]
    by_name = [v for v in vehicles if v["name"].lower() == key.lower()]
    if len(by_name) == 1:
        return by_name[0]
    if by_name:
        raise SystemExit(f"  '{key}' matches several rows {[v['row'] for v in by_name]} -- use the row key")
    raise SystemExit(f"  '{key}' is not a vehicle row or name in catalog.json")


def parse_point(key: str, p) -> tuple[list[float], list[float]]:
    """One mount point: returns ((x, y, z), (pitch, yaw, roll)). Rot is degrees in the
       vehicle's body space, with (0,0,0) = identity.

       Three accepted forms -- new positions stay backward compatible because plain
       [x, y, z] is the original shape:
         [x, y, z]                            position only, rot defaults to (0, 0, 0)
         [x, y, z, pitch, yaw, roll]          position + rotation in one list
         {"pos": [x, y, z], "rot": [pitch, yaw, roll]?}
                                             named form, rot optional inside the dict
    """
    if isinstance(p, list):
        if len(p) == 3 and all(isinstance(x, (int, float)) for x in p):
            return [float(p[0]), float(p[1]), float(p[2])], [0.0, 0.0, 0.0]
        if len(p) == 6 and all(isinstance(x, (int, float)) for x in p):
            return [float(p[0]), float(p[1]), float(p[2])], [float(p[3]), float(p[4]), float(p[5])]
        raise SystemExit(
            f"  {key}: point {p} must be [x,y,z], [x,y,z, pitch,yaw,roll],"
            " or {\"pos\":[x,y,z], \"rot\":[pitch,yaw,roll]}")
    if isinstance(p, dict):
        pos = p.get("pos")
        rot = p.get("rot", [0, 0, 0])
        if not isinstance(pos, list) or len(pos) != 3 \
                or not all(isinstance(x, (int, float)) for x in pos):
            raise SystemExit(f"  {key}: point {p} missing or malformed 'pos' [x, y, z]")
        if not isinstance(rot, list) or len(rot) != 3 \
                or not all(isinstance(x, (int, float)) for x in rot):
            raise SystemExit(f"  {key}: point {p} 'rot' must be [pitch, yaw, roll]")
        return [float(pos[0]), float(pos[1]), float(pos[2])], [float(rot[0]), float(rot[1]), float(rot[2])]
    raise SystemExit(f"  {key}: point {p} must be a list or {{pos, rot}} dict")


def parse_points(key: str, w) -> list[tuple[list[float], list[float]]]:
    """rear_winches / utility as a list of (pos, rot). Single-point form [x,y,z] still works."""
    if not w:
        return []
    items = [w] if not isinstance(w[0], (list, dict)) else w
    return [parse_point(key, p) for p in items]


def tanker_ops(vehicles: list[dict]) -> tuple[dict[str, list], dict[str, list]]:
    """The tanker fuel pump, read from vehicles_tankers.json -- the same recipe the standalone
       tanker mod was built from, merged in here so Vehicle Labs owns the feature.

       It has TWO halves and needs both. The blueprint gets an MTTankerFuelPumpComponent (what
       it hands out) and its cargo space gets the fuel types it accepts; the vehicle's table ROW
       gets bHasFuelPump. Vanilla pairs them on all four of its pumped vehicles, and a component
       without the flag does nothing -- which is exactly how two of these shipped half-wired
       before. The row flag is why this mod ships vehicle tables at all.
    """
    cfg = json.loads(TANKERS.read_text(encoding="utf-8-sig"))
    bp_ops: dict[str, list] = {}
    tbl_ops: dict[str, list] = {}
    for e in cfg.get("modify") or []:
        row = e["row"]
        v = find_vehicle(row, vehicles)
        if not v["blueprint"]:
            raise SystemExit(f"  tankers: catalog has no blueprint for row {row}")
        ops = []
        for m in e.get("modifications") or []:
            t = m.get("type")
            if t == "fuel_pump":
                op = ["vehicle-fuel-pump", "--fuel-types", ",".join(m.get("fuel_types") or ["Diesel"])]
                for flag, key in (("--rel-x", "rel_x"), ("--rel-y", "rel_y"), ("--rel-z", "rel_z")):
                    if m.get(key) is not None:
                        op += [flag, str(m[key])]
                ops.append(op)
            elif t == "cargo_fuel_types":
                op = ["vehicle-cargo-fuels", "--types", ",".join(m.get("types") or ["Water"])]
                if m.get("space_type"):
                    op += ["--space-type", m["space_type"]]
                ops.append(op)
            elif t == "row_field":
                # In-place row edit: base == new-id replaces the row and keeps its class.
                tbl_ops.setdefault(f"DataAsset/Vehicles/{v['table']}", []).append(
                    ["clone-vehicle-row", "--base", row, "--new-id", row,
                     "--set", f"{m['field']}={str(m['value']).lower() if isinstance(m['value'], bool) else m['value']}"])
            else:
                raise SystemExit(f"  tankers: {row} has an unsupported modification {t!r}")
        if ops:
            bp_ops[v["blueprint"]] = ops
    return bp_ops, tbl_ops


def plan(mounts: dict, vehicles: list[dict], ship: str | None) -> tuple[list[dict], list[str]]:
    """ship: None for a test build (edit whatever the game loads now), else the source mode a
       shipped variant builds from -- "only:A|B", see lab.source."""
    bp_from, table_from = (ship, ship) if ship else ("third-party", "loaded")
    assets, tables, report, used = [], {}, [], set()
    for key, m in (mounts.get("vehicles") or {}).items():
        if key.startswith("_") or not isinstance(m, dict) or m.get("off"):
            continue
        v = find_vehicle(key, vehicles)
        if not v["blueprint"]:
            raise SystemExit(f"  {key}: catalog has no blueprint for row {v['row']}")
        ops, lines = [], []
        # The vehicle's own utility slots STAY. User mounts are added on top of them,
        # filling the next free slot IDs. A vehicle declares its own slots three ways,
        # and all three count as taken: BP components (Longhorn_Semi: Utility0+1),
        # factory-fitted parts (Golima_Semi's cab boxes), and UtilityN SOCKETS on a
        # mesh it uses (FL1 and Titan: Utility0+1 on the body). Missing the sockets
        # gave FL1's first two mounts Utility0/1 and replaced its own two slots.
        winch_specs = parse_points(key, m.get("rear_winches"))
        if len(winch_specs) > len(CARRIERS):
            raise SystemExit(f"  {key}: {len(winch_specs)} rear winches listed, but the game has only {len(CARRIERS)} "
                             "rear winch slots (Crane0-Crane2; Winch0 is the front winch)")
        native_cranes = set(v.get("crane_sockets") or [])
        for (slot, mesh, _, sock), (pos, rot) in zip(CARRIERS, winch_specs):
            if slot in native_cranes:
                raise SystemExit(f"  {key}: the vehicle already has a {slot} winch socket of its own "
                                 f"({sorted(native_cranes)}), so a mounted winch there would replace it")
            used.add(slot)
            # The holder turns about its own origin, so the socket offset turns with it:
            # place the holder at pos - rot(sock) and the socket -- the winch -- lands on pos.
            off = rotate(sock, rot)
            op = ["vehicle-mesh-component", "--name", "WinchMount" + slot[-1], "--mesh", "/Game/" + mesh,
                  "--parent", "Mesh", "--loc", fmt([pos[i] - off[i] for i in range(3)]),
                  "--rot", fmt(rot),
                  "--sample", "UnHookLever_GEN_VARIABLE"]
            if not v["carrier_template"]:
                op += ["--sample-from", DONOR_BP]
            # Carrier mesh + Crane0 socket only -- do NOT write the row's
            # Parts[CraneN]=... entry, so the truck spawns with the socket
            # present but no factory-fitted winch. The player picks a winch
            # part from inventory and fits it manually.
            ops.append(op + ["--weld-ghost", "--hidden"])
            lines.append(f"winch         {slot} ({fmt(pos)}) rot {fmt(rot)}")
        util_specs = parse_points(key, m.get("utility"))
        if m.get("queries_only"):
            # Probe-4 path: declare every utility slot via the row's
            # SlotSupportedPartsQueries map only, with NO SCS components
            # constructed on the BP. Reclaim the BP's slots so the SCS tree
            # carries zero utility components and the queries map is the
            # sole utility declaration. Probe 4 showed this doesn't bypass
            # the cap (it produces 0 visible slots, not more), but the
            # machinery is left in place for future re-tests.
            if v["utility_slots"]:
                for slot in v["utility_slots"]:
                    ops.append(["remove-scs-by-slot", "--slot", slot])
                    lines.append(f"reclaim       {slot} (BP component, queries-only)")
            n = m.get("queries_count", 30)
            slots = [f"Utility{i}" for i in range(n)]
            queries = ";".join(f"{s}=none:VehiclePart.VehicleKeySpecific" for s in slots)
            tables.setdefault(v["table"], []).append(
                ["add-slot-queries", "--row", v["row"], "--add", queries])
            lines.append(f"queries_only  {n} entries on {v['table']}/{v['row']}")
        elif util_specs:
            taken = (set(v["utility_slots"]) | {s for s in v["fitted"] if s.startswith("Utility")}
                     | set(v.get("utility_sockets") or []))
            # EMTVehiclePartSlot ends at Utility9 (Utility0..Utility9, then UtilityMax): the
            # game has 10 utility slots, and a "Utility10" would name a slot that does not exist.
            free = [f"Utility{i}" for i in range(10) if f"Utility{i}" not in taken]
            if len(util_specs) > len(free):
                raise SystemExit(f"  {key}: {len(util_specs)} utility points, but the game has only 10 utility slots "
                                 f"(Utility0-Utility9) and this vehicle already uses {sorted(taken)} -- "
                                 f"{len(free)} left: {free}")
            ops.append(["vehicle-utility-slot", "--parent", "Body", "--add",
                        ";".join(f"{free[i]}:{fmt(p)}:{fmt(r)}" for i, (p, r) in enumerate(util_specs))])
            lines.append("utility       " + "  ".join(
                f"{free[i]} ({fmt(p)}) rot {fmt(r)}" for i, (p, r) in enumerate(util_specs)))
        if ops:
            assets.append({"asset": v["blueprint"], "from": bp_from, "blueprint": True, "ops": ops})
            report.append(f"  {key}  [row {v['row']}, {v['table']}]")
            report += ["      " + x for x in lines]
    for slot, mesh, cooked, _ in CARRIERS:
        if slot in used and cooked != slot:
            assets.insert(0, {"asset": mesh, "from": "vanilla",
                              "ops": [["rename-mesh-socket", "--from", cooked, "--to", slot]]})
    for table, ops in tables.items():
        assets.append({"asset": f"DataAsset/Vehicles/{table}", "from": table_from, "ops": ops})

    # Tanker fuel pumps, merged in from vehicles_tankers.json. A vehicle already carrying
    # mounts gets the pump ops appended to its existing entry -- two entries for one file
    # would each build from the source and the second would throw the first away.
    bp_ops, tbl_ops = tanker_ops(vehicles)
    by_rel = {a["asset"]: a for a in assets}
    for rel, ops in bp_ops.items():
        if rel in by_rel:
            by_rel[rel]["ops"] = (by_rel[rel].get("ops") or []) + ops
            report.append(f"      fuel pump    (on top of this vehicle's mounts)")
        else:
            assets.append({"asset": rel, "from": bp_from, "blueprint": True, "ops": ops})
            report.append(f"  {rel.rsplit('/', 1)[-1]}  [fuel pump only]")
    for rel, ops in tbl_ops.items():
        if rel in by_rel:
            by_rel[rel]["ops"] = (by_rel[rel].get("ops") or []) + ops
        else:
            assets.append({"asset": rel, "from": table_from, "ops": ops})
    if tbl_ops:
        report.append(f"  bHasFuelPump on {sum(len(o) for o in tbl_ops.values())} row(s) in "
                      + ", ".join(sorted(r.rsplit("/", 1)[-1] for r in tbl_ops)))
    # Capitalist Economy, absorbed rather than compat'd (see compats.json "absorb").
    absorb = json.loads(COMPATS.read_text(encoding="utf-8-sig")).get("absorb") or {}
    if absorb.get("bulk_economy"):
        for a in assets:
            if a["asset"].startswith("DataAsset/Vehicles/"):
                a.setdefault("ops", []).append(["vehicle-bulk-economy"])
        report.append("  bulk economy  taxi/limo/bus, AI usage 0.25/0.4, unlocks, on every table row")
    dv = absorb.get("dump_volume") or {}
    if dv:
        by_rel = {a["asset"]: a for a in assets}
        hit = [r for r in dv if r in by_rel]
        for rel in hit:
            by_rel[rel].setdefault("ops", []).append(
                ["set-component-props", "--owns", "DumpVolume",
                 "--float", f"DumpVolume={dv[rel]:g}"])
        report.append(f"  dump volume   boosted on {len(hit)} vehicle(s) we ship")

    return assets, report


def post_tables(stage: Path) -> None:
    """Whole vehicle tables in the stage -> our own Vehicles_VehicleLabs (see tables.py)."""
    print("  own table (changed rows only, front bumpers removable):")
    n = tables.own_table(stage, lab.VANILLA, lab.DATA / "tables_work")
    print(f"  {tables.PACKAGE.rsplit('/', 1)[1]}: {n} rows, plus our own Vehicles composite")


def main() -> int:
    if "--remove" in sys.argv:
        return lab.remove()
    ship = "--ship" in sys.argv
    if not CATALOG.is_file():
        print("  catalog.json missing -- run: python vehicle_mod/catalog.py")
        return 1
    mounts = json.loads(MOUNTS.read_text(encoding="utf-8-sig"))
    # Probe flag: enable queries-only mode for one vehicle, in-memory only.
    # Format: --probe-queries-only=<row>:<count>. e.g.,
    #     --probe-queries-only=Longhorn_Semi:30
    # sets queries_only=True and queries_count=30 for that row without
    # touching mounts.json on disk.
    argv = sys.argv[:]
    for arg in list(argv):
        if arg.startswith("--probe-queries-only="):
            spec = arg.split("=", 1)[1]
            row_name, _, count_s = spec.partition(":")
            count = int(count_s) if count_s else 30
            if row_name not in mounts["vehicles"]:
                print(f"  probe: row '{row_name}' not in mounts.json vehicles")
                return 1
            mounts["vehicles"][row_name]["queries_only"] = True
            mounts["vehicles"][row_name]["queries_count"] = count
            argv.remove(arg)
            print(f"  PROBE: {row_name} -> queries_only mode, {count} entries (mounts.json untouched on disk)")
    vehicles = json.loads(CATALOG.read_text(encoding="utf-8-sig"))["vehicles"]
    fresh = "--fresh" in sys.argv
    if not ship:
        assets, report = plan(mounts, vehicles, None)
        print("TEST build (on top of your install):")
        print("\n".join(report))
        print()
        return 0 if lab.build({"assets": assets}, deploy=True, fresh=fresh, post=post_tables) else 1
    return ship_all(mounts, vehicles, fresh)


def ship_all(mounts: dict, vehicles: list[dict], fresh: bool) -> int:
    """One zip per variant in compats.json: the base, plus a compat per mod we share files
       with. A compat ships ONLY those shared files, rebuilt on that mod's copy, at a higher
       patch index -- so it stacks on the base instead of replacing it."""
    name = mounts.get("mod_name", "VehicleLabs")
    cfg = json.loads(COMPATS.read_text(encoding="utf-8-sig"))
    ship_dir = DOWNLOADS / name
    ship_dir.mkdir(parents=True, exist_ok=True)
    built: dict[str, Path] = {}
    plans: dict[str, list] = {}
    for suffix, var in cfg["variants"].items():
        label = name + (f"_{suffix}" if suffix else "")
        pak_name = var["pak"]
        # no layers: built on the stock game alone
        assets, report = plan(mounts, vehicles, "only:" + "|".join(var["layers"]) if var["layers"] else "vanilla")
        shared = var.get("only_shared_with")
        if shared:
            assets, report = only_shared(assets, shared)
        elif shared is not None:          # [] == ships nothing from mounts.json, only its extras
            assets, report = [], []
        for e in resolve_paks(var.get("extra") or []):  # already in lab's asset shape
            assets.append(e)
            report.append(f"  {e['asset']}   <- extra ({len(e.get('ops') or [])} op)")
        print(f"SHIP build {label}  (on top of: {', '.join(var['layers'])})")
        print("\n".join(report))
        for pak, rels in sorted(unlisted_overlaps(assets, var["layers"]).items()):
            names = ", ".join(sorted({r.rsplit("/", 1)[-1] for r in rels}))
            print(f"  note: a player with {pak} loses its {names} (this variant is not built on it)")
        print()
        # Each variant keeps its own stage: the same assets built from different sources would
        # otherwise invalidate each other's cache on every run.
        pak = lab.build({"assets": assets}, deploy=False, pak_name=pak_name,
                        name=f"{lab.NAME}_Ship{suffix}", fresh=fresh, post=post_tables)
        if not pak:
            return 1
        built[suffix] = pak
        plans[suffix] = assets
        zpath = ship_dir / f"{label}.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(pak, pak.name)
            z.writestr("INSTALL.txt", install_note(label, var, pak.name))
            if README.is_file():
                z.write(README, "README.md")
        print(f"  shipped {zpath}  ({zpath.stat().st_size:,} bytes)\n")
    # Sweep zips for variants that no longer exist, so the folder is never a mix of this
    # release and an older variant set -- these get handed to people.
    keep = {f"{name}{'_' + s if s else ''}.zip" for s in cfg["variants"]}
    for old_zip in ship_dir.glob("*.zip"):
        if old_zip.name not in keep:
            old_zip.unlink()
            print(f"  removed {old_zip.name} (no such variant any more)")
    (ship_dir / "INSTALL-WHICH.txt").write_text(which_one(name, cfg), encoding="utf-8")
    print(f"  {len(cfg['variants'])} zips in {ship_dir}: the base, plus a compat per mod")
    print("  the base is always installed; a compat goes NEXT TO it, never instead of it")
    return install(cfg, built, name, plans) if "--install" in sys.argv else 0


def install(cfg: dict, built: dict[str, Path], name: str, plan_of: dict[str, list]) -> int:
    """Put the base in Paks, plus every compat whose mods are actually installed here. The
       test pak goes first: it ships the same files at a higher patch index, so it would mask
       what we just installed. Stale paks of ours under other names go too."""
    low = [p.name.lower() for p in lab.installed()]
    wanted = {s: v for s, v in cfg["variants"].items()
              if not s or all(any(x.lower() in n for n in low) for x in v["layers"])}
    # Variants shipping the same FILES are alternatives, not a stack -- the island ones all
    # carry the three tables. Keep the most specific of each such group.
    # Rank by FIT, not by layer count: the variant that leaves the fewest installed mods
    # reverted wins its group. Two island variants ship the same three tables with the same
    # number of layers, and counting layers kept whichever came first in the file.
    def misfit(suffix):
        return sum(len(v) for v in unlisted_overlaps(plan_of[suffix],
                                                     wanted[suffix]["layers"]).values())
    groups: dict[frozenset, str] = {}
    for suffix, var in wanted.items():
        files = frozenset(a["asset"] for a in plan_of[suffix])
        best = groups.get(files)
        if best is None or (misfit(suffix), -len(var["layers"])) < (misfit(best), -len(wanted[best]["layers"])):
            groups[files] = suffix
    wanted = {s: v for s, v in wanted.items() if s in set(groups.values())}

    # Judge the STACK, not each pak alone: a file the base ships badly is fine if a compat
    # we are also installing out-ranks it there. For every file, find which of our paks wins
    # it, and require THAT variant to be built on every installed pak shipping the same file.
    key = lambda n: (lab.index_of(lab.PAKS / n), n.lower())
    owner: dict[str, str] = {}
    for suffix, assets in ((s, plan_of[s]) for s in wanted):
        for a in assets:
            rel = a["asset"]
            if rel not in owner or key(wanted[suffix]["pak"]) > key(wanted[owner[rel]]["pak"]):
                owner[rel] = suffix
    # A variant every file of which is owned by another one is fully shadowed: it would sit in
    # Paks doing nothing. Drop it rather than hand the user a pak that cannot matter.
    for suffix in [s for s in wanted if s and all(o != s for o in owner.values())]:
        del wanted[suffix]

    bad: dict[str, set] = {}
    for rel, suffix in owner.items():
        for pak in unlisted_overlaps([{"asset": rel}], wanted[suffix]["layers"]):
            bad.setdefault(pak, set()).add(rel.rsplit("/", 1)[-1])
    if bad:
        print("  --install: this stack would revert mods you have installed.")
        for pak, rels in sorted(bad.items()):
            print(f"      {pak}: {', '.join(sorted(rels))}")
        print("      Run  python build.py  instead: the local build layers every pak you have")
        print("      and deploys above all of them. The zips are for other people.")
        return 1
    if lab.remove():                                  # the lab pak outranks a shipped one
        return 1
    keep = {v["pak"] for s, v in wanted.items()}
    for old_pak in lab.PAKS.glob("*_P.pak"):          # earlier names of this mod, incl. VehicleMounts
        if ("vehiclemounts" in old_pak.name.lower() or name.lower() in old_pak.name.lower())                 and old_pak.name not in keep:
            old_pak.unlink()
            print(f"  removed {old_pak.name} (superseded)")
    for suffix, var in wanted.items():
        shutil.copy2(built[suffix], lab.PAKS / var["pak"])
        print(f"  installed {var['pak']}"
              + (f"   [compat: {suffix}]" if suffix else "   [base]"))
    skipped = [s for s in cfg["variants"] if s and s not in wanted]
    if skipped:
        print(f"  not installed (their mods are not here): {', '.join(skipped)}")
    return 0


def only_shared(assets: list[dict], pak_part) -> tuple[list[dict], list[str]]:
    """A compat ships only what it and that mod both have. Everything else is already in the
       base pak and identical there, so re-shipping it would just be two copies to keep in step."""
    parts = [pak_part] if isinstance(pak_part, str) else list(pak_part)
    paks = [p for p in lab.installed() if any(x.lower() in p.name.lower() for x in parts)]
    if not paks:
        raise SystemExit(f"  compat: no installed pak matches {parts!r}")
    keep, report = [], []
    for a in assets:
        rel = a["asset"].strip("/")
        if any((lab.UNPACKED / p.stem / "MotorTown" / "Content" / (rel + ".uasset")).is_file()
               for p in paks):
            keep.append(a)
            report.append(f"  {rel}")
    if not keep:
        raise SystemExit(f"  compat: nothing is shared with {parts} -- it needs no compat")
    return keep, [f"  {len(keep)} shared file(s), rebuilt on {paks[0].name}:"] + report


def unlisted_overlaps(assets: list[dict], layers: list[str]) -> dict[str, list[str]]:
    """Installed paks that ship a file this variant also ships but does NOT build from.

    Our pak carries a patch index, so it wins -- which silently REVERTS whatever that
    pak did to the file. For a mod we chose not to layer that is a known trade-off; for
    one of our own Arini paks it is a bug (shipping Crany from vanilla would throw away
    the island's joint crane), so that one stops the build.
    """
    # Paks whose changes we reproduce ourselves: sharing a file with them is not a conflict,
    # because both copies end up with the same values. test_absorb.py is what keeps that true.
    absorbed = (json.loads(COMPATS.read_text(encoding="utf-8-sig")).get("absorb") or {}).get("paks") or []
    ships = lambda pak, rel: (lab.UNPACKED / pak.stem / "MotorTown" / "Content"
                              / (rel + ".uasset")).is_file()
    key = lambda pak: (lab.index_of(pak), pak.name.lower())
    out: dict[str, list[str]] = {}
    for a in assets:
        rel = a["asset"].strip("/")
        mine = [p for p in lab.installed()
                if any(x.lower() in p.name.lower() for x in layers) and ships(p, rel)]
        # A pak this variant IS built on already out-ranks the one we would "lose": its copy
        # was built on that copy, so the content is in ours transitively. Warning about it
        # would flag the island base against its own compat, which supersedes it anyway.
        covered = max((key(p) for p in mine), default=None)
        for pak in lab.installed():
            low = pak.name.lower()
            if (any(x.lower() in low for x in layers) or "majas" in low
                    or any(a.lower() in low for a in absorbed) or not ships(pak, rel)):
                continue
            if covered and key(pak) < covered:
                continue
            out.setdefault(pak.name, []).append(rel)
    return out


def worldmap_args(pak_part: str) -> list[str]:
    """The minimap framing another pak sets, read from its GameResource at build time.

    DriveMaps[0].WorldMap holds the centre and size the in-game map is drawn with. The island
    moves both; a mod shipping a vanilla-derived GameResource and winning the file puts them
    back, which draws the island's own map texture at the wrong place. Read rather than
    hardcoded, so a change on the island's side travels on the next build.
    """
    hit = [p for p in lab.installed() if pak_part.lower() in p.name.lower()]
    if not hit:
        raise SystemExit(f"  extra: no installed pak matches {pak_part!r}")
    gr = lab.UNPACKED / hit[0].stem / "MotorTown" / "Content" / "DataAsset" / "GameResource.uasset"
    out = subprocess.run([str(lab.INJECTOR), "inspect-export", "--cell", str(gr), "--mappings",
                          str(lab.MAPPINGS), "--limit", "999", "--deep"],
                         capture_output=True, text=True).stdout
    loc = re.search(r"WorldMapLocation: \((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)", out)
    size = re.search(r"WorldMapSize: ([\d.]+)", out)
    if not loc or not size:
        raise SystemExit(f"  extra: no WorldMap settings in {hit[0].name}")
    return ["--center-x", f"{float(loc.group(1)):.0f}", "--center-y", f"{float(loc.group(2)):.0f}",
            "--size", f"{float(size.group(1)):.0f}"]


def added_parent_tables(pak_part: str, rel: str) -> str:
    """The parent tables a pak's copy of a composite adds over vanilla, as --add wants them.

    Read rather than listed, so a mod's version bump needs no edit here: Overlord HX8 1.0.1
    carries the same eight parts tables as 1.0.0, but the next one may not.
    """
    hit = [p for p in lab.installed() if pak_part.lower() in p.name.lower()]
    if not hit:
        raise SystemExit(f"  extra: no installed pak matches {pak_part!r}")
    theirs = lab.UNPACKED / hit[0].stem / "MotorTown" / "Content" / (rel + ".uasset")

    def tables(f):
        out = subprocess.run([str(lab.INJECTOR), "inspect-imports", "--cell", str(f),
                              "--mappings", str(lab.MAPPINGS)], capture_output=True, text=True).stdout
        imports = {int(m.group(1)): (m.group(2), int(m.group(3))) for m in
                   re.finditer(r"^\s*(-\d+):\s+(\S+)\s+\(class=[^,]+, outer=(-?\d+)\)", out, re.M)}
        found = {}
        for idx, (name, outer) in imports.items():
            if re.search(rf"^\s*{idx}:\s+\S+\s+\(class=DataTable", out, re.M):
                pkg = imports.get(outer, ("", 0))[0]
                if pkg.startswith("/Game/"):
                    found[name] = pkg
        return found

    van = tables(lab.VANILLA / (rel + ".uasset"))
    new = tables(theirs)
    add = sorted(p for n, p in new.items() if n not in van)
    if not add:
        raise SystemExit(f"  extra: {hit[0].name} adds no parent table to {rel}")
    print(f"      {len(add)} parent table(s) read from {hit[0].name}")
    return ",".join(add)


def resolve_paks(extra: list[dict]) -> list[dict]:
    """{pak:NAME} in an op -> that installed pak's unpacked Content dir. Written in the config
       as a name because the path is this machine's, not the mod's."""
    import copy
    out = copy.deepcopy(extra)
    for e in out:
        for op in e.get("ops") or []:
            for i, arg in reversed(list(enumerate(op))):
                if arg.startswith("{parents:"):
                    pak, _, rel = arg[len("{parents:"):-1].partition("|")
                    op[i] = added_parent_tables(pak, rel)
                    continue
                if arg.startswith("{worldmap:"):
                    op[i:i + 1] = worldmap_args(arg[len("{worldmap:"):-1])
                    continue
                if "{pak:" not in arg:
                    continue
                name = arg.split("{pak:", 1)[1].split("}", 1)[0]
                hit = [p for p in lab.installed() if name.lower() in p.name.lower()]
                if not hit:
                    raise SystemExit(f"  extra: no installed pak matches {name!r}")
                root = lab.UNPACKED / hit[0].stem / "MotorTown" / "Content"
                op[i] = arg.replace("{pak:" + name + "}", str(root))
    return out


def install_note(label: str, var: dict, pak_name: str) -> str:
    """The one file someone who downloads a zip actually has to read."""
    req = var.get("requires") or []
    return "\n".join([
        label, "=" * len(label), "",
        var.get("note", ""), "",
        "Built to sit with:" if req else "Built on the stock game alone.",
        *[f"  - {r}" for r in req], "",
        "Install",
        f"  Drop {pak_name} into:",
        r"    <Steam>\steamapps\common\Motor Town\MotorTown\Content\Paks", "",
        "  A compat pak goes NEXT TO the base pak, never instead of it: it re-ships",
        "  only the few vehicles it and that mod share, and outranks the base there.",
        "  To uninstall, delete the file. Nothing is written anywhere else.", "",
        "What it does",
        "  Adds rear winch slots and utility mount points to trucks. Fit the winches",
        "  yourself from your inventory -- none are fitted at the factory.", "",
        "  Front bumpers can be uninstalled on every vehicle, like spoilers. Tankers",
        "  get a fuel pump.", "",
        "What it changes",
        "  One file per vehicle it mounts, plus its own vehicle table",
        "  (Vehicles_VehicleLabs) holding only the rows it changes. Inside each vehicle",
        "  it only ADDS components, so it overwrites no value another mod tunes. It",
        "  does ship the whole blueprint, so a mod shipping the same vehicle file",
        "  needs a compat.", ""])


def which_one(name: str, cfg: dict) -> str:
    rows = []
    for suffix, var in cfg["variants"].items():
        rows += [f"{name}{'_' + suffix if suffix else ''}.zip",
                 "    for: " + (", ".join(var.get("requires") or []) or "the stock game"),
                 "    " + var.get("note", ""), ""]
    return """\n""".join(["Which zips?", "",
                       "Always install the base. Add a compat only if you run the mod it names;",
                       "a compat sits NEXT TO the base, not instead of it.", "", *rows])


if __name__ == "__main__":
    raise SystemExit(main())
