#!/usr/bin/env python3
"""One table per composite for the Biceps mod (later "DC, Director's Cut"; the user keeps Biceps).

    python dc_tables.py          merge into Biceps_P after the individual builds
    python dc_tables.py demo     self-check

Run after build_vehicles.py (+ unlock), biceps_parts.py, pack_wheels.py and pack_characters.py:
  Vehicles      Vehicles_Biceps  <- Vehicles_Biceps + Vehicles_ZapBikes (bike rows come from Zero's table)
  VehicleParts  VehicleParts_Biceps <- VehicleParts_Biceps + PackWheels_P's VehicleParts_PackWheels
  meshes        PackWheels_P DC/Wheels -> Biceps_P
CharacterBodyParts_Biceps is written straight into Biceps_P by pack_characters.py.
Row names never change: saves key vehicles and parts by row name. MoreTuning's combine() grafts each
source's imports into the first, so rows from different vanilla tables share one asset.
"""
import os
import shutil
import sys

sys.path.insert(0, r"D:\MT\MoreTuning\Rebase")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "Biceps_P", "MotorTown", "Content")
WHEELS_MOD = os.path.join(HERE, "PackWheels_P", "MotorTown", "Content")
MERGES = [
    ("/Game/DataAsset/Vehicles/Vehicles_Biceps",
     [os.path.join(MOD, "DataAsset", "Vehicles", "Vehicles_Biceps.uasset"),
      os.path.join(MOD, "DataAsset", "Vehicles", "Vehicles_ZapBikes.uasset")]),
    ("/Game/DataAsset/VehicleParts/VehicleParts_Biceps",
     [os.path.join(MOD, "DataAsset", "VehicleParts", "VehicleParts_Biceps.uasset"),
      os.path.join(WHEELS_MOD, "DataAsset", "VehicleParts", "VehicleParts_PackWheels.uasset")]),
]
RETIRED = [os.path.join(MOD, "DataAsset", "Vehicles", "Vehicles_ZapBikes")]   # folded in, never shipped


def merge(package, sources):
    import channels
    from pipeline import WORK, register_names, to_json
    fw = channels.framework
    parts = []
    for src in sources:
        if not os.path.isfile(src):
            sys.exit(f"FAIL: {src} is missing: build it first")
        t = fw.load(to_json(src, os.path.join(WORK, "dc_" + os.path.basename(src)[:-7] + ".json")))
        parts.append((t, channels.rows_of(t)))
    table, rows = channels.combine(parts)
    if package.endswith("/Vehicles_Biceps"):
        # 13 Nov 2026 (user via moretuning-d8: "the roof must be uninstallable on every car"): VehicleLabs' rule -- bumpers,
        # bonnet, skirts, fenders, headlights and the roof go into OptionalPartTypes and out of the NotOptional lists, the
        # way the vanilla and Arini rows already get it. Only 6 of 142 rows had Roof optional.
        sys.path.insert(0, os.path.join(HERE, "vehicle_mod"))
        from tables import make_optional, OPTIONAL, enum
        n = sum(make_optional(r) for r in rows)
        register_names(table, [enum(t) for t in OPTIONAL] + ["EMTVehiclePartSlot::" + t for t in OPTIONAL])
        print(f"  {package}: {n} of {len(rows)} rows made the body parts and roof removable")
    register_names(table, [n for r in rows for n in channels.fnames_in(r)] + [r["Name"] for r in rows])
    fw.write_table(fw.make_table(table, package, rows), package, MOD)
    print(f"  {package}: {len(rows)} rows from {len(sources)} tables")


def main():
    for package, sources in MERGES:
        merge(package, sources)
    for stem in RETIRED:
        for ext in (".uasset", ".uexp"):
            if os.path.exists(stem + ext): os.remove(stem + ext)
    src = os.path.join(WHEELS_MOD, "DC", "Wheels")
    dst = os.path.join(MOD, "DC", "Wheels")
    shutil.rmtree(dst, ignore_errors=True)       # dropped wheel sets must not linger in the pak (8 Nov 2026)
    shutil.copytree(src, dst)
    print(f"  wheel meshes -> {dst}: {sum(len(f) for _, _, f in os.walk(dst))} files")


def demo():
    assert all(len(s) == 2 for _, s in MERGES)
    assert all(p.rsplit("/", 1)[1].endswith("_Biceps") for p, _ in MERGES)
    print("ok")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["demo"] else main()
