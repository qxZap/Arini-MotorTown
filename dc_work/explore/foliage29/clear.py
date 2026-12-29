"""clear.py: which plants stand in an entrance: every instance's REAL shape (cooked mesh, its scale and rotation) against zones.py.
-> work/hits.json   (near.py first; before = after the exclusions that already ship)"""
import json, os, sys, zlib, collections, glob
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(H + "/../../.."); sys.path[:0] = [H, REPO, REPO + "/dc_work/metropolis/airport", REPO + "/dc_work/explore/sites"]
import near, zones
from standins import mesh
from find_mines import xf
COOKED = "C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content/"; VAN = "D:/MT/Output/Exports/MotorTown/Content/"; _S = {}
def shape(path):
    """points every ~12 cm over the mesh's triangles, its own cm"""
    if path not in _S:
        q = path.split(".")[0][6:] + ".uexp"; v, t = mesh(next(b + q for b in (COOKED, VAN) if os.path.exists(b + q))); p = v[t].astype(float); P = [v.astype(float)]
        for tri in p:
            n = int(min(40, np.ceil(max(np.linalg.norm(tri[i] - tri[i - 1]) for i in range(3)) / 12)));
            if n > 1: a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); k = a + b <= n; a, b = a[k] / n, b[k] / n; P.append(tri[0] + a[:, None] * (tri[1] - tri[0]) + b[:, None] * (tri[2] - tri[0]))
        _S[path] = np.concatenate(P)
    return _S[path]
def local(p, yaw, W): a = np.radians(yaw); d = W - p; return np.stack([d[:, 0] * np.cos(a) + d[:, 1] * np.sin(a), -d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a), d[:, 2]], 1)
def test(boxes, L, foot, radius, key):
    """-> why it goes, or None. L = its points, foot = its pivot, both in the place's frame, metres"""
    for soft in (0, zones.SOFT):
        for what, x0, x1, y0, y1, z0, z1, over in boxes:
            if soft and what != "the way in": continue
            z = L[:, 2] - (0 if over is None else foot[2] if over == "own" else over * L[:, 0]); s = soft
            if ((L[:, 0] > x0 - s) & (L[:, 0] < x1) & (L[:, 1] > y0 - s) & (L[:, 1] < y1 + s) & (z > z0) & (z < z1)).sum() < 3: continue
            if not soft: return what
            if radius < 2.5 and zlib.crc32(key) % 100 < 50: return "soft edge"      # every second small plant, the same ones each time
if __name__ == "__main__":
    os.environ["MTMI_FOLIAGE_EXCLUDE"] = os.environ.get("MF_BEFORE", REPO + "/dc_work/racetrack/foliage_exclusion.json"); import inject_foliage_cells as I
    D = json.load(open(H + "/work/near.json")); X = np.array([(e["X"], e["Y"]) for e in D]); P = near.places(); Z = zones.all_(); out = []; rep = {}
    for k, bx in Z.items():
        p, yaw = P[k]; c = rep[k] = dict(gone=collections.Counter(), why=collections.Counter(), already=collections.Counter(), placed=collections.Counter())
        for i in np.flatnonzero(np.hypot(*(X - p[:2]).T) < 6000):
            e = D[i]; fol = e["shard"].startswith(("fol_", "mpfol_", "sbfol_")); n = e["asset_key"]
            if not fol and not any(q in n.lower() for q in ("tree", "bush", "grass_c", "corn", "wheat", "rock", "flower", "plant", "fern", "hedge")): continue
            try: S = shape(e["asset_path"])
            except (StopIteration, ValueError) as x: print("no shape", e["asset_path"], x); continue
            W = xf(e, S); r = float(np.hypot(*(W[:, :2] - W[:, :2].mean(0)).T).max()); L = local(p / 100, yaw, W); f = local(p / 100, yaw, np.array([[e["X"], e["Y"], e["Z"]]]) / 100)[0]; w = test(bx, L, f, r, b"%.0f %.0f" % (e["X"], e["Y"]))
            if not w: continue
            if not fol: c["placed"][n + " | " + e.get("actor_label", "?")] += 1; continue
            if I._excluded(e["X"], e["Y"], n): c["already"][n] += 1; continue
            c["gone"][n] += 1; c["why"][w] += 1; out.append(dict(site=k, why=w, key=n, X=e["X"], Y=e["Y"], Z=e["Z"], r=round(r, 2), scale=round(e["ScaleX"], 2), lx=round(f[0], 2), ly=round(f[1], 2), shard=e["shard"], i=int(i)))
        print(k, "GO", dict(c["gone"]), dict(c["why"]), "| already out", dict(c["already"]), "| placed", dict(c["placed"]), flush=True)
    json.dump(out, open(H + "/work/hits.json", "w"), indent=0); json.dump(rep, open(H + "/work/report.json", "w"), indent=1); print(len(out), "instances in", len({o["site"] for o in out}), "entrances"); print({k.split("/")[-1].split(".")[0]: (np.ptp(v, axis=0) / 100).round(1).tolist() for k, v in _S.items()})
