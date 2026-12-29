"""Boat physics into the vehicle rows (moretuning-d8's Boats plugin reads VehicleRow.PartValues[Invalid], 11 Nov 2026).

Each vehicles_boats.json entry with a "boat" spec (hull box, waterline, mass, top_kmh, turn: mt_loader/tools/boat_physics.py's
inputs) gets the calculator's row entry written into its row of the staged Vehicles_Biceps table.
python boat_rows.py [table.uasset]
"""
import json, os, subprocess, sys
sys.path.insert(0, "mt_loader/tools")
import boat_physics, mt_paths
TABLE = sys.argv[1] if len(sys.argv) > 1 else "BoaterTown_P/MotorTown/Content/DataAsset/Vehicles/Vehicles_BoaterTown.uasset"
CONFIG = sys.argv[2] if len(sys.argv) > 2 else "vehicles_boats.json"     # the boats moved to Boater Town, 13 Nov 2026
INJ = os.path.abspath("MTBPInjector/bin/Release/net8.0/MTBPInjector.exe")
def garage_size(b):
    """Hull length (cm): tender/speedboat/fishing boat/sub < 15 m Small, tug..coasters/ferry/trawler/yacht < 100 m Medium,
    the 145 m bulk ships Large. A "garage_size" key in the boat spec overrides."""
    L = b["hull"][1] - b["hull"][0]
    return b.get("garage_size") or ("Small" if L < 1500 else "Medium" if L < 10000 else "Large")
assert [garage_size({"hull": [0, x]}) for x in (464, 4128, 14466)] == ["Small", "Medium", "Large"]
n = 0
for v in json.load(open(CONFIG, encoding="utf-8"))["vehicles"]:
    # 21 Dec 2026: extra PartValues per slot (the net crane factory-fitted in Attachment0, FISHING_DESIGN.md 7; 28 Dec: the police car's lamps)
    for pv in v.get("part_values", []):
        r = subprocess.run([INJ, "set-row-partvalues", "--uasset", TABLE, "--mappings", str(mt_paths.MAPPINGS), "--row", v["new_id"],
                            "--slot", pv["slot"], "--int64s", ",".join(str(x) for x in pv.get("int64s", [])),
                            "--strings", ",".join(pv.get("strings", [])), *(["--floats", ",".join(str(x) for x in pv["floats"])] if pv.get("floats") else []),
                            "--vectors", ";".join(":".join(str(c) for c in p_) for p_ in pv.get("vectors", []))], capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip()[-300:])
        if r.returncode: sys.exit(1)
    if not v.get("boat") and not v.get("prop_wheels"): continue
    # 17 Nov 2026: the helicopter has prop slots but no hull, so it gets the slot queries only
    if v.get("boat"):
     e = boat_physics.row_entry(*boat_physics.physics(v["boat"]))
     # 23 Nov 2026: dry interiors (dc_work/boats_r13/dry_boxes.py) ride after the hull box as min/max pairs; the Sea plugin
     # aims Crisp Sky's water clip at them, so no sea surface is drawn inside the hull
     for b in v["boat"].get("dry", []): e["VectorValues"] = e["VectorValues"] + [[b[0], b[2], b[4]], [b[1], b[3], b[5]]]
     r = subprocess.run([INJ, "set-row-partvalues", "--uasset", TABLE, "--mappings", str(mt_paths.MAPPINGS), "--row", v["new_id"],
                         "--slot", e["slot"], "--strings", ",".join(e["StringValues"]),
                         "--floats", ",".join(str(x) for x in e["FloatValues"]),
                         "--vectors", ";".join(":".join(str(c) for c in p) for p in e["VectorValues"])], capture_output=True, text=True)
     print(r.stdout.strip() or r.stderr.strip()[-300:])
     if r.returncode: sys.exit(1)
     # 24 Dec 2026: Tow to Garage / summon take only a garage whose GameplayTags match this query (empty = any garage,
     # car garages included). The Boater Town plugin tags its [G*] garages with the sizes they take (Sizes=).
     r = subprocess.run([INJ, "set-row-tag-query", "--uasset", TABLE, "--mappings", str(mt_paths.MAPPINGS), "--row", v["new_id"],
                         "--field", "GarageGameplayTagQuery", "--donor", str(mt_paths.GAME_CONTENT / "DataAsset/Vehicles/Vehicles.uasset"),
                         "--donor-row", "Terra", "--tag", "Vehicle.Boat." + garage_size(v["boat"])], capture_output=True, text=True)
     print(r.stdout.strip() or r.stderr.strip()[-300:])
     if r.returncode: sys.exit(1)
    # wheels only at the propellers (moretuning-d8 12 Nov: the tug took car wheels at the front): every other wheel slot
    # asks for a tag no part carries; prop slots ask for the tag only our props carry (biceps_parts.py)
    props = v.get("prop_wheels") or v["boat"].get("prop_wheels", ["Wheel2", "Wheel3"])
    # 14 Nov 2026 (user: the Wheels screen showed "both Kuda and bronze"): the hidden non-prop wheels asked for a tag nothing
    # carries, so they fell back to (and listed) the Kuda wheel. Every wheel slot now takes the propeller and is fitted with
    # it (vehicles_boats.json row_parts); the non-prop ones stay hidden, thrust still comes from prop_wheels.
    # 15 Nov 2026 (user: "check how the bikes do it"): the Zero bike's spare wheels have StaticMesh None, no part and no
    # query, so they are physics only and never listed. The boats' spare wheels now do the same (vehicles_boats.json
    # injector_ops + row_parts remove); only the prop slots ask for the prop tag.
    spec = ";".join(f"{w}=all:VehiclePart.Utility.Small" for w in props)
    r = subprocess.run([INJ, "add-slot-queries", "--uasset", TABLE, "--mappings", str(mt_paths.MAPPINGS), "--row", v["new_id"],
                        "--donor", str(mt_paths.GAME_CONTENT / "DataAsset/Vehicles/Vehicles.uasset"), "--add", spec], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:])
    if r.returncode: sys.exit(1)
    n += 1
print(f"  boats: {n} row(s)")
