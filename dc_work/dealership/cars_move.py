"""29 Dec 2026: cars change dealership. The configs' markers against the exported levels -> metropolis/level_merge/level_merge_dealers29.json
(move / add / remove of Dealership_ markers only). A marker the user moved by hand > 5 cm from its old place stops it. Nothing is applied."""
import glob, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); MET = os.path.join(ROOT, "dc_work", "metropolis"); sys.path.insert(0, MET)
import design
from shapely.geometry import Point, Polygon
OFF = (-512003.0, 123148.0); lv, plan = {}, {}
for f in ("dealership_bays.json", "dealership_bays_eu.json"):
    new, old = (json.load(open(os.path.join(HERE, f + e), encoding="utf8")) for e in ("", ".bak_2026-12-29_drives")); S = new["site"]; Q = math.radians(S["yaw"]); G = json.load(open(os.path.join(HERE, "out", new["id"], "dealer.json")))
    def ed(x, d):
        a, b = x + S["offset"][0], d + S["offset"][1]; w = design.to_world((S["corner_uv"][0] + a * math.cos(Q) - b * math.sin(Q)) / 1000, (S["corner_uv"][1] + a * math.sin(Q) + b * math.cos(Q)) / 1000); return float(w[0]) * 100 - OFF[0], float(w[1]) * 100 - OFF[1]
    def rows(c):
        out = {}
        for s in c["slots"] + c["outside"]:
            if not s["vehicle"]: continue
            k = "Dealership_" + s["vehicle"]; X, Y = ed(s["x"], s["d"]); z = G["disc_top"] if s in c["slots"] else .10
            out[k] = {"asset_path": f"/Game/DC/Actors/{k}.{k}", "asset_key": k, "actor_label": k, "X": round(X, 1), "Y": round(Y, 1), "Z": round(S["ground_z"] + z * 100, 1), "Pitch": 0.0, "Roll": 0.0, "Yaw": round((s["yaw"] + design.YAW + S["yaw"] + 180) % 360 - 180, 3), "ScaleX": 1.0, "ScaleY": 1.0, "ScaleZ": 1.0}
        return out
    A, B = rows(old), rows(new); far = lambda p, q: math.dist([p[k] for k in "XYZ"], [q[k] for k in "XYZ"])
    ex = [json.loads(l) for l in open(glob.glob(os.path.join(ROOT, "static_meshes_parts", f"smmang_{S['level']}_*.jsonl"))[0], encoding="utf8")]; have = {}
    for r in ex:
        if r["asset_key"] in A or r["asset_key"] in B: assert r["asset_key"] not in have, r["asset_key"]; have[r["asset_key"]] = r
    for k, r in A.items(): assert k in have, ("deleted by the user? not brought back", k); assert far(have[k], r) < 5, ("moved by hand", k, far(have[k], r))
    p = plan[S["level"]] = {"move": [{"from": have[k], "to": B[k]} for k in B if k in A and far(A[k], B[k]) > 1], "add": [B[k] for k in B if k not in A], "remove": [have[k] for k in A if k not in B]}
    assert not any(k in have for k in B if k not in A)
    left = {(r["X"], r["Y"]) for r in [m["from"] for m in p["move"]] + p["remove"]}                     # nothing stands on a new place
    for t in [m["to"] for m in p["move"]] + p["add"]:
        hit = [r["actor_label"] for r in ex if (r["X"], r["Y"]) not in left and math.dist((r["X"], r["Y"]), (t["X"], t["Y"])) < 250 and not any(q in r["asset_key"] for q in ("Terrain", "SM_DLR_"))]; assert all("Lamp" in h for h in hit), (t["actor_label"], hit)
    # nothing of the city stands in the filled strips between forecourt and pavement
    V = [Polygon([ed(a, b) for a, b, *_ in v] + [ed(c, d) for _, _, c, d, _ in v[::-1]]) for v in S["verge"]]; near = ed(40, 0); shards = ex + [json.loads(l) for q in glob.glob(os.path.join(ROOT, "static_meshes_parts", "mpfol_*.jsonl")) for l in open(q, encoding="utf8")]
    for r in shards:
        if "X" in r and abs(r["X"] - near[0]) < 9000 and abs(r["Y"] - near[1]) < 9000 and any(v.contains(Point(r["X"], r["Y"])) for v in V): print("IN THE STRIP", new["id"], r.get("actor_label") or r["asset_path"].rsplit("/", 1)[-1], round(r["Z"], 1))
    print(S["level"], {k: [(m.get("to") or m)["actor_label"] for m in v] for k, v in p.items()})
assert sorted(r["actor_label"] for r in plan["N_Mid"]["add"]) == sorted(r["actor_label"] for r in plan["S_West"]["remove"])          # each car leaves one house for the other
json.dump({"levels": plan, "conflicts": [], "inputs": {"generator": "dc_work/dealership/cars_move.py"}, "stats": {}, "notes": ["29 Dec 2026, user: Steel Wedge and Static Bolt are American"]}, open(os.path.join(MET, "level_merge", "level_merge_dealers29.json"), "w"), indent=1)
