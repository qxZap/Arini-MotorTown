"""Aircraft lab pak: the aircraft tables, meshes and the two vanilla cells at Jeju's runways with their dealer bays.
Until 29 Dec 2026 it also carried the Mi-8's test bay off Dasa; the user had it removed. The row and class still ship.

    python dc_work/aircraft/build_lab.py          # -> dc_work/aircraft/AircraftLab_1_P.pak (never installed by this script)
"""
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
import mt_paths
sys.path.insert(0, HERE); import engines

LAB = "AircraftLab_1_P"
STAGE = os.path.join(HERE, LAB)
SRC = os.path.join(HERE, "src")
INJ = os.path.join(REPO, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
REPAK = os.path.join(REPO, "tools", "repak.exe")
CLS = "/Game/Cars/Models/Kuda/Helicopter_Mi8Kd"
# 24 Dec 2026 night: aircraft bays at Jeju's two runways (until the Mangalia airport exists). Runways measured from the
# vanilla RunwayLight_01 actors: R1 centre (-52868, -57407) z -15495, along X, 315 x 31 m; R2 centre (-92275, -145336)
# z -21895, yaw -30.2, 344 x 50 m. Spawn Z = the lights' Z + 10 cm (the aircraft origin is the gear's ground contact).
AIRPORT = [("C0730_Cessna", "/Game/Cars/Models/Kuda/Plane_Cessna_Kd1", -66900, -57490, -15485, 0.0),
           ("C0732_HeliLab", CLS, -39500, -57330, -15485, 180.0)]
# 27 Dec 2026 (the user): the Starliner is no longer sold at Jeju's R2 (it stood at -105235 -137791 -21885 yaw -30.2); Mangalia airport sells it.
AIRLINER = "Plane_Airline_Kd"
# air14: AIR_JEJU_CARGO=1 builds a test pak that sells the freighter at that old spot, until an island build gives it a bay at Mangalia
if os.environ.get("AIR_JEJU_CARGO"): AIRPORT.append(("C0733_StarlinerCargo", "/Game/Cars/Models/Kuda/Plane_AirlineCgo", -105235, -137791, -21885, -30.2))
# who may be towed where: heli_garage.hpp's two garages carry these tags, a car garage carries neither
GARAGE_TAGS = {"C0730_Cessna": "Vehicle.Aircraft.Plane", "C0731_Airliner": "Vehicle.Aircraft.Plane", "C0733_StarlinerCargo": "Vehicle.Aircraft.Plane", "C0732_HeliLab": "Vehicle.Aircraft.Heli"}


def cell_for(x, y):
    spec, out = os.path.join(SRC, "pt.json"), os.path.join(SRC, "hits.json")
    json.dump([{"x": x, "y": y}], open(spec, "w"))
    subprocess.run([INJ, "find-cells-batch", "--main", os.path.join(REPO, "vanilla_extract/MotorTown/Content/Maps/Jeju/Jeju_World.umap"),
                    "--mappings", str(mt_paths.MAPPINGS), "--spec", spec, "--output", out], check=True, capture_output=True)
    mg = sorted((int(c["level"]), c["owner"]) for c in json.load(open(out))[0]["containing"] if c["grid"] == "MainGrid" and 1 <= int(c["level"]) <= 5)
    pick = next((o for l, o in mg if l <= 3), mg[0][1] if mg else None)   # kit_cars._bay_cells' rule: the lowest L1-3 cell
    assert pick, "no MainGrid level 1-5 cell holds the bay"
    return f"MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_/{pick}.umap"


def main():
    os.makedirs(SRC, exist_ok=True)
    gen = os.path.join(STAGE, "MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_")
    if os.path.isdir(gen): shutil.rmtree(gen)     # only this run's cells ship: a bay taken out of AIRPORT leaves no copy of its cell behind
    # 29 Dec 2026 (user): no bay near Dasa any more. The Mi-8's test bay (cell 0MGM0D, at -843765, 1152585) was the last test place left there
    airport_bays()
    winch_holders()
    garage_rows()
    engines.write(os.path.join(STAGE, "MotorTown/Content"))
    # 28 Dec 2026: no rescue cage here: Boater Town's own has the box since 27 Dec, and our older copy won over it and kept the engine
    assert not any(f.startswith("RescueCage") for f in os.listdir(os.path.join(STAGE, "MotorTown/Content/Cars/Models/Kuda"))), "a stale RescueCage copy is staged"
    for f in os.listdir(gen): assert AIRLINER.encode() not in open(os.path.join(gen, f), "rb").read(), f"{f} still sells the Starliner"
    pak = os.path.join(HERE, LAB + ".pak")
    if os.path.exists(pak): os.remove(pak)
    subprocess.run([REPAK, "pack", STAGE], capture_output=True, text=True, check=True)
    assert os.path.exists(pak), "repak wrote no pak"
    print("staged", pak, os.path.getsize(pak), "bytes:", subprocess.run([REPAK, "list", pak], capture_output=True, text=True).stdout.split())


def garage_rows():
    """GarageGameplayTagQuery of our three rows (boat_rows.py's recipe: vanilla Terra's query with our tag)"""
    table = os.path.join(STAGE, "MotorTown/Content/DataAsset/Vehicles/Vehicles_Biceps.uasset"); donor = os.path.join(REPO, "vanilla_extract/MotorTown/Content/DataAsset/Vehicles/Vehicles.uasset")
    for row, tag in GARAGE_TAGS.items():
        r = subprocess.run([INJ, "set-row-tag-query", "--uasset", table, "--mappings", str(mt_paths.MAPPINGS), "--row", row,
                            "--field", "GarageGameplayTagQuery", "--donor", donor, "--donor-row", "Terra", "--tag", tag], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-300:] + r.stderr[-300:]
        print(r.stdout.strip().splitlines()[-1])
    b = open(table, "rb").read(); assert all(t.encode() in b for t in GARAGE_TAGS.values())


def winch_holders():
    """the Heron's Crane1 / Crane2 holders: vehicle_mod's recipe, the two drone display meshes with their one propeller socket renamed (byte for
    byte what the vehicle mounts mod ships, so both can be installed); without that mod the Heron would show one winch"""
    for drone, slot in (("Sparrow1", "Crane1"), ("Falcon1", "Crane2")):
        rel = f"MotorTown/Content/Vehicles/Drones/{drone}/FullSet"; out = os.path.join(STAGE, rel + ".uasset"); os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run([REPAK, "--aes-key", mt_paths.MT_AES_KEY, "unpack", "-q", "-f", "-o", SRC, "-i", rel + ".uasset", "-i", rel + ".uexp", "-i", rel + ".ubulk", os.path.join(str(mt_paths.GAME_PAKDIR), "MotorTown-Windows.pak")], check=True)
        for ext in (".uasset", ".uexp", ".ubulk"):
            if os.path.exists(os.path.join(SRC, rel + ext)): shutil.copy(os.path.join(SRC, rel + ext), os.path.join(STAGE, rel + ext))
        r = subprocess.run([INJ, "rename-mesh-socket", "--uasset", out, "--from", "Prop_01", "--to", slot, "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True)
        assert r.returncode == 0 and slot.encode() in open(out, "rb").read(), f"{drone}: {r.stdout[-200:]}{r.stderr[-300:]}"


def airport_bays():
    """The aircraft bays at the runways: each cell built from vanilla (the island ships none of these cells; asserted on the staging
    folders: the installed pak has this lab merged in since 28 Dec)."""
    by_cell = {}
    for key, cls, x, y, z, yaw in AIRPORT:
        by_cell.setdefault(cell_for(x, y), []).append({"vehicle_path": cls, "vehicle_key": key, "X": x, "Y": y, "Z": z,
                                                       "Pitch": 0.0, "Yaw": yaw, "Roll": 0.0})
    for cell, bays in by_cell.items():
        assert not any(os.path.exists(os.path.join(REPO, d, cell)) for d in ("Arini_P", "BoaterTown_P")), f"{cell} is shipped by Boater Town: build it from that copy instead"
        cfgp = os.path.join(SRC, "air_" + os.path.basename(cell)[:-5] + ".json")
        json.dump({"dealerships": {"aircraft": bays}}, open(cfgp, "w"), indent=1)
        out = os.path.join(STAGE, cell); os.makedirs(os.path.dirname(out), exist_ok=True)
        r = subprocess.run([INJ, "inject-static", "--main", os.path.join(REPO, "vanilla_extract", cell), "--output", out, "--config", cfgp,
                            "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True)
        if r.returncode: sys.exit("inject-static failed: " + r.stderr[-400:])
        new = set(m.decode() for m in re.findall(rb"[ -~]{6,}", open(out, "rb").read()))
        for b in bays: assert b["vehicle_path"] in new, f"{b['vehicle_key']} not in {cell}"
        print(f"airport cell {os.path.basename(cell)}: {[b['vehicle_key'] for b in bays]}")


if __name__ == "__main__":
    main()
