#!/usr/bin/env python3
"""maritime_ports.py -- the sea supply chain's delivery points (17 Nov 2026, dc_work/MARITIME_CHAIN.md).

    python maritime_ports.py          merge the entries below into delivery_points.json
    python maritime_ports.py demo     self-check

Every harbour is ONE point (23 Nov 2026, user: "the dock is for trucks/any vehicle, Loading is for boats" -- one actor
big enough for both): the quay's key (<Port> / <Port>_Dock, saves key by it), with its InteractionCube -- the area a
vehicle must be in -- stretched over the quay AND the ship berth (the editor's <Port>_Loading marker, which places
nothing itself any more): "span" in delivery_points.json, sized by import_meshes.span_box at build time.
Every cargo the harbour handles is accepted there and offered there again (an X -> X transfer), so a ship's delivery is
a truck's pick-up and the other way round, at one point. No InputInventoryShare at all: nothing to loop.
18 Nov 2026: the quay and _Loading used to name EACH OTHER. A share loop is unbounded recursion in the game: every
world load died with EXCEPTION_STACK_OVERFLOW ~45 s in. main() still asserts the share graph has no cycle.
  "sea_in"   usually arrives by ship, leaves by truck  } documentation only now: at one point every lane cargo is
  "sea_out"  usually arrives by truck, leaves by ship  } accepted and offered, by any vehicle
  "take"     received and consumed there (a sink): {cargo: max held}
  "make"     produced there on a timer: {cargo: (amount, seconds)}
Single points (the oil rig, the fishing grounds) have only "make".
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "delivery_points.json")
CONTAINERS = ("Container_20ft_01", "Container_40ft_01", "Container_30ft_5t", "Container_30ft_10t", "Container_30ft_20t")
STOCK = 5000            # per cargo at a port: "a fuck ton of everything" (user, 17 Nov)

PORTS = {
    # Gapa south-west, the big hub: oil and containers (user: "keep DASA for oil")
    "Dasa":              {"label": "Dasa Harbour", "quay": "Dasa",
                          # 18 Nov (user, TEST: carry thousands of containers here by boat; it must only receive them, not
                          # produce any): every container size is a "take" on the water side, no container in or out otherwise
                          "sea_in": ["CrudeOil", "LiveFish_01"], "sea_out": ["Fuel"],
                          "take": {c: 100000 for c in CONTAINERS}},
    # south of Gapa: grain, coal and iron (user: "South Gapa for grains ... grains and coal and iron")
    "South_Gapa_Island": {"label": "South Gapa Harbour", "quay": "South_Gapa_Island",
                          "sea_in": ["IronOre"], "sea_out": ["SunflowerSeed", "CornPallet", "Coal"],
                          "make": {"SunflowerSeed": (60, 300), "Coal": (40, 300)}},
    # Gapa's small piers: fish and small cargo, small boats
    "Gapa_East_Pier":    {"label": "Gapa East Pier", "quay": "Gapa_East_Pier_Dock",
                          "sea_in": ["LiveFish_01"], "sea_out": ["SmallBox", "GiftBox_01"]},
    "Daejin_Port":       {"label": "Daejin Port", "quay": "Daejin_Port",
                          "sea_in": ["LiveFish_01"], "sea_out": ["SmallBox", "GroceryBag"]},
    # the main island's small docks: tug and small boats
    "Seoguipo":          {"label": "Seoguipo Dock", "quay": "Seoguipo_Dock",
                          "sea_in": ["BoxPallete_01", "GroceryBag"], "sea_out": ["OrangeBox"],
                          "make": {"OrangeBox": (20, 120)}},
    "Oedo":              {"label": "Oedo Dock", "quay": "Oedo_Dock",
                          "sea_in": ["SmallBox"], "sea_out": ["AirlineMealPallet"],
                          "make": {"AirlineMealPallet": (10, 180)}},
    "Hallim":            {"label": "Hallim Fishing Village", "quay": "Hallim_Dock",
                          "sea_in": ["BoxPallete_01", "Fuel"], "sea_out": ["LiveFish_01"],
                          "make": {"LiveFish_01": (8, 120)}},
    "Pyosun":            {"label": "Pyosun Fishing Village", "quay": "Pyosun_Dock",
                          "sea_in": ["BoxPallete_01", "Fuel"], "sea_out": ["LiveFish_01"],
                          "make": {"LiveFish_01": (8, 120)}},
    # Arini's ports get a water side; their quay entries keep everything they had and gain the sea lanes
    "Galati":            {"label": "Arini Galati Port", "quay": "Galati_Port",
                          "sea_in": ["SunflowerSeed", "CornPallet", "Coal", "Container_40ft_01"], "sea_out": ["IronOre", "Container_20ft_01"]},
    "Braila":            {"label": "Arini Braila Port", "quay": "Braila_Port",
                          "sea_in": ["SunflowerSeed", "CornPallet", "Coal", "Fuel"], "sea_out": ["IronOre", "Container_20ft_01"]},
    # Metropolis phase 1 (1 Dec 2026, dc_work/metropolis/agigea.py): the container terminal in the open ocean north of
    # Arini and Jeju, where the island's harbour will be. Every container size in and out; it also exports 20/40 ft
    # boxes so the first visit has something to load. "span" here: the area runs 170 m along the quay, the whole ship.
    "Agigea":            {"label": "Agigea Container Terminal", "quay": "Agigea_Terminal",
                          "sea_in": list(CONTAINERS), "sea_out": [],
                          "make": {"Container_20ft_01": (10, 120), "Container_40ft_01": (10, 120)},
                          "span": {"width": 170.0}},
}
SINGLES = {
    # far out in the north: crude for Dasa (user: "a place you grab oil from ... probably just Dasa")
    "Oil_Rig_North":        {"label": "North Oil Rig", "template": "liquid", "make": {"CrudeOil": (20, 120)}},
    # open sea, 5 km west of Dasa (user: "grab some fish ... bring it to Dasa harbor")
    # 18 Nov (user, TEST: "carry a fuck ton of containers" from the Harbor Depot out here; drop it afterwards): takes 10,000
    # of every container size, no recipe needed (demand alone)
    # 18 Nov later (user, TEST: "put some containers at the fishing place ... actually load them in"): 1000 of each per minute,
    # in batches of 50 every 3 s -- a 1000 batch never fit the ~200 the point showed as space, so nothing was ever made
    "Fishing_Grounds_West": {"label": "West Fishing Grounds", "make": {"LiveFish_01": (10, 60),
                                                                       **{c: (50, 3) for c in ("Container_20ft_01", "Container_40ft_01",
                                                                          "Container_30ft_5t", "Container_30ft_10t", "Container_30ft_20t")}},
                             "stock": 100000,
                             "take": {c: 10000 for c in ("Container_20ft_01", "Container_40ft_01", "Container_30ft_5t",
                                                         "Container_30ft_10t", "Container_30ft_20t")}},
}
RETIRED = ("_Loading", "_Unload")   # 23 Nov 2026: the old water-side points, merged into the quay; main() drops them
SPAN = {"width": 30.0, "margin": 15.0}   # the area: 30 m across, 15 m past the quay marker and past the berth marker
TRANSFER_S = 10.0       # a cargo moves from one side's stock to the other's in 10 s


def transfer(c):
    return {"inputs": {c: 1}, "outputs": {c: 1}, "speed": 1.0, "time_seconds": TRANSFER_S}


def maker(c, amount, secs):
    return {"inputs": {}, "outputs": {c: amount}, "speed": 1.0, "time_seconds": float(secs)}


def sink(c):
    return {"inputs": {c: 1}, "time_seconds": 1.0, "speed": 1.0}


def entries(cfg):
    """{key: entry} for every point, merged over what delivery_points.json already holds for the quays (their own
    recipes, demand and storage are kept; what this script added before is replaced)."""
    out = {}
    for port, p in PORTS.items():
        quay, made, take = p["quay"], p.get("make", {}), p.get("take", {})
        lane = list(dict.fromkeys(p["sea_in"] + p["sea_out"]))
        ours = [transfer(c) for c in lane] + [maker(c, *v) for c, v in made.items()] + [sink(c) for c in take]
        old = dict(cfg.get(quay) or {})
        old.pop("inventory_share", None)
        mine = {json.dumps(r, sort_keys=True) for r in ours}
        kept = [r for r in old.get("recipes", []) if json.dumps(r, sort_keys=True) not in mine]
        sea = set(lane) | set(take) | set(made)
        out[quay] = {**old, "label": old.get("label", p["label"]), "template": old.get("template", "warehouse"),
                     "recipes": kept + ours,
                     "demand": {**{c: n for c, n in old.get("demand", {}).items() if c not in sea},
                                **{c: STOCK for c in lane}, **take},
                     "storage": {**{c: n for c, n in old.get("storage", {}).items() if c not in sea},
                                 **{c: STOCK for c in sorted(set(lane) | set(made))}},
                     "span": {"to": f"{port}_Loading", **SPAN, **p.get("span", {})}}
    for key, s in SINGLES.items():
        out[key] = {"label": s["label"], "template": s.get("template", "warehouse"),
                    "recipes": [maker(c, *v) for c, v in s["make"].items()],
                    "storage": {c: s.get("stock", STOCK) for c in s["make"]}}
        if s.get("take"):
            out[key]["demand"] = dict(s["take"])
    return out


def main():
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    new = entries(cfg)
    gone = [k for k in (f"{port}{r}" for port in PORTS for r in RETIRED) if cfg.pop(k, None) is not None]
    cfg.update(new)
    for k, v in new.items():                 # entries() rebuilds the quay without its old share; drop the key itself
        if "inventory_share" not in v:
            cfg[k].pop("inventory_share", None)
    loops = cycles({k: v for k, v in cfg.items() if isinstance(v, dict)})
    assert not loops, f"inventory_share loop(s), the game would crash on load: {loops}"
    with open(CFG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for k, e in new.items():
        print(f"  {k:28} recipes {len(e['recipes']):2}  demand {len(e.get('demand', {})):2}  share {e.get('inventory_share', [])}")
    if gone:
        print(f"  removed {len(gone)} retired point(s): {', '.join(gone)}")


def cycles(es):
    """share loops in {key: entry}; any loop crashes the game on load"""
    bad = []
    for start in es:
        seen, k = [], start
        while k in es and es[k].get("inventory_share"):
            if k in seen:
                bad.append(seen[seen.index(k):]); break
            seen.append(k)
            nxt = es[k]["inventory_share"]
            assert len(nxt) == 1, "walk assumes one share per point"
            k = nxt[0]
    return bad


def demo():
    cfg = {"Galati_Port": {"label": "G", "template": "warehouse", "recipes": [maker("CrudeOil", 6, 180)],
                           "demand": {"IronOre": 5000, "Stone": 7}, "inventory_share": ["Galati_Loading"]}}
    e = entries(cfg)
    g = e["Galati_Port"]
    assert not any(k.endswith(RETIRED) for k in e), "one point per harbour"
    assert "inventory_share" not in g and not cycles(e), "no share at all"
    assert g["span"]["to"] == "Galati_Loading", "the area reaches the ship berth"
    assert maker("CrudeOil", 6, 180) in g["recipes"] and g["demand"]["Stone"] == 7, "the quay keeps its own recipes/demand"
    for c in ("SunflowerSeed", "IronOre"):     # one sea_in, one sea_out: both accepted AND offered at the one point
        assert transfer(c) in g["recipes"] and c in g["demand"] and c in g["storage"], c
    d = entries({"Dasa": {"label": "D", "recipes": [], "demand": {}}})["Dasa"]
    assert sink("Container_40ft_01") in d["recipes"] and d["demand"]["Container_40ft_01"] == 100000, "Dasa's container sink"
    assert entries({**cfg, **e})["Galati_Port"] == g, "re-running changes nothing"
    a = entries({})["Agigea_Terminal"]
    assert a["span"] == {"to": "Agigea_Loading", "width": 170.0, "margin": SPAN["margin"]}, a["span"]
    assert all(transfer(c) in a["recipes"] and a["demand"][c] == STOCK for c in CONTAINERS), "every size in and out"
    assert cycles({"a": {"inventory_share": ["b"]}, "b": {"inventory_share": ["a"]}}), "the loop check sees a loop"
    for k, p in PORTS.items():
        assert not set(p.get("take", {})) & (set(p["sea_in"]) | set(p["sea_out"])), f"{k}: a sink would eat a lane's cargo"
    import import_meshes as im                 # the area: quay at the origin facing +X, berth 20 m north (+Y), 3 m lower
    b = im.span_box({"X": 0, "Y": 0, "Z": 0, "Yaw": 0}, {"X": 0, "Y": 2000, "Z": -300}, 30, 15)
    assert b["loc"] == [0.0, 1000.0, 250.0], b    # z: 4 m under the berth (-700) to 12 m over the quay (1200)
    assert b["rot"][1] == 90.0 and b["scale"] == [50.0, 30.0, 19.0], b
    b2 = im.span_box({"X": 0, "Y": 0, "Z": 0, "Yaw": 90}, {"X": 0, "Y": 2000, "Z": 0}, 30, 15)
    assert abs(b2["loc"][0] - 1000) < 0.2 and abs(b2["loc"][1]) < 0.2 and b2["rot"][1] == 0.0, "offset is in the actor's frame"
    print("demo ok")


if __name__ == "__main__":
    demo() if sys.argv[1:2] == ["demo"] else main()
