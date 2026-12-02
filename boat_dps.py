"""Boater Town delivery points (13 Nov 2026): our own delivery-point CLASSES in BoaterTown_P (vanilla Farm_Corn byte-renamed
+ recipes, the island's mutate-bp-cdo path) and a MANIFEST for moretuning-d8's runtime spawner (a separate pak cannot
reach the persistent level). The GUID is deterministic per key so save state sticks across rebuilds.

    python boat_dps.py          classes into BoaterTown_P + dc_work/boatertown/delivery_points.json
"""
import hashlib, json, os, subprocess, sys, tempfile, uuid
import bp_registry as br, mt_paths
HERE = os.path.dirname(os.path.abspath(__file__))
PAK = os.path.join(HERE, "BoaterTown_P", "MotorTown", "Content")
INJ = os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
SEA = -22374.0          # measured sea surface at Daza; pontoon decks 1 m above it
# A ~100 m west of the boat spawns (inside the bays' L3 cell); B ~2 km further west, open sea, reachable by boat only
POINTS = {
    # The depot stands on the island's platform (user 16 Nov: "the 1st delivery point at the platform
    # with the other one"), but its own pontoon stays in the bays' cell at -843765: the helicopter's
    # bay sits on it, so it is the heli pad now. point_offset moves the point off its pontoon.
    "BoaterTown_Harbor_Depot": {"name": "Harbor Depot", "at": (-843765.0, 1152785.0, SEA + 100), "yaw": 0.0,
        "point_offset": (-100000.0, 0.0),
        # user 18 Nov: 1000 of each per minute, 100,000 of each in stock (15 Nov: 100 / 1000)
        # 17 Nov (user via moretuning-97: every cargo there is, to test whether the one-coil limit is the coil's): one
        # output recipe and one storage cap per CARGO row, filled in below; the lighthouse is gone (user 17 Nov)
        "give_all": True,
        # 18 Nov (user, TEST: carry hundreds of containers from the West Fishing Grounds to here): takes every container size
        "demand_from": "Factory_Raven",
        "ramp": 2,
        # 19 Nov (user): and the bulk ships' cargo from the West Fishing Grounds (tanker, dry bulk, dump)
        "take": {c: 100000 for c in ("Container_20ft_01", "Container_40ft_01", "Container_30ft_5t", "Container_30ft_10t", "Container_30ft_20t",
                                     "CrudeOil", "Fuel", "Oil", "Cement", "SunflowerSeed", "Coal", "IronOre", "Sand")}},
    # 1.5 km south-west of the depot, out on its own pontoon (user 16 Nov)
    "BoaterTown_Island_Harbor": {"name": "Island Harbor", "at": (-1049830.0, 1046720.0, SEA + 100), "yaw": 0.0,
        # a receiver needs DEMAND, not just recipe inputs (Farm_Corn has none: it was never offered as a destination,
        # 13 Nov): DemandConfigs + DemandPriority are copied from vanilla Factory_Raven (BoxPallete_01, Container_30ft_5t,
        # SteelCoil_10t), so the recipes take exactly those
        "demand_from": "Factory_Raven",
        # 17 Nov: takes every CARGO row (an input recipe each, and the demand list cloned from Raven's first entry)
        "take_all": True,
        "no_pontoon": True},   # 17 Nov (user): its pontoon and crane were a test platform; the point stays, alone on the water
    # 18 Nov (user: net fishing, moretuning-97's plugin): the net is a delivery point so the game's own spawner puts the fish
    # boxes in it. The plugin spawns this class (and the net prop) where the net is thrown, "at" is only its default spot
    # (the West Fishing Grounds), and hauling the net destroys it. One box every 5 s, 50 held.
    "BoaterTown_Fish_Net": {"name": "Fish Net", "at": (-1319546.0, 1177122.0, SEA), "yaw": 0.0, "exact": True, "no_pontoon": True,
        "on_demand": True, "recipes": [{"outputs": {"LiveFish_01": 1}, "time_seconds": 5.0, "speed": 1.0}],
        "storage": {"LiveFish_01": 50},
        "art": [{"mesh": "/Game/DC/BoaterTown/SM_BT_FishNet", "x": -1319546.0, "y": 1177122.0, "z": SEA}]},
    # Seoguipo_Dock moved to Arini on 18 Nov (maritime_ports.py: a quay/water pair); BoaterTown_P must not ship its class
}
# The cargo the harbour deals in: the Cargos table's rows, in the order they are used up (the user,
# 16 Nov: "carry grains, fuel, containers, steel coils, pallets, hemp pallets ... every shit possible").
CARGO = sorted(br._VALID_CARGO_NAMES)    # 17 Nov: every row (the user: "all of it"), deprecated ones too: they still work
PONTOON = "/Game/DC/BoaterTown/SM_BT_Pontoon"   # factory/prop/pontoon.py: a 40 x 12 m deck plate, 50 cm thick, pivot at its top
def pontoon(x, y, deck_z):
    """One thin floating deck centred on (x, y), its top at deck_z: open water on every side, nothing below the waterline
    (user 13 Nov: the drydock slabs were solid blocks a boat could not come alongside)."""
    return [{"asset_path": PONTOON, "X": x, "Y": y, "Z": deck_z, "Pitch": 0, "Yaw": 0, "Roll": 0}]
