"""mass_house.py <houses file> [procs]: the drawn houses of explore_house_draw.hpp with the real meshes: a standing body comes from the garden to every hiding place, and no standing room inside is cut off unless its room is nailed shut"""
import sys, json, collections, time; A = sys.argv[1:]; sys.argv = sys.argv[:1]; import numpy as np, floors as F; from floors import B, ST, LO, N, FL; from multiprocessing import Pool
sys.argv += A; T = ["Boards", "Crates", "Junk"]; G = None
SHUT = [(-7.9, -2.4, .3, 5.4, 1), (2.4, 7.9, .3, 5.4, 1), (-7.9, -2.4, .3, 5.4, 2), (2.4, 7.9, .3, 5.4, 2)]
def one(d):
    global G
    if G is None: G = F.base(); globals()["R0"] = {tuple(q) for q in F.reach(G)[:, :3].tolist()}
    g = G | F.solid([B.put(T[t], x / 100, y / 100, FL[f], yaw) for t, f, x, y, yaw in d["put"]]); R = F.reach(g); w = LO + (R + .5) * ST; bad = []
    for h in np.array(d["hide"]) / 100:
        if not ((np.hypot(w[:, 0] - h[0], w[:, 1] - h[1]) < .95) & (np.abs(w[:, 2] - h[2] + .3) < 1.3)).any(): bad.append(("hide", *h))
    I, lab = F.standing(g); u = LO + (I + .5) * ST; s = np.argmin(np.abs(u - F.START).sum(1)); lost = I[lab != lab[s]]; q = LO + (lost + .5) * ST; k = np.zeros(len(q), bool)
    for f in range(4): k |= np.abs(q[:, 2] - FL[f]) < .16
    for (x0, x1, y0, y1, f), on in zip(SHUT, d["shut"]):
        if on: k &= ~((q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1) & (np.abs(q[:, 2] - FL[f]) < .3))
    k &= np.array([tuple(c) in R0 for c in lost.tolist()], bool) if len(lost) else k; n = int(k.sum())
    if n > 40: c = q[k].mean(0).round(1).tolist(); bad.append(("cut off, m2", n * .01, *c))
    return d["code"], bad
if __name__ == "__main__":
    t0 = time.time(); L = [json.loads(l[6:]) for l in open(A[0]) if l.startswith("HOUSE")]; C = collections.Counter(); ex = []
    with Pool(int((A + ["4"])[1])) as p:
        for c, b in p.imap_unordered(one, L, 2):
            C["n"] += 1; C["bad"] += bool(b); [C.update([x[0]]) for x in b]
            if b: ex.append((c, b[:3]))
            if C["n"] % 50 == 0: print(C["n"], "%.0f s" % (time.time() - t0), flush=True)
    print(dict(C), ex[:8]); sys.exit(bool(ex))
