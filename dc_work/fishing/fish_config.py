"""fish_config.py (20 Dec 2026, the fishing chain; design: FISHING_DESIGN.md beside this file).

    python dc_work/fishing/fish_config.py          write delivery_points.json (idempotent; back it up first)
    python dc_work/fishing/fish_config.py check    assert it is written, change nothing
    python dc_work/fishing/fish_config.py chain    print the chain with numbers

The chain:
  boats' nets  -> one full sack = one load of FreshFish / FreshFishReef / FreshFishDeep (by region, fishing.hpp)
  fishing docks (Jeju, Arini, Mangalia) turn a sack into LiveFish_01
  trucks (LiveFishTanker space) take live fish to the Hallim market, the Mangalia fish market and food points on Arini
  and in Mangalia; the oil rig needs live fish (crew food) + fuel and pays back an obscene amount of crude.
Every number below is the table value; Capitalist Economy multiplies storage x10 at runtime ([Storage] Multiplier).
No inventory_share anywhere (a share loop is a stack overflow at world load). Row names never change once shipped.
A cargo row no in-world point references crashes world load: every catch row is taken at every fishing dock.
Only the keys named here are touched; maritime_ports.py keeps these recipes/demand on its reruns (it keeps what it did
not generate), but NEVER run `maritime_ports.py main`: it resets Oil_Rig_North from its SINGLES.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CFG = os.path.join(ROOT, "delivery_points.json")
LIVE = "LiveFish_01"
TAG = "_fish"
NOTE = "20 Dec 2026 fishing chain (dc_work/fishing/fish_config.py)"

# the catch: ONE full net sack per load (v4, 20 Dec 2026: no pallets, the sack itself is the cargo); ActorClass = our
# BP_BT_FishSack_<Region> (fish_bp.py, staged in BoaterTown_P by fish_stage.py); pay: flat for a sack
# (it has no sender point), per km for the dock -> market legs. The plugin writes Net_Weight = 150 + 450 x fill kg.
FINAL_ACTOR = "/Game/DC/BoaterTown/Fishing/BP_BT_FishSack_{0}.BP_BT_FishSack_{0}_C"
CATCH = {   # row: (display, region, flat pay, per km, live fish made from one sack)
    "FreshFish":     ("Fresh Fish (coastal)", "Coastal", 1500, 260, 20),
    "FreshFishReef": ("Fresh Fish (reef)",    "Reef",    2000, 300, 25),
    "FreshFishDeep": ("Fresh Fish (deep sea)", "Deep",   2600, 340, 30),
}
# 26 Dec 2026 (user: "take fish towards a singular place, that's it"): ONE dock takes the catch; its live fish goes on to the
# restaurants (the nearest, LiveFishRestaurant3_2, is 3.3 km away) and the markets below. Add ports to DOCKS to open more.
DOCKS = ["Hallim_Dock"]
EX_DOCKS = ["Pyosun_Dock", "Gapa_East_Pier_Dock", "Daejin_Port", "Seoguipo_Dock", "Oedo_Dock", "Dasa",
            "Galati_Port", "Braila_Port", "Arini_GPA_Dock", "Agigea_Terminal"]
DOCK_TAKE, DOCK_LIVE = 10000, 50000
# live fish buyers: key -> (live fish per run, outputs, seconds, demand)
MARKETS = {
    "Constanta_Food_Hub":      (20, {"GroceryBag": 40},   60.0, 20000),   # Mangalia fish market (had 2 -> 4)
    "Mamaia_Resort":           (10, {},                   60.0, 10000),
    "Tomis_Mall":              (10, {"GroceryBag": 10},   60.0, 10000),
    "Mangalia_Supermarket_03": (5,  {"GroceryBag": 5},    60.0, 5000),
    "Mangalia_Supermarket_07": (5,  {"GroceryBag": 5},    60.0, 5000),
    "Dorna_Old_Market":        (10, {"GroceryBag": 10},   60.0, 10000),   # Arini
    "MicroVille":              (5,  {"TrashBag": 1},      60.0, 5000),    # Arini
}
# the oil rig: crew food + fuel -> crude, obscene amounts.
RIGS = {"Oil_Rig_North": {
    "recipes": [({LIVE: 10, "Fuel": 50}, {"CrudeOil": 50000}), ({LIVE: 10, "Fuel": 50}, {"CrudeFreight": 2000}),
                ],
    "demand": {LIVE: 5000, "Fuel": 50000},
    "storage": {"CrudeOil": 2000000, "CrudeFreight": 80000}}}
# 26 Dec 2026: the giant shark (big net crane, deep net, ~3 % of the hauls: shark_roll.hpp). ONE place takes it, the pier on
# Gapa's east end; its meat goes 15.7 km by road to the game's own meat factory, whose container recipe stays as it is.
# Tag-free vanilla rows are copied on purpose: a food / pallet tag would open warehouses and shops to both.
SHARK, MEAT, PIER, SHARK_KG, SHARK_PAY = "GiantShark", "SharkMeat", "Gapa_East_Pier_Dock", 3000, 45000
SHARK_LIVE, SHARK_MEAT, MEAT_BOXES = 200, 20, 5
MEAT_FACTORY = {
    "recipes": [{"input_types": {"Container": 1}, "outputs": {"MeatBox": 20}, "speed": 1.0, "time_seconds": 10.0},   # vanilla's own
                {"inputs": {MEAT: 1}, "outputs": {"MeatBox": MEAT_BOXES}, "speed": 1.0, "time_seconds": 5.0}],
    "storage": {MEAT: 500, "MeatBox": 2000}, "keep_storage": True}   # keep_storage: its own 5-container cap stays; no demand list, as vanilla (recipe inputs are taken anyway)


def row(key):
    name, region, flat, km, _ = CATCH[key]
    return {"copy_from": "BoxPallete_01", "new_id": key, "display_source": "BoxPallete_01", "display_name": name,
            "CargoType": "None", "WeightRange": [150, 600], "VolumeSize": 1, "BasePayment": flat,
            "base_payment": flat, "PaymentPer1Km": km, "SpawnProbability": 0, "NumCargoMin": 1, "NumCargoMax": 1,
            "ActorClass": FINAL_ACTOR.format(region), "_": f"{NOTE}: {region} catch, one full net sack. Flat {flat} for a sack "
            f"(no sender), {km}/km on dock legs. base_payment pins pricing.py. Final actor {FINAL_ACTOR.format(region)}"}


def shark_rows():
    return [{"copy_from": "MilitarySupplyBox_01", "new_id": SHARK, "display_source": "MilitarySupplyBox_01", "display_name": "Giant Shark",
             "CargoType": "None", "WeightRange": [2700, 3300], "VolumeSize": 1, "BasePayment": SHARK_PAY, "base_payment": SHARK_PAY,
             "PaymentPer1Km": 0, "bUseDamage": True, "Fragile": 0.5, "SpawnProbability": 0, "NumCargoMin": 1, "NumCargoMax": 1,
             "ActorClass": "/Game/DC/BoaterTown/Fishing/BP_BT_GiantShark.BP_BT_GiantShark_C", "_": NOTE + ": the big crane's rare deep catch"},
            {"copy_from": "AirlineMealPallet", "new_id": MEAT, "display_source": "AirlineMealPallet", "display_name": "Shark Meat",
             "CargoType": "None", "WeightRange": [130, 180], "VolumeSize": 1, "BasePayment": 0, "base_payment": 0, "PaymentPer1Km": 300,
             "bTimer": False, "SpawnProbability": 10, "NumCargoMin": 2, "NumCargoMax": 5, "_": NOTE + ": pier -> meat factory"}]


def rec(inputs, outputs, secs):
    return {"inputs": dict(inputs), "outputs": dict(outputs), "speed": 1.0, "time_seconds": float(secs), TAG: NOTE}


def ours(r): return TAG in r


def from_nothing(r, cargo): return not r.get("inputs") and cargo in r.get("outputs", {})


def apply(d):
    d["new_cargos"] = [c for c in d["new_cargos"] if c.get("new_id") not in (*CATCH, SHARK, MEAT)] + [row(k) for k in CATCH] + shark_rows()
    p = d[PIER]
    p["recipes"] = [r for r in p["recipes"] if SHARK not in r.get("inputs", {})] + [rec({SHARK: 1}, {LIVE: SHARK_LIVE, MEAT: SHARK_MEAT}, 30)]
    p["demand"][SHARK] = 100
    p["storage"].update({SHARK: 100, MEAT: 5000, LIVE: DOCK_LIVE})
    for k in EX_DOCKS + list(RIGS):   # no catch here any more
        p = d[k]
        p["recipes"] = [r for r in p["recipes"] if not (ours(r) and set(r.get("inputs", {})) & set(CATCH))]
        for c in CATCH: p.get("demand", {}).pop(c, None)
    for k in DOCKS:
        p = d[k]
        p["recipes"] = [r for r in p["recipes"] if not ours(r) and not from_nothing(r, LIVE)] + \
                       [rec({c: 1}, {LIVE: CATCH[c][4]}, 5) for c in CATCH]
        p.setdefault("demand", {}).update({c: DOCK_TAKE for c in CATCH})
        p.setdefault("storage", {})[LIVE] = DOCK_LIVE
        # 26 Dec (user): fish only here, and its live fish goes ONLY next door, to the game's own supplier 90 m away
        p["recipes"] = [r for r in p["recipes"] if ours(r)]
        p["demand"] = {c: DOCK_TAKE for c in CATCH}
        p["storage"] = {LIVE: DOCK_LIVE}
        p["max_send_m"], p["drop_only"] = 500, True   # drop_only: no template packages on offer (recipe outputs stay)
    # the game's LiveFishSupplier_C (two in Jeju): stores our live fish and hands it on; its own 5 per 10 min kept
    d["_vanilla_points"] = {"LiveFishSupplier": {
        "recipes": [{"outputs": {LIVE: 5}, "speed": 1.0, "time_seconds": 600.0}, {"inputs": {LIVE: 1}, "outputs": {LIVE: 1}, "speed": 1.0, "time_seconds": 1.0}],
        "storage": {LIVE: DOCK_LIVE}, "demand": {LIVE: DOCK_LIVE}},
        "Factory_Meat": MEAT_FACTORY}
    for k, (n, outs, secs, dem) in MARKETS.items():
        p = d[k]
        p["recipes"] = [r for r in p["recipes"] if not ours(r) and not from_nothing(r, LIVE)
                        and r.get("inputs") != {LIVE: 2}] + [rec({LIVE: n}, outs, secs)]   # {LIVE: 2}: the food hub's old one
        p.setdefault("demand", {})[LIVE] = dem
        if outs:
            st = p.setdefault("storage", {})
            for c in outs:
                st.setdefault(c, 5000)
    d["Hallim_Dock"]["span"].update({"width": 46.0, "offset_m": [8.0, 8.0]})   # area grows east + south (as maritime_ports)
    for k, spec in RIGS.items():
        p = d[k]
        p["recipes"] = [r for r in p["recipes"] if not ours(r) and r.get("inputs")] + \
                       [rec(i, o, 30) for i, o in spec["recipes"]]
        p["demand"] = {**p.get("demand", {}), **spec["demand"]}
        p["storage"] = {**p.get("storage", {}), **spec["storage"]}


def check(d):
    rows = {c["new_id"]: c for c in d["new_cargos"] if c.get("new_id") in CATCH}
    assert set(rows) == set(CATCH), rows.keys()
    for k in DOCKS:
        for c in CATCH:
            assert rec({c: 1}, {LIVE: CATCH[c][4]}, 5) in d[k]["recipes"] and d[k]["demand"][c], (k, c)
        assert not any(from_nothing(r, LIVE) for r in d[k]["recipes"]), k
    takers = [k for k, v in d.items() if isinstance(v, dict) and k != "new_cargos"
              and any(c in v.get("demand", {}) or any(c in q.get("inputs", {}) for q in v.get("recipes", [])) for c in CATCH)]
    assert sorted(takers) == sorted(DOCKS), takers
    assert all(rows[c]["CargoType"] == "None" for c in CATCH)   # a type would open every warehouse that takes it
    for k in MARKETS:
        assert any(ours(r) and LIVE in r["inputs"] for r in d[k]["recipes"]), k
        assert not any(from_nothing(r, LIVE) for r in d[k]["recipes"]), k
    for k in RIGS:
        assert all(r.get("inputs") for r in d[k]["recipes"]), f"{k} still makes something from nothing"
    for k, v in d.items():   # nothing of ours shares stock (loops are a load crash)
        if isinstance(v, dict) and (k in DOCKS or k in MARKETS or k in RIGS):
            assert not v.get("inventory_share"), k
    assert d["Hallim_Dock"]["span"].get("offset_m") == [8.0, 8.0]
    sr = {c["new_id"]: c for c in d["new_cargos"] if c.get("new_id") in (SHARK, MEAT)}
    assert [sr[SHARK], sr[MEAT]] == shark_rows() and sr[SHARK]["WeightRange"][0] < SHARK_KG < sr[SHARK]["WeightRange"][1]
    dps = {k: v for k, v in d.items() if isinstance(v, dict) and "recipes" in v}
    uses = lambda c, side: sorted(k for k, v in dps.items() if any(c in r.get(side, {}) for r in v["recipes"]) or (side == "inputs" and c in v.get("demand", {})))
    assert uses(SHARK, "inputs") == uses(MEAT, "outputs") == [PIER] and not uses(SHARK, "outputs") and not uses(MEAT, "inputs")
    p = d[PIER]   # neither output may block the other: a recipe stops when ANY output is at its cap
    assert p["storage"][LIVE] >= 100 * SHARK_LIVE and p["storage"][MEAT] >= 100 * SHARK_MEAT and p["demand"][SHARK]
    assert not p.get("max_send_m") and not p.get("drop_only") and not p.get("inventory_share")
    f = d["_vanilla_points"]["Factory_Meat"]
    assert f == MEAT_FACTORY and f["storage"]["MeatBox"] >= 2 * SHARK_MEAT * MEAT_BOXES


def chain(d):
    print("CATCH (net, by region) -> one sack = one load:")
    for c, (n, reg, flat, km, live) in CATCH.items():
        print(f"  {c:14} {reg:8} flat {flat:5} + {km}/km   -> {live} LiveFish_01 at a dock")
    print(f"FISHING DOCKS ({len(DOCKS)}): take each catch row (demand {DOCK_TAKE}, x10 runtime), 5 s per sack, live fish stock {DOCK_LIVE}:")
    print("  " + ", ".join(f"{k} ({d[k].get('label', '')})" for k in DOCKS))
    print("LIVE FISH BUYERS:")
    for k, (n, outs, secs, dem) in MARKETS.items():
        print(f"  {k:26} {d[k].get('label', ''):34} {n:3} live fish / {secs:.0f} s -> {outs or 'consumed'}  demand {dem}")
    print(f"GIANT SHARK -> {PIER}: flat {SHARK_PAY}, 1 -> {SHARK_LIVE} live fish + {SHARK_MEAT} {MEAT}; meat factory 1 -> {MEAT_BOXES} MeatBox ({SHARK_MEAT * MEAT_BOXES} per shark)")
    for k, spec in RIGS.items():
        print(f"OIL RIG {k}: " + "; ".join(f"{i} -> {o}" for i, o in spec["recipes"]) + f" per 30 s; demand {spec['demand']}")


if __name__ == "__main__":
    d = json.load(open(CFG, encoding="utf-8"))
    if sys.argv[1:] == ["check"]:
        check(d); print("fish config ok"); sys.exit(0)
    if sys.argv[1:] == ["chain"]:
        chain(d); sys.exit(0)
    apply(d)
    check(d)
    json.dump(d, open(CFG, "w", encoding="utf-8"), indent=2)
    print(f"fish config: {len(CATCH)} catch rows, {len(DOCKS)} docks, {len(MARKETS)} buyers, {len(RIGS)} rig(s)")
