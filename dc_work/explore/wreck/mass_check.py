"""mass_check.py <mazes file> [procs]: many drawn ships of explore_decks2.hpp with the real pieces: a standing body (0.78 m wide, 1.72 m tall, steps to 0.46 m) walks from the open
ways in to every room, wheel and hiding place and back, bulkheads open, on a 10 cm grid (rooms are 60 x 48 x 28 of it, so a piece is made into voxels once and stamped)."""
import sys; A = sys.argv[1:]; sys.argv = sys.argv[:1] + ["none"]; import os, time, collections; H0 = os.path.dirname(os.path.abspath(__file__)); s_ = open(H0 + "/" + os.environ.get("CHECK", "wrecks_check.py"), encoding="utf8").read().replace('W + "/mazes.txt"', repr(A[0])); exec(s_[s_.index("import sys"):s_.index("bad = 0")])
sys.argv = sys.argv[:1] + A   # the other processes read it again
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from multiprocessing import Pool
sys.path.insert(0, H0 + '/..'); from mass_core import standing, swimming; ST, stamps, base = .1, {}, {}; UN = 14   # units 0..13 stand always; the plates (14..) are open here
def stamp(n, yaw):
    if (n, yaw) not in stamps: v, t = get(n); v = v @ rot(yaw).T; lo = np.floor(v.min(0) / ST - .5).astype(int); hi = np.ceil(v.max(0) / ST + .5).astype(int); g = Walk(lo * ST, hi * ST + 1e-6, ST).solid([(v, t)]); stamps[n, yaw] = lo, np.argwhere(g)
    return stamps[n, yaw]
def one(i):
    z = L[i]; s = SI[z["site"]]; k = kits[s["kit"] == "L"]; c = s["cfg"]; R = np.array(z["rooms"], float); lo = np.round(np.array([c["x0"], -12, c["z"][0]]) / ST).astype(int) - [8, 8, 6]; n = np.array([c["nx"] * 60 + 16, 256, int(round((c["z"][-1] - c["z"][0]) / ST)) + 28 + 34])
    if s["id"] not in base:
        P = [get("SM_EX_Wreck_" + s["name"] + p) for p in s["parts"]]
        if s["hall"]: v, t = get("SM_EX_Wreck_" + s["hall"]); h = c["hall"]; P.append((v + [c["x0"] + (h[2] + h[3] + 1) / 2 * 6, 0, c["z"][h[0]]], t))
        w = Walk(lo * ST, lo * ST + n * ST + 1e-6, ST); w.n = n; base[s["id"]] = w.solid(P)
    g = base[s["id"]].copy()
    for u, x, y, q, yaw in z["put"]:
        if u == 12 or u >= UN: continue
        o, p = stamp(k[u], yaw); p = p + o - lo + np.round(np.array([x, y, q]) / 100 / ST).astype(int); p = p[((p >= 0) & (p < n)).all(1)]; g[tuple(p.T)] = True
    I, lab = standing(g); m = int(lab.max()) + 1; at = np.full(g.shape, -1, np.int32); at[tuple(I.T)] = lab; top = n[2] - 1 if s["sea"] is None else int(s["sea"] / ST) - lo[2]
    if top > 5:   # under water a swimmer: his parts of the water hang together with the floors under them (and with a stair that comes out of it)
        w = swimming(g, top); q = I[I[:, 2] < top - 4]; e = np.c_[at[tuple(q.T)], w[q[:, 0], q[:, 1], q[:, 2] + 3]]; e = np.unique(e[e[:, 1] > 0], axis=0); _, u = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1] - 1 + m)), shape=(m + int(w.max()) + 1,) * 2), directed=False); sw = np.where(w > 0, u[np.maximum(w, 1) - 1 + m], -1); at = np.where(at >= 0, u[np.maximum(at, 0)], -1); at[:, :, :top] = np.where(at[:, :, :top] >= 0, at[:, :, :top], sw)
    big = np.bincount(at[at >= 0])
    def labs(p, r, dz=.6): a = np.round(np.array(p) / ST).astype(int) - lo - [0, 0, 1]; h, v = int(r / ST), int(dz / ST); a0 = np.maximum(a - [h, h, v], 0); q = at[a0[0]:a[0] + h, a0[1]:a[1] + h, a0[2]:a[2] + v + 1]; return set(np.unique(q[q >= 0]).tolist())
    ways = set()
    for w_ in z["ways"]: ways |= {l for l in labs(np.array(w_) / 100, 1.7) if big[l] > 300}
    if h := c["hall"]: X0, X1 = c["x0"] + h[2] * 6 - 3, c["x0"] + h[3] * 6 + 9; q_ = R / 100; air = (q_[:, 0] > X0) & (q_[:, 0] < X1) & (abs(q_[:, 1]) < 7) & (q_[:, 2] > c["z"][h[0]] + 1); R = R[~air]   # over the hall's floor there is only air
    miss = [(k, *(np.array(p[:3]) / 100 + np.array([0, 0, d])).round(1).tolist()) for k, q, r, d in (("room", R, 1.7, 0), ("hide", z["hide"], 1.3, -.8), ("wheel", z["wheel"], 1.3, 0)) for p in q if not labs(np.array(p[:3]) / 100 + [0, 0, d], r) & ways]
    return z["site"], z["code"], len(R), miss
if __name__ == "__main__":
    t0 = time.time(); T = collections.Counter(); bad = collections.Counter(); ex = {}; order = sorted(range(len(L)), key=lambda i: L[i]["site"])
    with Pool(int((A + ["4"])[1])) as p:
        for s, c, n, m in p.imap_unordered(one, order, 1):
            T[s] += 1; print(s, c, "%.0f s" % (time.time() - t0), m or "", flush=True)
            if m: bad[s] += 1; ex.setdefault(s, []).append((c, m[:4]))
    for s in T: print("%-9s %d drawn, %d with a place a body does not get to" % (s, T[s], bad[s]), ex.get(s, [])[:4])
    print("%.0f min" % ((time.time() - t0) / 60)); sys.exit(bool(bad))
