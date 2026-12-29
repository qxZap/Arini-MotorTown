"""rock_doors.py (28 Dec 2026): which cells of rock.py's grid lie free inside the hill behind every door -> work/rock/masks.json: per door 9 x 11 numbers, bit k = level 1 - k (one up, four down).
A second table says where there is only room for a passage (roof 4 m), not for a room (5 m): bits 8 and up = roomy.
Free = no ground of the level within a metre of the whole cell (the rule every older inside was tested by)."""
import json, os; import numpy as np
import gen, porch
from find_mines import world
H = os.path.dirname(os.path.abspath(__file__)); T, own, _, lab = world(); D = json.load(open(H + "/work/pool/doors.json")); M = []; NI, NJ, NK = 9, 11, 6
for d in D:
    g = gen.Ground(T, own, d); m = np.zeros((NI, NJ), int)
    for i in range(NI):
        for j in range(NJ):
            x, y = 10 + 12 * i, 12 * (j - NJ // 2) - 6; Z = g.Z[int(x - 1 - g.x0) + (i == 0):int(x + 13 - g.x0) + 1, int(y - 1 - g.y0):int(y + 13 - g.y0) + 1]; roof = np.where(np.isnan(Z), -1e3, Z).max(2).min(); Z = Z[~np.isnan(Z)]   # roof: the lowest spot of the ground over this cell
            for k in range(NK):
                z = 5.5 * (1 - k)
                if not ((Z > z - 1.2) & (Z < z + 4.8)).any() and roof > z + 4.8: m[i, j] |= 1 << k
                if not ((Z > z - 1.2) & (Z < z + 6.1)).any() and roof > z + 6.1: m[i, j] |= 256 << k
    # only what hangs together with the first cell counts
    seen, q = {(0, NJ // 2, 1)}, [(0, NJ // 2, 1)]; ok = m[0, NJ // 2] >> 1 & 1
    while q and ok:
        a, b, c = q.pop()
        for e in ((a + 1, b, c), (a - 1, b, c), (a, b + 1, c), (a, b - 1, c), (a, b, c + 1), (a, b, c - 1)):
            if e not in seen and 0 <= e[0] < NI and 0 <= e[1] < NJ and 0 <= e[2] < NK and m[e[0], e[1]] >> e[2] & 1: seen.add(e); q.append(e)
    r = np.zeros_like(m)
    for a, b, c in seen: r[a, b] |= 1 << c | (m[a, b] & 256 << c)
    M.append(r.tolist() if ok else None); print("door", d["spot"], "free cells", len(seen) if ok else "FIRST CELL BLOCKED", "per level", [int((r >> k & 1).sum()) for k in range(NK)])
json.dump(M, open(H + "/work/rock/masks.json", "w"))
