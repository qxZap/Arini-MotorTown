"""near.py: every foliage instance (fol_, mpfol_, sbfol_ shards) and placed mesh (sm_, smmang_, mp_) within R of an Explorer entrance -> work/near.json. Editor cm."""
import glob, json, os, re, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(H + "/../../.."); PL = REPO + "/mt_loader/plugins/"; OFF = np.array([-512003., 123148., -22180.]); R = 9000.
def places():
    """id -> (editor cm, yaw) of every place the plugin builds"""
    P = {}; rx = re.compile(r'\{"(\w+)", (-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+),')
    for f, only in (("explore_pool.inc", None), ("explore_estate.inc", None), ("explore_house.inc", None), ("explore_ghost.inc", None), ("explore_wrecks_s2.inc", None)):
        for m in rx.findall(open(PL + f, encoding="utf-8").read()):
            if re.match("mine|estate|house|ghost|tanker|ferry|liner|sub", m[0]): P[m[0]] = (np.array(m[1:4], float) - OFF, float(m[4]))
    t = open(PL + "explore_tunnels.inc", encoding="utf-8").read(); t = t[t.index("kMouth[] ="):]
    for i, m in enumerate(re.findall(r"\{(-?\d+), (-?\d+), (-?\d+), (-?[\d.]+), (-?[\d.]+), ([01])\}", t)): x = [float(q) for q in m]; P[f"tunnel{i}"] = (np.array(x[:3]) - OFF, float(np.degrees(np.arctan2(x[4], x[3]))))
    for k, s in json.load(open(REPO + "/dc_work/restaurants/highland_sites.json")).items():
        if "entrance_yaw" in s: P["Highland_" + k] = (np.array(s["editor_m"]) * 100., float(s["entrance_yaw"]) + 180)
    return P
if __name__ == "__main__":
    P = places(); C = np.array([p[0][:2] for p in P.values()]); out = []; rx = re.compile(rb'"X": ([-\d.e]+), "Y": ([-\d.e]+)'); print(len(P), "places")
    for f in sorted(sum((glob.glob(f"{REPO}/static_meshes_parts/{p}_*.jsonl") for p in ("fol", "mpfol", "sbfol", "sm", "smmang", "mp", "sbsm")), [])):
        b = open(f, "rb").read(); L = b.split(b"\n"); L = [l for l in L if b'"X": ' in l]
        if not L: continue
        m = [rx.search(l).groups() for l in L]; a = np.array(m, dtype="S26").astype(float); k = np.zeros(len(a), bool)
        for c in C: k |= (np.abs(a - c) < R).all(1)
        g = np.flatnonzero(k)
        for i in g: e = json.loads(L[i]); e["shard"] = os.path.basename(f); out.append(e)
        print(os.path.basename(f), len(L), len(g), flush=True)
    json.dump(out, open(H + "/work/near.json", "w")); print(len(out))
