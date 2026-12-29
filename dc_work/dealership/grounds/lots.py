"""What stands inside the three converted car parks (parking 1 EU, 11 police, 15 US): exports and generated shards.
   python lots.py  -> lots.json [{lot, file, line, key, label, u, v, z, yaw}]"""
import json, sys, glob
sys.path.insert(0, "D:/MTLiveMap/dc_work/metropolis")
import design
import numpy as np
from shapely.geometry import Polygon, Point
R = "D:/MTLiveMap"; OFF = (-512003.0, 123148.0)
L = json.load(open(R + "/dc_work/metropolis/layout.json"))
W = {i: Polygon([[float(k) * 100 - o for k, o in zip(design.to_world(u / 1000, v / 1000), OFF)] for u, v in L["parking"][i]["poly"]]) for i in (1, 11, 15)}
A0 = np.array([float(k) * 100 for k in design.to_world(0, 0)]); MU = np.array([[float(k) * 100 for k in design.to_world(1, 0)], [float(k) * 100 for k in design.to_world(0, 1)]]) - A0
INV = np.linalg.inv(MU / 1000)
def uv(x, y): return ((np.array([x + OFF[0], y + OFF[1]]) - A0) @ INV).tolist()
if __name__ == "__main__":
    out = []; F = [f for p in ("smmang_*", "mp_*", "mpfol_*") for f in glob.glob(f"{R}/static_meshes_parts/{p}.jsonl") if "mp_Mangalia_0" not in f]
    B = {i: p.buffer(300).bounds for i, p in W.items()}
    for f in F:
        for n, l in enumerate(open(f, encoding="utf8")):
            a = l.find('"X": '); b = l.find('"Y": ')
            if a < 0: continue
            x = float(l[a + 5:l.find(",", a)]); y = float(l[b + 5:l.find(",", b)])
            for i, q in B.items():
                if q[0] < x < q[2] and q[1] < y < q[3] and W[i].buffer(300).contains(Point(x, y)):
                    r = json.loads(l); u, v = uv(x, y)
                    out.append(dict(lot=i, file=f.replace("\\", "/").rsplit("/", 1)[1], line=n, key=r["asset_path"].rsplit("/", 1)[1].split(".")[0], path=r["asset_path"], label=r.get("actor_label", ""),
                                    u=round(u, 2), v=round(v, 2), inside=round(W[i].exterior.distance(Point(x, y)) / 100 * (1 if W[i].contains(Point(x, y)) else -1), 1), **{k: r[k] for k in ("X", "Y", "Z", "Yaw", "ScaleX")}))
    json.dump(out, open(R + "/dc_work/dealership/grounds/lots.json", "w"), indent=0)
    import collections
    for i in W:
        print(i, L["parking"][i]["district"], len(L["parking"][i]["stalls"]))
        for (f, k, s), n in collections.Counter((r["file"], "POLICE" if "Police" in r["label"] else r["key"], "in" if r["inside"] > 0 else "edge") for r in out if r["lot"] == i).items(): print("   ", f[:26], k, s, n)