EDGE = 600          # the point stands on the pontoon's +Y edge (boats moor alongside there), its zone reaching out over the water
ZONE = [2500, 2500, 1500]   # half-extents (cm) the spawner gives the point's InteractionCube, so a moored boat's hold is inside
CELL_A = "CQEVWF"       # point A's pontoon ships in the boat bays' L3 cell; B is open sea (no low-level cell): plugin-spawned
# the service yard between the two points (user 13 Nov): a garage zone for moretuning-d8's GarageActorBP spawn, on two
# pontoon decks (40 x 24 m) with the game's own garage building on the inner half; boats come alongside the +Y side
GARAGE = {"x": -893765.0, "y": 1152785.0, "z": SEA + 100, "yaw": 0.0, "flags": 3, "ext": [2500, 2500, 1500], "zone_y": 1500}
# 19 Nov 2026: the SHIP garage -- a bought tanker failed to summon at the yard ("occupied": the Arini garage is vanilla-
# sized). Plugin-spawned only (BoaterTown G1 in plugins\boatertown_points.ini, hand-set there; NOT in the manifest's
# "garages", which harbour_level turns into Arini garage actors). 180 x 50 x 40 m in open water, large vehicles.
SHIP_GARAGE = {"x": -900000.0, "y": 1100000.0, "z": SEA + 100, "yaw": 0.0, "flags": 1, "ext": [9000, 2500, 2000]}
GARAGE_BUILDING = "/Game/Env/Meshes/Garage/SM_Garage_01"          # 15.4 x 16.2 x 5.9 m, its floor 70 cm under its pivot
def guid(key):
    h = hashlib.sha1(("BoaterTown-DPGuid|" + key).encode()).digest()
    return uuid.UUID(bytes=h[:16])
