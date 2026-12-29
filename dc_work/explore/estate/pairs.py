"""pairs.py: every way two pieces of a cellar can stand next to each other, looked at for faces in one plane (they flicker). Two faces need two pieces, so all pairs = all cellars.
python pairs.py [old]   (old = the meshes that shipped, work/out_*.npz; otherwise estate.py's meshes of now)"""
import sys, os, tempfile, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/.."]; sys.path.insert(1, H + "/../house"); sys.path[2:2] = [H + "/../sites2", H + "/../sites"]; old = "old" in sys.argv; sys.argv = sys.argv[:1]
from coplanar import faces; from kit import rot
if old: import glob; M = {os.path.basename(p)[17:-4]: (np.load(p)["v"], np.load(p)["t"]) for p in glob.glob(H + "/work/out_SM_EX_Estate_*.npz")}
else: from estate import M
W, HALF = [("Wall",), ("WallRack",), ("Arch",), ("Arch", "Gate"), ("Arch" if old else "ArchRack", "RackDoor", "Scrape"), ("Fallen",)], 2.5
if not old: W.append(("ArchRack", "OPEN"))
def at(u, x, y, yaw): v, t = M["RackDoor" if u == "OPEN" else u][:2]; return u, (v + ([0, 2.01, 0] if u == "OPEN" else 0)) @ rot(yaw).T + [x, y, 0], t
G = {}
for a in W: G["+".join(a)] = [at(u, 0, 0, 0) for u in a] + [at("Vault", s * HALF, 0, 0) for s in (-1, 1)]
G["vaults"] = [at("Vault", x, y, 0) for x in (0, 5) for y in (0, 5)]; G["well"] = [at("VaultWell", 0, 0, 0)]
two = lambda a: [0] + ([180] if a[0] in ("ArchRack",) else [])
for i, a in enumerate(W):
    for b in W[i:]:
        for ya in two(a):
            for yb in two(b): G["/".join(("+".join(a), "+".join(b))) + " line %d %d" % (ya, yb)] = [at(u, 0, 0, ya) for u in a] + [at(u, 0, 5, yb) for u in b]; G["/".join(("+".join(a), "+".join(b))) + " corner %d %d" % (ya, yb)] = [at(u, 0, 0, ya) for u in a] + [at(u, 2.5, 2.5, 90 + yb) for u in b]
for u in ("Casks", "Tun", "Crates", "Table"): G["dressing " + u] = [at("Vault", 0, 0, 0), at("Wall", 2.5, 0, 0), at(u, 2.26, 0, 180)]
G["wheel"] = [at("Vault", 0, 0, 0), at("Wall", 2.5, 0, 0), at("Wheel", 2.22, 0, 180)]
bad = 0
for n, P in G.items():
    for m, area, p, d, x, y in faces([(q[1], q[2]) for q in P], .005): bad += 1; print("%-44s %5.0f cm2 at %s facing %s  %s - %s" % (n, area, p, d, P[x][0], P[y][0]))
print(len(G), "ways,", bad, "with two faces in one plane")
