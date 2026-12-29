"""pool_doors.py (28 Dec 2026): which insides fit behind which door spot of doors.json, and the ~18 doors that ship -> work/pool/doors.json
A fit = no other ground of the level within 1 m of the hollow (gen.check's own rule). Chosen: every inside-poor spot out, far apart, hills in turn."""
import json, os, glob
import numpy as np
from scipy.ndimage import map_coordinates
import gen, porch
from find_mines import world, hits
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/pool"; WANT, APART = 18, 420.
T, own, _, lab = world(); spots = json.load(open(H + "/doors.json")); D = {os.path.basename(p)[:-4]: np.load(p)["D"] for p in sorted(glob.glob(W + "/p??.npz"))}; out = []
for i, q in enumerate(spots):
    g = gen.Ground(T, own, q); near = lambda x, y: min((z for z in g.Z[int(x - g.x0), int(y - g.y0)] if z == z), key=lambda z: abs(z - x * np.tan(np.radians(q["slope"]))), default=99.); P = np.array([(x, y, near(x, y)) for x in range(-6, 13) for y in range(-4, 5)]); M = np.c_[np.ones(len(P)), P[:, :2]]; f = np.linalg.lstsq(M, P[:, 2], rcond=None)[0]
    if np.abs(M @ f - P[:, 2]).max() > .1 or abs(f[0]) > .1 or abs(f[2]) > .03 or porch.dims(f[1])[2] > 9.6: continue
    a, b, k = np.where(~np.isnan(g.Z)); Q = np.stack([a + g.x0, b + g.y0, g.Z[a, b, k]], 1).astype(float); Q = Q[((Q > gen.LO) & (Q < gen.HI)).all(1) & (Q[:, 0] > 9)]
    p, w = np.array(q["p"]), np.array([*q["inward"], 0.]); c = np.where((T.min(1)[:, :2] < p[:2] + 15).all(1) & (T.max(1)[:, :2] > p[:2] - 15).all(1))[0]
    if any(lab[own[c[k]]][1] != q["hill"] for z in (.4, 1., 1.7) for k in hits(T[c], p + [0, 0, z] - w * 4, w, 10)[1]): continue   # another hill across the door (mine49)
    ok = [n for n, d in D.items() if not len(Q) or not (map_coordinates(d, ((Q - gen.LO) / gen.ST).T, order=1, mode="nearest") < 1.).any()]
    if len(ok) >= 3: out.append(dict(q, spot=i, face=[float(x) for x in f], fits=ok))
print(len(out), "of", len(spots), "spots take 3 or more insides; insides per spot", sorted(len(q["fits"]) for q in out))
old = {m["site"] for m in gen.MINES}; pick = []
while len(pick) < WANT:   # the mines that are there stay; then the spot farthest from all chosen ones, with a bonus for a choice of insides
    c = [q for q in out if q not in pick and all(np.hypot(q["p"][0] - p["p"][0], q["p"][1] - p["p"][1]) > APART for p in pick)]
    if not c: break
    pick.append(max(c, key=lambda q: (q["spot"] in old) * 1e6 + 60 * len(q["fits"]) + min([2500.] + [np.hypot(q["p"][0] - p["p"][0], q["p"][1] - p["p"][1]) for p in pick])))
json.dump(pick, open(W + "/doors.json", "w"), indent=1)
for q in pick: print(q["spot"], [round(x) for x in q["p"]], q["hill"], "slope %.0f" % q["slope"], len(q["fits"]), "insides", "" if len(q["fits"]) == len(D) else q["fits"])
print(len(pick), "doors; insides nobody can hold:", [n for n in D if not any(n in q["fits"] for q in pick)])