def main():
    src_cls = "Farm_Corn_C"
    src = os.path.join(str(mt_paths.GAME_CONTENT), br._DP_BP_FOLDER, "Farm_Corn.uasset")
    out = []
    for key, p in POINTS.items():
        cls, path = br._derive_target_class(key, src_cls)
        dst = os.path.join(PAK, br._DP_BP_FOLDER, cls[:-2] + ".uasset")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if p.get("give_all"):
            p["recipes"] = [{"outputs": {c: 1000}, "time_seconds": 60.0, "speed": 1.0} for c in CARGO]
            p["storage"] = {c: 100000 for c in CARGO}
        if p.get("ramp"):
            # 18 Nov (user: the loop must ramp production): every cargo taken in is a recipe input, and each one delivered
            # makes p["ramp"] of the same cargo to ship out again, so the more is brought the more there is to carry
            p["recipes"] = p.get("recipes", []) + [{"inputs": {c: 1}, "outputs": {c: p["ramp"]}, "time_seconds": 10.0, "speed": 1.0}
                                                   for c in p["take"]]
        if p.get("take_all"):
            p["recipes"] = [{"inputs": {c: 1}, "time_seconds": 10.0, "speed": 1.0} for c in CARGO]
        rec = br._validate_recipes(key, json.loads(json.dumps(p["recipes"])))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf: json.dump(rec, tf); rp = tf.name
        r = subprocess.run([INJ, "mutate-bp-cdo", "--mappings", str(mt_paths.MAPPINGS), "--src-uasset", src, "--dst-uasset", dst,
                            "--src-class", src_cls, "--dst-class", cls, "--recipes", rp], capture_output=True, text=True)
        if r.returncode: print(r.stdout, r.stderr[-800:]); sys.exit(1)
        if p.get("storage"):
            st = p["storage"]
            r = subprocess.run([INJ, "set-dp-storage", "--uasset", dst, "--mappings", str(mt_paths.MAPPINGS), "--max", str(max(st.values())),
                                "--cargo", ",".join(f"{k}={v}" for k, v in st.items())], capture_output=True, text=True)
            print("   ", (r.stdout.strip() or r.stderr.strip())[-200:])
            if r.returncode: sys.exit(1)
        if p.get("demand_from"):
            donor = os.path.join(str(mt_paths.GAME_CONTENT), br._DP_BP_FOLDER, p["demand_from"] + ".uasset")
            for prop in ("DemandConfigs", "DemandPriority"):
                r = subprocess.run([INJ, "copy-cdo-prop", "--uasset", dst, "--mappings", str(mt_paths.MAPPINGS), "--donor", donor, "--prop", prop],
                                   capture_output=True, text=True)
                print("   ", (r.stdout.strip() or r.stderr.strip())[-200:])
                if r.returncode: sys.exit(1)
        if p.get("take_all"):
            r = subprocess.run([INJ, "set-dp-demand", "--uasset", dst, "--mappings", str(mt_paths.MAPPINGS),
                                "--cargo", ",".join(f"{c}=100000" for c in CARGO)], capture_output=True, text=True)
            print("   ", (r.stdout.strip() or r.stderr.strip())[-200:])
            if r.returncode: sys.exit(1)
        if p.get("take") and not p.get("take_all"):
            r = subprocess.run([INJ, "set-dp-demand", "--uasset", dst, "--mappings", str(mt_paths.MAPPINGS),
                                "--cargo", ",".join(f"{c}={n}" for c, n in p["take"].items())], capture_output=True, text=True)
            print("   ", (r.stdout.strip() or r.stderr.strip())[-200:])
            if r.returncode: sys.exit(1)
        g = uuid.UUID(p["guid"]) if p.get("guid") else guid(key)
        x, y, z = p["at"][0], p["at"][1] + (0 if p.get("exact") else EDGE), p["at"][2]      # the point on the pontoon's mooring edge
        ox, oy = p.get("point_offset", (0.0, 0.0))
        x, y = x + ox, y + oy
        tiles = [] if p.get("no_pontoon") else pontoon(p["at"][0], p["at"][1], p.get("deck_z", p["at"][2]))
        if key == "BoaterTown_Harbor_Depot":
            d = os.path.join(HERE, "dc_work", "boatertown_p_cell_meshes", CELL_A); os.makedirs(d, exist_ok=True)
            import harbour_level   # 17 Nov: once the editor level carries the harbour it ships this pontoon itself
            open(os.path.join(d, "pontoon.jsonl"), "w").write("" if harbour_level.editor_owns() else "".join(json.dumps(t) + chr(10) for t in tiles))
        # A delivery point is a marker on the water with no art of its own, so the harbour gets
        # something to look at: a lighthouse at the depot, a crane at the island harbour (16 Nov).
        props = [{"mesh": t["asset_path"], "x": t["X"], "y": t["Y"], "z": t["Z"], "yaw": 0.0} for t in tiles]             if key != "BoaterTown_Harbor_Depot" else []
        for art in p.get("art", []):
            props.append({"mesh": art["mesh"], "x": art["x"], "y": art["y"], "z": art["z"], "yaw": art.get("yaw", 0.0)})
        out.append({"props": props, "key": key, "class_path": f"{path}.{cls}", "x": x, "y": y, "z": z, "yaw": p["yaw"],
                    "guid": g.hex.upper(), "guid_hyphens": str(g).upper(), "name": p["name"], "zone": ZONE,
                    "on_demand": bool(p.get("on_demand"))})
        print(f"  {key}: {cls} ({len(rec)} recipes) -> {path}")
    g = GARAGE
    gprops = []      # 17 Nov (user): the repair station is the garage actor alone in the water, no pontoons, no building
    garages = [{"key": "BoaterTown_Service_Yard", "x": g["x"], "y": g["y"] + g["zone_y"], "z": g["z"], "yaw": g["yaw"], "ext": g["ext"],
                "flags": g["flags"], "props": gprops}]
    # boat sales (12 Nov 2026, user via moretuning-d8): a 160 m pier of four pontoons EAST of the yard, in line with its north
    # pontoon; boats come alongside its +Y side sailing east/west, so the zone is sized for the 132 m ship. The game's sell
    # logic (MTCarSellerInteractableComponent + its Marker) is placed by the plugin: interact_at is the pier spot for it.
    S = {"x": -881265.0, "y": g["y"] + 600, "z": SEA + 100}
    sprops = [{"mesh": t["asset_path"], "x": t["X"], "y": t["Y"], "z": t["Z"], "yaw": 0.0} for dx in (-6000, -2000, 2000, 6000) for t in pontoon(S["x"] + dx, S["y"], S["z"])]
    # The sell point is vanilla /Game/Objects/Interaction/VehicleBuyer (VehicleBuyer_C, 6 in Jeju's persistent level, e.g.
    # VehicleBuyer5 at the Gwangsan truck dealer): root = InteractionCube (100 cm cube, centred, CDO scale 4 x 1.5 x 1.5,
    # QueryOnly OverlapInteraction: Pawn/Vehicle/Interaction overlap) + MTInteractable [SellVehicle] + VehicleBuyerMarker child.
    # Actor scale multiplies the cube's 4 x 1.5 x 1.5 m: (40, 24, 20) = the ext box below, 160 x 36 x 30 m, centred at sea level.
    sellers = [{"key": "BoaterTown_Boat_Sales", "name": "Boat Sales", "class_path": "/Game/Objects/Interaction/VehicleBuyer.VehicleBuyer_C",
                "x": S["x"], "y": S["y"] + EDGE + 1800, "z": SEA, "yaw": 0.0, "scale": [40.0, 24.0, 20.0],
                "ext": [8000, 1800, 1500], "interact_at": [S["x"], S["y"] + 450, S["z"]], "props": sprops}]
    # What the points take and hand out, and how much they hold: the spawner's ini carries it, so
    # a regenerated ini is the one that is in use (16 Nov).
    settings = {"cargo": CARGO, "give": 50, "take": 500,
                "max_storage": 500, "max_deliveries": 50, "max_passive_deliveries": 50}
    m = os.path.join(HERE, "dc_work", "boatertown", "delivery_points.json")
    json.dump({"_": "Boater Town delivery points for moretuning-d8's runtime spawner (13 Nov 2026). guid = FGuid as 32 hex "
               "digits (FGuid::ToString default); guid_hyphens = the same, hyphenated. z = pontoon deck height. props = static meshes "
               "to spawn with collision (point B's pontoon: open sea has no low-level cell); point A's pontoon ships in the bays' cell.",
               "points": out, "garages": garages, "sellers": sellers, "settings": settings}, open(m, "w"), indent=1)
    print("  manifest", m)
if __name__ == "__main__":
    main()
