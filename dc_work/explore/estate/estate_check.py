"""estate_check.py: puts a drawn cellar together the way explore_estate.hpp does, and walks it from the garden gate: every vault that needs no rope, both wheels, every
hiding place, the stairs. python estate.py check"""
import json, os, numpy as np, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/.."]
from walkcheck import Walk; from kit import rot
NX, NY, C = 14, 11, 5.; WALL, OPEN, GATE1, GATE2, RACK, FALLEN = range(6); cell = lambda a: np.array([(a % NX - 7) * C, 5 + a // NX * C])
def cellar(m, open_=True, more=()):   # -> [(unit, x, y, z, yaw)] in metres: the game's own list (explore_estate_fit_test.exe), the gates up; open_: the racks slid into the wall, otherwise shut
    from estate import SC, SLIDE; U = list(SC); o = []
    for u, x, y, w, k in m["list"]:
        n = U[u]
        if n in ("Gate", "Scrape", "Rubble") + tuple(more): continue
        q = np.radians(w); s = SLIDE if n == "RackDoor" and open_ else 0; o.append((n, x / 100 - s * round(np.sin(q)), y / 100 + s * round(np.cos(q)), 0, w))
    return o
def run(M, SITES, only=None):
    L = [json.loads(l[7:]) for l in open(os.environ.get("PIECES", H + "/work/pieces.txt")) if l.startswith("PIECES")]
    for m in L if only is None else L[only:only + 1]:
        s = SITES[m["site"]]; I = cellar(m); zc = s["zc"]; w = Walk((-38.5, -4, zc - .6), (33.5, 59, zc + 5), .125); g = w.solid([(M[u][0] @ rot(yaw).T + [x, y, z + zc], M[u][1]) for u, x, y, z, yaw in I] + [M["Shaft%d" % m["site"]][:2]])
        w.flood(g, (*cell(7), zc)); G = {}
        for a in range(NX * NY):
            for d in (0, 1):
                b = a + (1, NX)[d]
                if (d == 0 and a % NX == NX - 1) or b >= NX * NY: continue
                if (m["right"], m["up"])[d][a] in (OPEN, GATE1, GATE2, RACK): G.setdefault(a, []).append(b); G.setdefault(b, []).append(a)
        see, Q = {7}, [7]
        for a in Q: [(see.add(b), Q.append(b)) for b in G.get(a, []) if b not in see]
        bad = [a for a in see if not w.reach((*cell(a), zc), 1.2)]; ghost = [a for a in range(NX * NY) if m["room"][a] and a not in see and w.reach((*cell(a), zc), 1.2)]; print("estate", m["site"], sum(m["room"]), "vaults,", len(see), "without a rope; not walkable:", bad or "none", "; walkable though a fallen vault is in between:", ghost or "none", ";", len(I), "pieces"); assert not bad and not ghost
        k = m["site"]; w = Walk((-6, -24, zc - .6), (6, 7, 3), .1); w.flood(w.solid([M["Shaft%d" % k][:2], M["Ruin%d" % k][:2]] + [(M["Vault"][0] + [0, 5, zc], M["Vault"][1])]), (0, 4.5, 0)); down = w.reach((*cell(7), zc), 1.0); print("  from the hall down the tower to the first vault:", down, "; at the front steps' top:", w.reach((0, -10, 0), .8)); assert down
