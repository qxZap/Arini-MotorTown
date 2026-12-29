"""scan.py <PIECES file> [old]: two faces in one plane anywhere in the drawn cellars? Every pair of neighbouring pieces that occurs in them is looked at once (5 mm), a hit counts
only when somebody in a vault can see it. Racks are looked at shut and slid open. The PIECES come from explore_estate_fit_test.exe, i.e. from the code the game runs.
old = the shipped meshes (work_old) in the shipped arrangement"""
import sys, os, json, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); f = sys.argv[1]; old = "old" in sys.argv; PART = tuple(map(int, sys.argv[-1].split("of"))) if "of" in sys.argv[-1] else (0, 1); sys.argv = sys.argv[:1]; sys.path[:0] = [H, H + "/../house", H + "/../sites2", H + "/../sites"]
from coplanar import faces; from kit import rot; import estate; U = list(estate.SC); M = {u: estate.M[u][:2] for u in U}
if old: M.update({p[17:-4]: (np.load(H + "/work_old/" + p)["v"], np.load(H + "/work_old/" + p)["t"]) for p in os.listdir(H + "/work_old") if p.endswith("npz")}); M["ArchRack"] = M["Arch"]
def pieces(d):
    o = [(U[u], x / 100, y / 100, yaw % 360) for u, x, y, yaw, k in d["list"] if U[u] != "Rubble"]; o.append(("Shaft%d" % d["site"], 0, 0, 0))
    if not old: o += [("OPEN", x + estate.SLIDE * round(-np.sin(np.radians(w))), y + estate.SLIDE * round(np.cos(np.radians(w))), w) for u, x, y, w in o if u == "RackDoor"]
    return o
def put(u, x, y, w, zc): v, t = M["RackDoor" if u == "OPEN" else u]; return v @ rot(w).T + [x, y, -zc if u[:5] == "Shaft" else 0], t
def seen(P, N, V, T, eyes):   # which of the points can be looked at from an eye
    a = V[T[:, 0]]; e1 = V[T[:, 1]] - a; e2 = V[T[:, 2]] - a
    for p, n in zip(P, N):
        o = p + n * .006
        for e in eyes:
            d = e - o
            if n @ d < .08 * np.linalg.norm(d): continue
            h = np.cross(d, e2); q = (e1 * h).sum(1); ok = np.abs(q) > 1e-12; q = np.where(ok, q, 1); s = o - a; u = (s * h).sum(1) / q; c = np.cross(s, e1); w = (c @ d) / q; t = (e2 * c).sum(1) / q
            if not (ok & (u >= -1e-7) & (w >= -1e-7) & (u + w <= 1 + 1e-7) & (t > 1e-6) & (t < 1)).any(): return True
    return False
_r = np.random.default_rng(0).normal(size=(60, 3)); DIR = _r / np.linalg.norm(_r, axis=1)[:, None]
def buried(p, n, V, T):   # quick: nothing gets half a metre away from it
    a = V[T]; k = (a.min(1) < p + .55).all(1) & (a.max(1) > p - .55).all(1); a = a[k]; o = p + n * .006; D = DIR * np.sign(DIR @ n)[:, None]; D = D[D @ n > .08] * .5; e1 = a[:, 1] - a[:, 0]; e2 = a[:, 2] - a[:, 0]
    h = np.cross(D[:, None], e2[None]); q = np.einsum("ijk,jk->ij", h, e1); ok = np.abs(q) > 1e-12; q = np.where(ok, q, 1); s = o - a[:, 0]; u = np.einsum("ijk,jk->ij", h, s) / q; c = np.cross(s, e1); w = (D @ c.T) / q; t = (e2 * c).sum(1)[None] / q
    return (ok & (u >= -1e-7) & (w >= -1e-7) & (u + w <= 1 + 1e-7) & (t > 1e-6) & (t < 1)).any(1).all()
L = [json.loads(l[7:]) for l in open(f) if l.startswith("PIECES")]; pair = {}
for li, d in enumerate(L):
    o = pieces(d); X = np.array([q[1:3] for q in o]); big = [i for i, q in enumerate(o) if q[0][:5] == "Shaft"]
    for i, (u, x, y, w) in enumerate(o):
        pair.setdefault((u,), (li, x, y))
        for j in np.nonzero(np.abs(X - X[i]).max(1) < 5.3)[0]:
            if j <= i or {u, o[j][0]} == {"RackDoor", "OPEN"}: continue
            r = rot(-w)[:2, :2] @ (X[j] - X[i]); pair.setdefault((u, o[j][0], round(r[0], 2) + 0, round(r[1], 2) + 0, (o[j][3] - w) % 360, d["zc"] if big and big[0] in (i, j) else 0), (li, (x + X[j][0]) / 2, (y + X[j][1]) / 2, i, int(j)))
print(len(L), "cellars,", len(pair), "different pairs of neighbours", flush=True); bad = {}; hidden = 0
import time; t0 = time.time()
for num, (key, (li, x, y, *ij)) in enumerate(list(pair.items())[PART[0]::PART[1]]):
    if num % 200 == 0: print(num, round(time.time() - t0), "s,", len(bad), "kinds so far", flush=True)
    d = L[li]; o = pieces(d); zc = d["zc"] / 100; Q = [o[i] for i in ij] if ij else [next(q for q in o if q[0] == key[0])]; x, y = (x, y) if ij else Q[0][1:3]
    ctx = {}
    for m, area, p, n, a, b in faces([put(*q, zc) for q in Q], .005):
        if p[2] < -.05 or p[2] > 5 or (a == b and len(Q) > 1): continue   # (a piece against itself: once, alone)
        w = tuple(np.round(p[:2])); 
        if w not in ctx: ctx[w] = (lambda near: (lambda k: (np.concatenate([v for v, t in near]), np.concatenate([t + c for (v, t), c in zip(near, k)])))(np.cumsum([0] + [len(v) for v, t in near])))([put(*q, zc) for q in o if max(abs(q[1] - p[0]), abs(q[2] - p[1])) < 6 and not (q[0] == "OPEN" and "OPEN" not in key) and not (q[0] == "RackDoor" and "OPEN" in key)]); V, T = ctx[w]
        if buried(p, n, V, T): hidden += 1; continue
        eyes = [np.array([(c % 14 - 7) * 5 + ex, 5 + c // 14 * 5 + ey, ez]) for c, r in enumerate(d["room"]) if r and max(abs((c % 14 - 7) * 5 - p[0]), abs(5 + c // 14 * 5 - p[1])) < 5.2 for ex in (-1.2, 0, 1.2) for ey in (-1.2, 0, 1.2) for ez in (.7, 1.7)]
        if seen([p], [n], V, T, eyes): s = tuple(sorted((Q[a][0], Q[b][0]))); bad.setdefault(s, []).append((area, p.tolist(), np.round(n).tolist(), li, key))
        else: hidden += 1
for s, v in sorted(bad.items(), key=lambda q: -max(a[0] for a in q[1])): v.sort(key=lambda q: -q[0]); print(s, len(v), "places, the biggest", v[0][0], "cm2 at", v[0][1], "facing", v[0][2], "cellar", v[0][3], v[0][4])
print("two faces in one plane that can be seen:", sum(map(len, bad.values())), "; hidden inside something:", hidden)
