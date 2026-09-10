#!/usr/bin/env python3
"""build.py -- the vehicle mounts mod, built from mounts.json.

    python build.py            test: build ONE pak on top of your install and deploy it
    python build.py --ship     ship: build the mod from vanilla + Majas Trailerworks, zip it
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
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab  # noqa: E402

MOUNTS = HERE / "mounts.json"
CATALOG = HERE / "catalog.json"
README = HERE / "README.md"
SHIP_DIR = Path.home() / "Downloads" / "VehicleMounts"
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


def winch_points(key: str, w) -> list[list[float]]:
    """rear_winches as a list of points: [x,y,z] is one winch, [[x,y,z], ...] several."""
    if not w:
        return []
    points = [w] if not isinstance(w[0], list) else w
    for p in points:
        if len(p) != 3 or not all(isinstance(x, (int, float)) for x in p):
            raise SystemExit(f"  {key}: rear_winches point {p} is not [x, y, z]")
    if len(points) > len(CARRIERS):
        raise SystemExit(f"  {key}: {len(points)} rear winches listed, but the game has only {len(CARRIERS)} "
                         "rear winch slots (Crane0-Crane2; Winch0 is the front winch)")
    return points


def plan(mounts: dict, vehicles: list[dict], ship: bool) -> tuple[list[dict], list[str]]:
    part = mounts.get("winch_part", "Winch_01")
    bp_from, table_from = ("ship", "ship") if ship else ("third-party", "loaded")
    assets, tables, report, used = [], {}, [], set()
    for key, m in (mounts.get("vehicles") or {}).items():
        if key.startswith("_") or not isinstance(m, dict) or m.get("off"):
            continue
        v = find_vehicle(key, vehicles)
        if not v["blueprint"]:
            raise SystemExit(f"  {key}: catalog has no blueprint for row {v['row']}")
        ops, lines, fits = [], [], []
        for (slot, mesh, _, sock), p in zip(CARRIERS, winch_points(key, m.get("rear_winches"))):
            used.add(slot)
            op = ["vehicle-mesh-component", "--name", "WinchMount" + slot[-1], "--mesh", "/Game/" + mesh,
                  "--parent", "Mesh", "--loc", fmt([p[i] - sock[i] for i in range(3)]), "--rot", "0,0,0",
                  "--sample", "UnHookLever_GEN_VARIABLE"]
            if not v["carrier_template"]:
                op += ["--sample-from", DONOR_BP]
            ops.append(op + ["--weld-ghost", "--hidden"])
            fits.append(f"EMTVehiclePartSlot::{slot}={part}")
            lines.append(f"winch         {slot} ({fmt(p)})")
        if fits:
            tables.setdefault(v["table"], []).append(
                ["edit-row-map", "--row", v["row"], "--field", "Parts", "--set", ";".join(fits)])
        util = m.get("utility") or []
        if util:
            taken = set(v["utility_slots"]) | {s for s in v["fitted"] if s.startswith("Utility")}
            free = [f"Utility{i}" for i in range(10) if f"Utility{i}" not in taken]
            if len(util) > len(free):
                raise SystemExit(f"  {key}: {len(util)} utility points but only {len(free)} free slots {free}")
            ops.append(["vehicle-utility-slot", "--parent", "Body", "--add",
                        ";".join(f"{free[i]}:{fmt(p)}" for i, p in enumerate(util))])
            lines.append("utility       " + "  ".join(f"{free[i]} ({fmt(p)})" for i, p in enumerate(util)))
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
    return assets, report


def main() -> int:
    if "--remove" in sys.argv:
        return lab.remove()
    ship = "--ship" in sys.argv
    if not CATALOG.is_file():
        print("  catalog.json missing -- run: python vehicle_mod/catalog.py")
        return 1
    mounts = json.loads(MOUNTS.read_text(encoding="utf-8"))
    vehicles = json.loads(CATALOG.read_text(encoding="utf-8"))["vehicles"]
    assets, report = plan(mounts, vehicles, ship)
    print(("SHIP build (vanilla + Majas Trailerworks)" if ship else "TEST build (on top of your install)") + ":")
    print("\n".join(report))
    print()
    if not ship:
        return 0 if lab.build({"assets": assets}, deploy=True) else 1
    name = mounts.get("mod_name", "VehicleMounts")
    pak = lab.build({"assets": assets}, deploy=False, pak_name=f"zzzzzz_{name}_1_P.pak")
    if not pak:
        return 1
    SHIP_DIR.mkdir(parents=True, exist_ok=True)
    zpath = SHIP_DIR / f"{name}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(pak, pak.name)
        if README.is_file():
            z.write(README, "README.md")
    print(f"\n  shipped {zpath}  ({zpath.stat().st_size:,} bytes) -- NOT deployed; compats come later")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
