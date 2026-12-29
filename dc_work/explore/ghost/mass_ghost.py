"""mass_ghost.py <mazes file> [procs]: many drawn Dark Freighters (explore_ghost_maze_test.exe N) with the real pieces: a standing body (0.78 m wide, 1.72 m tall, steps to 0.46 m) walks from the
pontoon to every room and every thing and back, on a 10 cm grid (rooms are 60 x 48 x 28 of it, so a piece is made into voxels once and stamped)."""
import sys, os, json, time, collections; import numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/..", H + "/../sites", H + "/../sites2"]
from walkcheck import Walk; from mass_core import standing; from kit import rot; from scipy.ndimage import distance_transform_edt; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from multiprocessing import Pool
ST = .1; LO = np.array([-500, -180, -75]); NN = np.array([1020, 380, 210]); NOCOL = set(json.load(open(H + "/work/nocol.json"))); L = [json.loads(l[5:]) for l in open(sys.argv[1]) if l.startswith("MAZE")]; S = {}; base = []
def mesh(n): d = np.load(f"{H}/work/out_SM_EX_Ghost_{n}.npz"); return d["v"], d["t"]
def stamp(n, yaw, f):   # f = the piece's place inside its 10 cm cell
    k = (n, yaw, f)
    if k not in S: v, t = mesh(n); v = v @ rot(yaw).T + np.array(f) / 100; lo = np.floor(v.min(0) / ST - .5).astype(int); hi = np.ceil(v.max(0) / ST + .5).astype(int); S[k] = np.argwhere(Walk(lo * ST, hi * ST + 1e-6, ST).solid([(v, t)])) + lo
    return S[k]
def one(i):
    z = L[i]
    if not base: w = Walk(LO * ST, (LO + NN) * ST, ST); w.n = NN; base.append(w.solid([mesh(n) for n in ("Hull", "Deck", "Gangway", "Hold")]))
    g = base[0].copy()
    for n, x, y, q, yaw in [*z["put"], ["Gen", *z["gen"], 0]]:
        if "SM_EX_Ghost_" + n in NOCOL: continue
        c = np.floor(np.array([x, y, q]) / 10 + .01).astype(int); f = tuple(int(round(v)) % 10 for v in (x, y, q)); p = stamp(n, yaw, f) + c - LO; p = p[((p >= 0) & (p < NN)).all(1)]; g[tuple(p.T)] = True
    I, lab = standing(g); at = np.full(g.shape, -1, np.int32); at[tuple(I.T)] = lab
    def labs(p, r, dz=.6): a = np.round(np.array(p) / ST).astype(int) - LO - [0, 0, 1]; h, v = int(r / ST), int(dz / ST); a0 = np.maximum(a - [h, h, v], 0); q = at[a0[0]:a[0] + h, a0[1]:a[1] + h, a0[2]:a[2] + v + 1]; return set(np.unique(q[q >= 0]).tolist())
    s = labs((-22.1, 17.55, -4.95), 1.); return z["code"], len(z["room"]), [("room", *p) for p in z["room"] if not labs(np.array(p) / 100, 1.7) & s] + [("thing%d" % k, *p) for k, p in enumerate(z["thing"]) if not labs(np.array(p) / 100 - [0, 0, 1.4 if k > 13 else 0 if k > 11 else .8], 1.4) & s]
if __name__ == "__main__":
    t0 = time.time(); bad = []; n = 0
    with Pool(int((sys.argv + ["4"])[2])) as p:
        for c, r, m in p.imap_unordered(one, range(len(L))): n += 1; bad += [(c, m[:4])] if m else []
    print("ghost: %d drawn, %d with a place a body does not get to" % (n, len(bad)), bad[:6], "%.1f min" % ((time.time() - t0) / 60)); sys.exit(bool(bad))
