"""facing.py: which meshes are seen from their back: rays from outside at the mesh, the first face hit must face the ray (the game does not draw backs).
python facing.py <out_*.npz ...>   prints the share of first hits on a back, worst first"""
import sys, numpy as np
R = []
for f in sys.argv[1:]:
    d = np.load(f); P = d["v"][d["t"]].astype(float); e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; n = np.cross(e1, e2); r = np.random.default_rng(1); c = P.reshape(-1, 3); lo, hi = c.min(0), c.max(0); L = np.linalg.norm(hi - lo); bad = hit = 0
    for _ in range(400):
        g = P[r.integers(len(P))].mean(0); D = r.normal(size=3); D /= np.linalg.norm(D); o = g - D * L * 1.2
        h = np.cross(D, e2); de = (e1 * h).sum(1); de = np.where(np.abs(de) < 1e-12, 1e18, de); s = o - P[:, 0]; u = (s * h).sum(1) / de; k = np.cross(s, e1); v = (k @ D) / de; t = (e2 * k).sum(1) / de
        t = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0), t, 1e18); i = t.argmin()
        if t[i] < 1e17: hit += 1; bad += (n[i] @ D > 0) and not ((np.abs(t - t[i]) < 1e-3) & (n @ D < 0)).any()
    R.append((bad / max(hit, 1), f.replace("\\", "/").rsplit("/", 1)[1][4:-4], len(P)))
for b, f, k in sorted(R, reverse=True): 
    if b > .01: print(f"{b:5.0%}", f, k)
print(len(R), "meshes,", sum(b > .01 for b, *_ in R), "over 1 %")
