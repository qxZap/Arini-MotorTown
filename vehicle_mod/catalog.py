#!/usr/bin/env python3
"""catalog.py -- every vehicle the game ships, with the paths a mounts build needs.

    python D:\\MTLiveMap\\vehicle_mod\\catalog.py      (a minute or two; re-run after a game update)

Writes catalog.json (for build.py) and catalog.md (for reading) next to this file. Read from the VANILLA game, plus which installed mods
override each blueprint, so it describes the base every mounts build starts from.

Per vehicle row:
    row, table, name       the row key, its table, and the vehicle's class name ("Hana" for row "1")
    type, truck_class, hidden
    in_vanilla_game        false for rows only the island build makes reachable (Vehicles_Deprecated)
    blueprint, body_mesh   Content-relative paths without extension
    bounds                 the body's COLLISION box in body space, cm:
                           x [rear, front], y [left, right], z [bottom, top]
    utility_slots          utility slots the blueprint already declares as components
    fitted                 slot -> part fitted at the factory (Utility*, Crane*, Winch* only)
    carrier_template       true when the blueprint has UnHookLever_GEN_VARIABLE to clone a carrier from
    overridden_by          installed mods shipping their own copy of the blueprint
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mt_paths import MAPPINGS  # noqa: E402

HERE = Path(__file__).resolve().parent
VANILLA = Path(r"D:\MTLiveMap\vanilla_extract\MotorTown\Content")
UNPACKED = Path(r"D:\MTVehicleLab\unpacked")
INJECTOR = Path(r"D:\MTLiveMap\MTBPInjector\bin\Release\net8.0\MTBPInjector.exe")


def inj(*args: str, cap: bool = False) -> str:
    env = dict(os.environ, MTMI_DUMP_CAP="99") if cap else None
    r = subprocess.run([str(INJECTOR), *args, "--mappings", str(MAPPINGS)],
                       capture_output=True, text=True, env=env)
    return r.stdout.replace("\r", "")


def live_tables() -> list[str]:
    """Parents of the vanilla Vehicles composite -- the tables the untouched game reads."""
    out = inj("inspect-imports", "--cell", str(VANILLA / "DataAsset/Vehicles/Vehicles.uasset"))
    return sorted(set(re.findall(r"^\s*-\d+:\s+(Vehicles_\w+)\s+\(class=DataTable", out, re.M)))


def all_tables() -> list[str]:
    """Every vehicle table except Vehicles_Test (a duplicate scratch table). Includes
    Vehicles_Deprecated: the island build adds it to the composite, which is how Crany is reachable."""
    return sorted(f.stem for f in (VANILLA / "DataAsset/Vehicles").glob("Vehicles_*.uasset")
                  if f.stem != "Vehicles_Test")


def table_rows(table: str) -> list[dict]:
    f = VANILLA / "DataAsset/Vehicles" / f"{table}.uasset"
    rows = {}
    for line in inj("dump-table", "--uasset", str(f), "--fields",
                    "VehicleClass,VehicleType,TruckClass,bHidden").splitlines():
        p = line.split("\t")
        if len(p) >= 5 and p[1].startswith("/Game/"):
            rows[p[0]] = dict(row=p[0], table=table, cls=p[1], type=p[2], truck_class=p[3],
                              hidden=p[4] == "1")
    for line in inj("dump-table", "--uasset", str(f), "--fields", "Parts", cap=True).splitlines():
        p = line.split("\t", 1)
        if p[0] in rows and len(p) > 1:
            rows[p[0]]["fitted"] = dict(re.findall(
                r"EMTVehiclePartSlot::((?:Utility|Crane|Winch)\d) -> ([A-Za-z0-9_]+)", p[1]))
    return list(rows.values())


NUM = r"(-?[\d.]+(?:E[-+]?\d+)?)"


def collision_box(mesh: Path) -> dict | None:
    """The mesh's collision box: every box primitive and convex hull vertex.

    Cooked render bounds are not readable here; collision is, and it is what a winch
    would hit. ponytail: box rotations, convex transforms and spheres/capsules are
    ignored -- vehicle bodies use none of them; add them if a body reads oddly small.
    """
    if not mesh.is_file():
        return None
    t = inj("inspect-export", "--cell", str(mesh), "--deep", "--array-limit", "100000")
    lo, hi = [1e9] * 3, [-1e9] * 3

    def add(p):
        for i in range(3):
            lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
    for blk in t.split("Struct KBoxElem")[1:]:
        c = re.search(rf"Center: \({NUM}, {NUM}, {NUM}\)", blk)
        size = [re.search(rf"(?m)^\s+{k}: {NUM}$", blk) for k in "XYZ"]
        if not c or not all(size):
            continue
        c, size = [float(x) for x in c.groups()], [float(s.group(1)) for s in size]
        add([c[i] - size[i] / 2 for i in range(3)])
        add([c[i] + size[i] / 2 for i in range(3)])
    for m in re.finditer(rf"^\s+\d+: \({NUM}, {NUM}, {NUM}\)", t, re.M):
        add([float(x) for x in m.groups()])
    if lo[0] > hi[0]:
        return None
    return {k: [round(lo[i], 1), round(hi[i], 1)] for i, k in enumerate("xyz")}


def blueprint_info(cls: str) -> dict:
    rel = cls[len("/Game/"):]
    bp = VANILLA / (rel + ".uasset")
    info = dict(blueprint=rel, body_mesh=None, bounds=None, utility_slots=[],
                carrier_template=False, overridden_by=[])
    if UNPACKED.is_dir():
        info["overridden_by"] = sorted(d.name for d in UNPACKED.iterdir()
                                       if (d / "MotorTown" / "Content" / (rel + ".uasset")).is_file())
    if not bp.is_file():
        info["blueprint"] = None
        return info
    full = inj("inspect-export", "--cell", str(bp), "--limit", "999")
    info["carrier_template"] = "UnHookLever_GEN_VARIABLE" in full
    info["utility_slots"] = sorted(set(re.findall(r"prop: PartSlot \(EnumPropertyData\) = (Utility\d)", full)))
    mesh = inj("inspect-export", "--cell", str(bp), "--name", "Mesh", "--deep")
    sm = re.search(r"StaticMesh: -> (-\d+)", mesh)
    if not sm:
        return info
    imps = inj("inspect-imports", "--cell", str(bp))
    imp = {int(m.group(1)): (m.group(2), int(m.group(3)))
           for m in re.finditer(r"^\s*(-\d+):\s+(\S+)\s+\(class=[^,]+, outer=(-?\d+)\)", imps, re.M)}
    name, outer = imp.get(int(sm.group(1)), (None, 0))
    pkg = imp.get(outer, (None, 0))[0]
    if not (pkg and pkg.startswith("/Game/")):
        return info
    info["body_mesh"] = pkg[len("/Game/"):]
    info["bounds"] = collision_box(VANILLA / (info["body_mesh"] + ".uasset"))
    return info


def write_md(vehicles: list[dict]) -> Path:
    """catalog.md: the same list for reading -- one table per vehicle table."""
    out = ["# Vehicle catalog", "",
           "Generated by catalog.py from the vanilla game. Key = what to write in mounts.json.",
           "Rear/front = the body's collision box along X (cm). Atlas bodies are only the cab.", ""]
    for table in sorted({v["table"] for v in vehicles}):
        out += [f"## {table}", "",
                "| Key | Name | Type | Blueprint | Body mesh | Rear | Front | Utility slots | Overridden by |",
                "|---|---|---|---|---|---|---|---|---|"]
        for v in (v for v in vehicles if v["table"] == table):
            b = v["bounds"] or {}
            rear, front = (b["x"] if b else ("", ""))
            util = ", ".join(sorted(set(v["utility_slots"]) | {k for k in v["fitted"] if k.startswith("Utility")}))
            out.append(f'| {v["row"]} | {v["name"]} | {v["type"]} | {v["blueprint"] or ""} | {v["body_mesh"] or ""} '
                       f'| {rear} | {front} | {util} | {", ".join(v["overridden_by"])} |')
        out.append("")
    path = HERE / "catalog.md"
    path.write_text(chr(10).join(out), encoding="utf-8")
    return path


def main() -> int:
    live, tables = set(live_tables()), all_tables()
    rows = [r for t in tables for r in table_rows(t)]
    classes = sorted({r["cls"] for r in rows})
    print(f"  {len(rows)} vehicle rows in {len(tables)} live tables, {len(classes)} blueprints -- scanning")
    with ThreadPoolExecutor(max_workers=8) as pool:
        infos = dict(zip(classes, pool.map(blueprint_info, classes)))
    vehicles = []
    for r in sorted(rows, key=lambda r: (r["table"], r["row"])):
        i = infos[r["cls"]]
        vehicles.append(dict(row=r["row"], table=r["table"], name=r["cls"].rsplit("/", 1)[1],
                             type=r["type"], truck_class=r["truck_class"], hidden=r["hidden"],
                             in_vanilla_game=r["table"] in live,
                             blueprint=i["blueprint"], body_mesh=i["body_mesh"], bounds=i["bounds"],
                             utility_slots=i["utility_slots"], fitted=r.get("fitted", {}),
                             carrier_template=i["carrier_template"], overridden_by=i["overridden_by"]))
    out = HERE / "catalog.json"
    out.write_text(json.dumps({"_": "Generated by catalog.py from the vanilla game. Do not edit -- re-run it.",
                               "vehicles": vehicles}, indent=1), encoding="utf-8")
    write_md(vehicles)
    missing = [v["row"] for v in vehicles if not v["body_mesh"]]
    print(f"  wrote {out}  ({len(vehicles)} vehicles; {len(missing)} without a readable body mesh)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
