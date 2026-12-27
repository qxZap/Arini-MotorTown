"""Aircraft lab pak (24 Dec 2026): the Mi-8 helicopter (C0710_Helicopter / Helicopter_Mi8Kd) sold at its own dealer bay,
for a hand test BEFORE aircraft go into a release (they ship in the update after Boater Town).

The helicopter's row, blueprint and meshes already ship (shelved, no bay) in qxZap_BoaterTown_P, so the lab carries ONE
thing: the world-partition cell that holds the bay, copied from the INSTALLED Boater Town pak (it already carries the oil
tanker's bay) with the helicopter's dealer spawn point added. The bay is the user's own editor arrow
BoatBay_C0710_Helicopter (on the Harbor Depot pontoon), else kit_cars HAND_BAYS.

The pak is AircraftLab_1_P.pak: patch index 1, so its copy of the cell wins over Boater Town's (index 0). It goes stale
whenever Boater Town is rebuilt with a changed copy of that cell: rerun this script then.

    python dc_work/aircraft/build_lab.py          # -> dc_work/aircraft/AircraftLab_1_P.pak (never installed by this script)
"""
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
import mt_paths, kit_cars
sys.path.insert(0, HERE); import engines

LAB = "AircraftLab_1_P"
STAGE = os.path.join(HERE, LAB)
SRC = os.path.join(HERE, "src")
INSTALLED = os.path.join(str(mt_paths.GAME_PAKDIR), "qxZap_BoaterTown_P.pak")
INJ = os.path.join(REPO, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
REPAK = os.path.join(REPO, "tools", "repak.exe")
KEY, CLS = "C0710_Helicopter", "/Game/Cars/Models/Kuda/Helicopter_Mi8Kd"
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


def bays_in(cell):
    """Every Boater Town bay kit_cars puts in this cell, the helicopter's included (kit_cars keeps it shelved): the
    same spots and the same rule kit_cars bays uses, so the lab cell is Boater Town's cell plus one bay. Built from
    the VANILLA cell: injecting onto the installed copy named the new spawn point MTDealerVehicleSpawnPoint_MOD_0
    a second time (the injector numbers from 0), two actors of one name in one level."""
    hand = {k: dict(v, shelved=False) if k == "Helicopter" else v for k, v in kit_cars.HAND_BAYS.items()}
    eb = kit_cars.editor_bays()
    cells = kit_cars._bay_cells(hand, eb, {}, "BoaterTown_P")
    out = {}
    for car, c in cells.items():
        if c != cell: continue
        h = hand[car]
        x, y, z, yaw = eb.get(h["new_id"]) or (kit_cars.moor(h) if h.get("quay") else h["at"])
        out[car.lower()] = [{"vehicle_path": f"/Game/Cars/Models/{h['folder']}/{h['class']}", "vehicle_key": h["new_id"],
                             "X": x, "Y": y, "Z": z, "Pitch": 0.0, "Yaw": yaw, "Roll": 0.0}]
    return out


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
    x, y, z, yaw = kit_cars.editor_bays().get(KEY) or kit_cars.HAND_BAYS["Helicopter"]["at"]
    cell = cell_for(x, y)
    listed = subprocess.run([REPAK, "list", INSTALLED], capture_output=True, text=True, check=True).stdout.splitlines()
    ref = None
    if cell in listed:   # the copy the game loads now: the lab cell must keep everything in it
        subprocess.run([REPAK, "unpack", "-q", "-f", "-o", SRC, "-i", cell, "-i", cell[:-5] + ".uexp", INSTALLED], check=True)
        ref = os.path.join(SRC, cell)
    dl = bays_in(cell)
    assert "helicopter" in dl, "the helicopter's bay is not in its own cell"
    print(f"cell {os.path.basename(cell)}: bays {sorted(dl)}; helicopter at {x:.0f} {y:.0f} {z:.0f} yaw {yaw:.0f}")
    cfgp = os.path.join(SRC, "lab_bays.json")
    json.dump({"dealerships": dl}, open(cfgp, "w"), indent=1)
    out = os.path.join(STAGE, cell)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run([INJ, "inject-static", "--main", os.path.join(REPO, "vanilla_extract", cell), "--output", out, "--config", cfgp,
                        "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True)
    print("\n".join(l for l in r.stdout.splitlines() if "Injected" in l or "Done" in l), r.stderr[-400:])
    if r.returncode: sys.exit("inject-static failed")
    # checks: the helicopter is in, nothing the installed copy names is lost, and no two exports share a name
    strs = lambda p: set(m.decode() for m in re.findall(rb"[ -~]{6,}", open(p, "rb").read()))
    new = strs(out)
    assert CLS in new, "the helicopter's class is not in the built cell"
    if ref:
        lost = {s for s in strs(ref) if s.startswith("/Game/")} - new
        assert not lost, f"the lab cell lost references the installed copy had: {lost}"
    ins = subprocess.run([INJ, "inspect-cell", "--cell", out, "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True).stdout
    names = re.findall(r"^\s+\d+: (\S+) \(", ins, re.M)
    dup = {n for n in names if names.count(n) > 1 and n.startswith("MTDealer")}
    assert not dup, f"two dealer spawn points share a name: {dup}"
    airport_bays(listed)
    winch_holders()
    garage_rows()
    engines.write(os.path.join(STAGE, "MotorTown/Content"))
    cage_box()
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


CAGE_BOX = "RelativeLocation=0:0:123.5,RelativeScale3D=3:2.7:2"      # the whole deck inside the walls, from 1 cm over it to under the roof (Boater Town's: 0:0:120, 2.9:2.5:1.8)
def cage_box():
    """air15: the rescue cage (Boater Town's own vehicle) with a cargo space over its whole deck, as an override until vehicles_boats_0721.json carries the same line"""
    rel = "MotorTown/Content/Cars/Models/Kuda/RescueCage_Kd4x2"; van = os.path.join(REPO, "vanilla_extract", rel); assert not os.path.exists(van + ".uasset")
    subprocess.run([REPAK, "unpack", "-q", "-f", "-o", SRC, "-i", rel + ".uasset", "-i", rel + ".uexp", INSTALLED], check=True)
    try:       # a blueprint only parses beside its vanilla neighbours
        for e in (".uasset", ".uexp"): shutil.copy(os.path.join(SRC, rel + e), van + e)
        r = subprocess.run([INJ, "set-component-props", "--uasset", van + ".uasset", "--export", "MTVehicleCargoSpace_GEN_VARIABLE", "--vec", CAGE_BOX, "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-300:] + r.stderr[-300:]
        for e in (".uasset", ".uexp"): shutil.copy(van + e, os.path.join(STAGE, rel + e))
    finally:
        for e in (".uasset", ".uexp"):
            if os.path.exists(van + e): os.remove(van + e)
    a, b = (open(os.path.join(q, rel + ".uexp"), "rb").read() for q in (SRC, STAGE)); assert a != b and len(a) == len(b), "the cage's box did not change"
    print("rescue cage: cargo space", CAGE_BOX)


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


def airport_bays(listed):
    """The aircraft bays at the runways: each cell built from vanilla (no installed pak ships these cells; asserted)."""
    by_cell = {}
    for key, cls, x, y, z, yaw in AIRPORT:
        by_cell.setdefault(cell_for(x, y), []).append({"vehicle_path": cls, "vehicle_key": key, "X": x, "Y": y, "Z": z,
                                                       "Pitch": 0.0, "Yaw": yaw, "Roll": 0.0})
    for cell, bays in by_cell.items():
        assert cell not in listed, f"{cell} is shipped by Boater Town: build it from that copy instead"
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
