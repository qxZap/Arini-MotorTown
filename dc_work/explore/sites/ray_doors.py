"""ray_doors.py (28 Dec 2026): is anything of the level across a mine's door? Rays 4 m outside .. 6 m inside at three heights against every ground surface with the door's hole taken out, and the big things nobody has a shape of. python ray_doors.py"""
import json, os, numpy as np, glob
from find_mines import world, hits, G, REPO, xf
T, own, _, lab = world(); D = json.load(open("work/pool/doors.json")); lo, hi = T.min(1), T.max(1); big = []
for f in glob.glob(REPO + "/static_meshes_parts/sm*_*.jsonl"):
    for l in open(f, encoding="utf8"):
        r = json.loads(l); n = r["asset_path"].split(".")[-1]
        if (n not in G or not f.endswith("sm_00000.jsonl")) and max(r["ScaleX"], r["ScaleY"], r["ScaleZ"]) >= 4: big.append((os.path.basename(f), n, r["X"] / 100, r["Y"] / 100, r["Z"] / 100, r["ScaleX"], r["ScaleY"], r["ScaleZ"]))
for d in D:
    p = np.array(d["p"]); i = np.array([*d["inward"], 0.]); s = np.array([-i[1], i[0], 0]); m = np.where((lo[:, :2] < p[:2] + 15).all(1) & (hi[:, :2] > p[:2] - 15).all(1))[0]; o = []
    for y in (-.8, 0, .8):
        for z in (.4, 1., 1.7): t, k = hits(T[m], p + s * y + [0, 0, z] - i * 4, i, 10); o += [(round(float(a) - 4, 2), lab[own[m[b]]][1]) for a, b in zip(t, k)]
    c = {}; [c.setdefault(n, []).append(a) for a, n in o]; near = [(b[1], [round(q) for q in b[2:5]], b[5:]) for b in big if np.hypot(b[2] - p[0], b[3] - p[1]) < 60]
    print("mine%02d" % d["spot"], d["hill"], {n: (min(v), max(v), len(v)) for n, v in c.items()}, near[:4])
