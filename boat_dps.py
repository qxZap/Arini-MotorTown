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
POINTS = {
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
        # A delivery point is a marker on the water with no art of its own, so the harbour gets
        # something to look at: a lighthouse at the depot, a crane at the island harbour (16 Nov).
        props = [{"mesh": t["asset_path"], "x": t["X"], "y": t["Y"], "z": t["Z"], "yaw": 0.0} for t in tiles]
        for art in p.get("art", []):
            props.append({"mesh": art["mesh"], "x": art["x"], "y": art["y"], "z": art["z"], "yaw": art.get("yaw", 0.0)})
        out.append({"props": props, "key": key, "class_path": f"{path}.{cls}", "x": x, "y": y, "z": z, "yaw": p["yaw"],
                    "guid": g.hex.upper(), "guid_hyphens": str(g).upper(), "name": p["name"], "zone": ZONE,
                    "on_demand": bool(p.get("on_demand"))})
        print(f"  {key}: {cls} ({len(rec)} recipes) -> {path}")
    # What the points take and hand out, and how much they hold: the spawner's ini carries it, so
    # a regenerated ini is the one that is in use (16 Nov).
    settings = {"cargo": CARGO, "give": 50, "take": 500,
                "max_storage": 500, "max_deliveries": 50, "max_passive_deliveries": 50}
    m = os.path.join(HERE, "dc_work", "boatertown", "delivery_points.json")
    json.dump({"_": "Boater Town delivery points for moretuning-d8's runtime spawner (13 Nov 2026). guid = FGuid as 32 hex "
               "digits (FGuid::ToString default); guid_hyphens = the same, hyphenated. z = pontoon deck height. props = static meshes "
               "to spawn with collision (point B's pontoon: open sea has no low-level cell); point A's pontoon ships in the bays' cell.",
               "points": out, "garages": [], "sellers": [], "settings": settings}, open(m, "w"), indent=1)
    print("  manifest", m)
if __name__ == "__main__":
    main()
