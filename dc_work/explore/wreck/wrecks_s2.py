"""wrecks.py (27 Dec 2026): the other ghost ships, the liners and the submarines for the game. Metres, x toward the bow. The outside of each one is made here;
the inside is drawn from a code by mt_loader/plugins/explore_decks.hpp out of the unit pieces (the first ghost ship's, and a second set in wood and cream
for the liners). -> work/out_*.npz (export.py), mt_loader/plugins/explore_wrecks_cfg.inc (the test's too) and explore_wrecks.inc.   python wrecks.py"""
import os, sys, json, glob; import numpy as np
from kit_path import *; import heap29; W = H + "/work_s2"
CX, CY, RISE, DR = 6.0, 4.8, 2.8, 32
PAINT, STEEL, RUST, DARK, FLOOR, WOOD = (.42, .47, .43), (.34, .36, .36), (.40, .23, .14), (.13, .14, .14), (.25, .24, .22), (.42, .30, .18)
IV, OAK, BRASS, GLASS = (.46, .43, .34), (.30, .18, .10), (.55, .40, .16), (.05, .07, .08)
SC, FLAG = {}, {}
def sc(n, main="Kit", col=True): SC[n] = Scene2(len(SC) + 40); FLAG[n] = (main, col); return SC[n]
# ---- the unit pieces a liner has of its own ----
S = sc("LFloor"); S.slab(-CX / 2, CX / 2, -CY / 2, CY / 2, 0, .14, OAK, plank=.4)
S = sc("LHole"); S.slab(-CX / 2, CX / 2, -CY / 2, CY / 2, 0, .14, OAK, hole=(-2.0, 2.0, -.8, .8), plank=.4)
for s in (-1, 1): S.beam((-.9, s * .83, .95), (2.05, s * .83, .95), .06, BRASS); [S.beam((x, s * .83, -.05), (x, s * .83, .95), .05, BRASS) for x in (-.9, .6, 2.05)]
S.beam((2.07, -.83, .95), (2.07, .83, .95), .06, BRASS)
S = sc("LStairs"); S.stairs((2.0, 0, 0), (-1.8, 0, RISE), 1.4, OAK)
for n, l, door in (("LWallX", CX, 0), ("LWallXDoor", CX, 1), ("LWallY", CY, 0), ("LWallYDoor", CY, 1)):
    S = sc(n); S.wall((-l / 2, 0), (l / 2, 0), 0, 2.66, .12, IV, [(l / 2, 1.47, .02, 2.25)] if door else (), panel=.8)
    for a, b in (((-l / 2, -.76), (.76, l / 2)) if door else ((-l / 2, l / 2),)): S.box(((a + b) / 2, 0, .45), (b - a, .17, .9), OAK); S.box(((a + b) / 2, 0, .92), (b - a, .2, .06), BRASS)
    if door: S.box((1.30, .16, 1.1), (1.0, .06, 2.1), OAK, rot(3)); S.box((1.60, .22, 1.1), (.18, .05, .05), BRASS, rot(3)); S.beam((-.76, 0, 2.3), (.76, 0, 2.3), .17, OAK); [S.beam((q, 0, 0), (q, 0, 2.3), .16, OAK) for q in (-.79, .79)]
S = sc("Plate"); S.box((0, -.13, 1.13), (1.72, .07, 2.24), (.30, .20, .13)); [S.box((x, -.13, 1.13), (.08, .13, 2.24), DARK) for x in (-.76, .76)]; [S.box((0, -.13, z), (1.72, .12, .08), DARK) for z in (.25, 1.13, 2.0)]; S.tube([(0, -.21, 1.35), (0, -.19, 1.35)], .24, STEEL, 14)   # the bulkhead in a doorway
S = sc("Wheel"); S.box((-.02, 0, 1.25), (.10, .7, .9), STEEL); S.tube([(0, 0, 1.3), (.22, 0, 1.3)], .06, DARK, 10); q = np.arange(13) * np.pi / 6; [S.beam((.22, .32 * np.cos(a), 1.3 + .32 * np.sin(a)), (.22, .32 * np.cos(b), 1.3 + .32 * np.sin(b)), .05, (.55, .12, .06)) for a, b in zip(q[:-1], q[1:])]; [S.beam((.22, 0, 1.3), (.22, .31 * np.cos(a), 1.3 + .31 * np.sin(a)), .04, (.55, .12, .06)) for a in q[:12:3]]; [S.tube([(-.02, y, 0), (-.02, y, 2.64)], .05, RUST, 8) for y in (-.28, .28)]
S = sc("Pool", "Water", False); S.box((0, 0, -.01), (5.86, 4.66, .02), (.05, .10, .11))   # the surface in a room with trapped air
# ---- outsides ----
def shell(S, xs, sect, keep=lambda x, y, z: True, col=DARK, th=.16, closed=False, seed=1, r0=.35):
    """a plate hull from its cross sections: outer and inner face, and a rim round every hole, so it stays a closed solid"""
    P = np.array([sect(x) for x in xs]); n, k = P.shape[:2]; K = k if closed else k - 1; du = np.gradient(P, axis=0); dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if closed else np.gradient(P, axis=1); nr = np.cross(du, dv); nr /= np.linalg.norm(nr, axis=2)[..., None] + 1e-9
    c = P.mean(1, keepdims=True) * (1, 0, 1); nr *= np.sign(((P - c) * nr).sum(2))[..., None]; V = np.concatenate([P.reshape(-1, 3), (P - nr * th).reshape(-1, 3)]); ix = lambda i, j, s: s * n * k + i * k + j % k; T = []; on = np.zeros((n - 1, K), bool)
    for i in range(n - 1):
        for j in range(K): m = (P[i, j] + P[i + 1, j] + P[i, (j + 1) % k] + P[i + 1, (j + 1) % k]) / 4; on[i, j] = keep(*m)
    live = lambda i, j: 0 <= i < n - 1 and (closed or 0 <= j < K) and on[i, j % K]; a0, b0, c0 = P[0, 0], P[1, 0], P[0, 1]; out = np.dot(np.cross(b0 - a0, c0 - a0), nr[0, 0]) > 0
    def quad(a, b, c_, d, f): T.extend([(a, b, c_), (a, c_, d)] if f else [(a, c_, b), (a, d, c_)])
    for i in range(n - 1):
        for j in range(K):
            if not on[i, j]: continue
            q = [ix(i, j, 0), ix(i + 1, j, 0), ix(i + 1, j + 1, 0), ix(i, j + 1, 0)]; r = [e + n * k for e in q]; quad(*q, out); quad(*r, not out)
            for e, (di, dj) in ((0, (0, -1)), (1, (1, 0)), (2, (0, 1)), (3, (-1, 0))):
                if not live(i + di, j + dj): quad(q[(e + 1) % 4], q[e], r[e], r[(e + 1) % 4], out)
    T = np.array(T); m = V[T].mean(1); m = np.repeat((m[::2] + m[1::2]) / 2, 2, 0); S.add(V, T, mix(m, col, r0, seed), .08); return V, T
def mix(m, col, r0, seed): b = np.array([col(*q) for q in m]) if callable(col) else np.broadcast_to(col, (len(m), 3)); r = np.clip(.8 * noise(m[:, 0], m[:, 1], m[:, 2], 6, seed) + .3 * noise(m[:, 0], m[:, 1], m[:, 2] * .4, 1.8, seed + 2) + r0, 0, .95)[:, None]; return b * (1 - r) + np.array(RUST) * r
def hb_ship(L, B, sharp=3.2, full=5.): return lambda x: B / 2 * np.clip(1 - (abs(x) / (L / 2 + .5)) ** (sharp if x > 0 else full), .02, 1) ** .7
PROF = [(0, 0), (.62, 0), (.9, .1), (1, .3), (1, .5), (1, .7), (1, .85), (1, 1)]; loop = [(-w, z) for w, z in PROF[::-1]] + PROF[1:]
def ship_sect(hb, H, rake=4): return lambda x: [(x + (rake * (z - .5) if x > 0 and hb(x) < hb(0) * .6 else 0), hb(x) * w * (1 if z > .28 else min(1, .55 + .45 * hb(x) / hb(0))), z * H) for w, z in loop]
def slabs(S, xs, hy, z, holes, col, th=.3):
    """a main deck with rectangular holes (x0, x1, y0, y1)"""
    xs = sorted({*[float(q) for q in xs], *[float(q) for h in holes for q in h[:2]]})
    for a, b in zip(xs[:-1], xs[1:]):
        if b - a < .05: continue
        m = (a + b) / 2; y = min(hy(a), hy(b)) - .12; hs = sorted(h[2:] for h in holes if h[0] < m < h[1]); u = -y
        for y0, y1 in hs + [(y, y)]:
            if y0 - u > .05: S.box((m, (u + y0) / 2, z - th / 2), (b - a, y0 - u, th), col)
            u = max(u, y1)
def house_(S, x0, x1, w, z, h, col, win=True):
    """a deck house: a closed box with a band of dark windows"""
    S.box(((x0 + x1) / 2, 0, z + h / 2), (x1 - x0, w, h), col)
    if win: [S.box((x, s * (w / 2 + .02), z + h * .6), (1.5, .1, 1.0), GLASS) for x in np.arange(x0 + 1.4, x1 - 1, 2.6) for s in (-1, 1)]; [S.box((x, y, z + h * .6), (.1, 1.3, 1.0), GLASS) for x in (x0 - .02, x1 + .02) for y in np.arange(-w / 2 + 1.2, w / 2 - 1, 2.2)]
def companion(S, ex, DT, col=PAINT):   # the way down from the main deck: the hut over the stairs, open toward the stern
    E0, E1 = ex - 2.0, ex + 2.0; [S.wall((E0 + .3, s * .98), (E1 + .4, s * .98), DT - .02, DT + 2.35, .12, col) for s in (-1, 1)]; S.wall((E1 + .34, -.95), (E1 + .34, .95), DT - .02, DT + 2.35, .12, col); S.box((ex + .3, 0, DT + 2.42), (4.6, 2.3, .14), RUST)
def gangway(n, SEA, DT, y0, x1):
    """a pontoon at the ship's side and the stairs from it to the main deck; y0 = the ship's side there, x1 = where they reach the deck"""
    G = sc(n + "Gangway", "Ext"); GY = y0 + 1.15; run = (DT - SEA - .45) * 1.55; GX0 = x1 - run; G.box((GX0 - 2.6, GY, SEA + .1), (6.4, 3.4, .7), (.26, .25, .22)); [G.tube([(GX0 - 5.2 + i * 2.6, GY + s * 1.2, SEA - .5), (GX0 - 4.0 + i * 2.6, GY + s * 1.2, SEA - .5)], .42, RUST, 10) for i in range(3) for s in (-1, 1)]
    G.stairs((GX0, GY, SEA + .45), (x1, GY, DT + .02), 1.6, RUST, int(np.ceil((DT - SEA) / .2))); G.box((x1 + 1.6, GY - .85, DT - .06), (3.2, 3.4, .16), RUST); k = int(run / 1.8); [G.beam((x, GY + .83, z), (x, GY + .83, z + 1.0), .05, RUST) for x, z in [(GX0 + (i + .3) * 1.8, SEA + .45 + (i + .3) * 1.8 / run * (DT - SEA - .45)) for i in range(k)]]; G.beam((GX0 + .3, GY + .83, SEA + 1.6), (x1, GY + .83, DT + 1.0), .05, RUST)
    [G.beam(a, b, .05, RUST) for a, b in (((x1, GY + .8, DT + 1), (x1 + 3.15, GY + .8, DT + 1)), ((x1 + 3.15, GY - 1.6, DT + 1), (x1 + 3.15, GY + .8, DT + 1)), ((x1 + 3.15, GY + .8, DT), (x1 + 3.15, GY + .8, DT + 1)), ((x1, GY + .8, DT), (x1, GY + .8, DT + 1)))]
    G.stairs((GX0 - 8.8, GY, SEA - 1.9), (GX0 - 5.8, GY, SEA + .45), 2.4, RUST, 12); return (GX0 - 2.6, GY, SEA + .45)
def throat(S, x, s, y0, y1, z, col=RUST):   # from a room's doorway at y0 out to the hull's skin at y1
    a, b = s * y0, s * y1; m, l = (a + b) / 2, abs(b - a) + .5; S.box((x, m, z - .07), (1.9, l, .14), col); S.box((x, m, z + 2.42), (1.9, l, .14), col); [S.box((x + q * .9, m, z + 1.17), (.1, l, 2.6), col) for q in (-1, 1)]; S.wall((x - 3, s * (y1 + .1)), (x + 3, s * (y1 + .1)), z - 1.2, z + 3.6, .2, col, [(3, 1.7, z, z + 2.35)], panel=1)
def hall(n, nc, nd, style, sky):
    """the great room, nc columns x 3 rows x nd decks: galleries round an open middle, one flight of stairs up to the first gallery (the galleries above are reached from the decks round them: a flight between galleries would start over the open middle); origin = middle of its lowest floor"""
    S = sc(n); X, Y = nc * CX / 2, 1.5 * CY; wood = style == "grand"; F_, R_ = (OAK, BRASS) if wood else (FLOOR, RUST); X2, Y2 = X - CX, CY / 2
    for k in range(nd):
        z = RISE * k; S.slab(-X, X, -Y, Y, z, .14, F_, hole=(-X2, X2, -Y2, Y2) if k else None, plank=.6 if wood else 1.2)
        if k:
            fl = -X2 if k % 2 else X2   # the flight that comes up from below lands at this end
            for y in (-Y2, Y2): S.beam((-X2, y, z + 1), (X2, y, z + 1), .08, R_); [S.beam((x, y, z), (x, y, z + 1), .05, R_) for x in np.linspace(-X2, X2, int(X2 * 2 / 1.0) + 1)]
            for e in (-X2, X2):
                for a, b in (((-Y2, -.85), (.85, Y2)) if e == fl and k == 1 else ((-Y2, Y2),)): S.beam((e, a, z + 1), (e, b, z + 1), .08, R_); [S.beam((e, y, z), (e, y, z + 1), .05, R_) for y in np.linspace(a, b, 3)]
        if k == 0 and nd > 1: e = -X2 if not k % 2 else X2; S.stairs((e + np.sign(-e) * 3.8, 0, z), (e, 0, z + RISE), 1.6, F_ if wood else RUST)
        [S.tube([(x, y, z), (x, y, z + RISE - .14)], .22 if wood else .13, IV if wood else STEEL, 12) for x in (-X2 - .3, X2 + .3) for y in (-Y2 - .3, Y2 + .3)]
    if style == "grand":
        zc = RISE * nd; S.box((-X2 - .55, 0, RISE + 1.6), (.3, 2.6, 2.4), OAK); S.tube([(-X2 - .38, 0, RISE + 1.8), (-X2 - .32, 0, RISE + 1.8)], .7, IV, 20); S.tube([(1.39, .50, zc + 3.32), (1.1, .6, zc - 1.6)], .04, DARK, 6); [S.tube([(1.1 + 1.1 * np.cos(q), .6 + 1.1 * np.sin(q), zc - 1.9), (1.1 + 1.1 * np.cos(q), .6 + 1.1 * np.sin(q), zc - 1.5)], .07, BRASS, 8) for q in np.arange(0, 6.28, .8)]; [S.beam((1.1, .6, zc - 1.6), (1.1 + 1.1 * np.cos(q), .6 + 1.1 * np.sin(q), zc - 1.8), .05, BRASS) for q in np.arange(0, 6.28, .8)]; S.heap((X2 - 1.5, 1.4, 0), 1.2, .8, .6, OAK, 18, (.12, .4))
    if style == "engine":
        for x in np.arange(-X2 + 4.4, X2 - 3.8, 2.0): S.tube([(x, -1.3, .1), (x, -1.3, 3.2)], .55, (.36, .34, .20), 12); S.tube([(x, -1.3, 3.2), (x, -1.3, 3.6)], .3, STEEL, 10)
        S.box((0, -1.3, .75), (2 * X2 - 5, 1.9, 1.3), (.36, .34, .20)); [S.tube([(-X, s * 6.6, z), (X, s * 6.6, z)], .16, RUST, 8) for s in (-1, 1) for z in (2.35,)]; [S.box((x, s * 6.6, 2.57), (.08, .08, .22), RUST) for x in np.arange(-X + 2, X - 1, 4.) for s in (-1, 1)]; S.tube([(-X + .6, 5.6, 1.1), (X - 1, 5.6, 1.1)], .28, STEEL, 14); [S.box((x, 5.6, .43), (.3, .5, .88), RUST) for x in np.arange(-X + 1.6, X - 1.2, 4.)]
    if style == "hold": [S.box((x, y, 1.22 + z), (5.6, 2.3, 2.42), c, rot(a)) for x, y, z, a, c in ((-X2 + 8.6, 1.1, 0, 3, (.16, .24, .30)), (X - 3.4, 5.9, 0, 0, (.35, .16, .12)), (-X + 3.3, -5.9, 0, 0, (.18, .28, .20)))]; S.heap((0, -1.3, 0), 1.5, .8, .7, RUST, 22, (.15, .4))
    if style == "cars":
        for x, y, a, c in ((-X + 4, -5.2, 4, (.35, .12, .08)), (-2, -5.4, -3, (.40, .40, .36)), (5, -5.0, 8, (.10, .18, .25)), (-6.5, 5.2, 182, (.30, .28, .12)), (2, 5.4, 176, (.16, .22, .16)), (X - 4, 5.0, 170, (.4, .4, .42))):
            R = rot(a); q = lambda *p: np.array([x, y, 0]) + R @ np.array(p, float); S.box(q(0, 0, .62), (4.3, 1.75, .55), c, R); S.box(q(-.2, 0, 1.12), (2.2, 1.5, .5), GLASS, R); [S.tube([q(u, v - .1, .33), q(u, v + .1, .33)], .33, DARK, 12) for u in (-1.35, 1.35) for v in (-.8, .8)]
    return S
SITES = []
def site(**k): k.setdefault("ways", []); k.setdefault("hall", None); k.setdefault("yaw", 0); k.setdefault("sea", None); SITES.append(k); return k
def widths(x0, nx, z, hb, top=2.66):   # rows a column has: the room's four corners must stay inside the hull
    o = []
    for zz in z: o.append([next((n for n in (5, 3, 1) if min(hb(x, q) for x in (x0 + c * CX - .1, x0 + (c + 1) * CX + .1) for q in (zz - .1, zz + top)) >= n * CY / 2 + .25), 0) for c in range(nx)])
    return o
def raw_hull(n, scale, DT, holes, side, col):
    """the ghost ship's own hull at another size, with holes: `holes` through the main deck, `side` boxes (x0, x1, y0, y1, z0, z1) through the skin"""
    S = sc(n + "Hull", "Hull"); SL = np.array(scale); zd = 7.07 * SL[2]
    for q in json.load(open(REPO + "/dc_work/boats_1226/large/geom/SM_ContainerShip_Hull.json")):
        P = (np.array(q["v"]) / 100 * SL)[np.array(q["t"]).reshape(-1, 3)]; small = "StreetRacer" in q["slot"]; P = P if small else fine(P, 3.2)[0]; v = P.reshape(-1, 3); t = np.arange(len(v)).reshape(-1, 3); m = P.mean(1); lo, hi = P.min(1), P.max(1); cut = np.zeros(len(P), bool)
        for x0, x1, y0, y1 in holes: cut |= (np.abs(m[:, 2] - zd) < .4) & (hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1)
        for x0, x1, y0, y1, z0, z1 in side: cut |= (hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)
        base = DARK if q["slot"] == "Windows" else (.45, .47, .45) if q["slot"] == "Body_1" else col; S.add(v, t[~cut][:, ::-1], mix(m, base, .4, 5)[~cut], .08)
    return S
# hull widths of that mesh at three heights, measured once (its long plates have few points): x -> half width, unscaled
RAWW = json.load(open(W + "/raww.json"))   # raww.py
def raw_hb(scale):
    g = np.array(RAWW["w"]); xs, zs = np.array(RAWW["x"]), np.array(RAWW["z"])
    def hb(x, z): x, z = x / scale[0], z / scale[2]; j = int(np.clip(np.searchsorted(zs, z) - 1, 0, len(zs) - 1)); return float(np.interp(x, xs, g[j])) * scale[1]
    return hb
def edge(hb, DT): return lambda x: hb(x, DT - .2)

# ==== B1: 225 m, two flooded decks, a hold in the middle ====
sc1 = (1.55, 1.3, 1.25); z = [-8.1, -5.3, .3, 3.1, 5.9]; DT, SEA, x0, nx = 8.82, -1.4, -90., 29; hb = raw_hb(sc1); w = widths(x0, nx, z, hb); ec = 22; ex = x0 + (ec + .5) * CX; gc = 9; gx = x0 + (gc + .5) * CX; yo = w[0][gc] * CY / 2; ys = hb(gx, z[1] + 1)
S = raw_hull("Giant", sc1, DT, [(ex - 2, ex + 2, -.85, .85)], [(gx - 1.2, gx + 1.2, 6, 30, z[1] - .2, z[1] + 2.4)], (.20, .16, .16)); D = sc("GiantDeck", "Ext"); slabs(D, np.arange(-76, 86, 4.), edge(hb, 8.0), DT, [(ex - 2, ex + 2, -.85, .85)], FLOOR); companion(D, ex, DT); throat(D, gx, 1, w[1][gc] * CY / 2, ys, z[1])
for x in (-46, -8, 28, 66): D.box((x, 0, DT + 1.4), (3, 3, 2.8), STEEL); D.tube([(x, 0, DT + 2.8), (x, 0, DT + 15)], 1.1, RUST, 14); D.beam((x, 0, DT + 13.5), (x + 21, 5, DT + 20), 1.1, RUST); D.beam((x + 21, 5, DT + 20), (x + 19, 6, DT + 6), .1, DARK)
for x in (-27, 10): D.box((x, 0, DT + .8), (22, 23, 1.6), (.22, .24, .24)); [D.box((x + i * 6.4, j * 2.7, DT + 1.6 + 1.22 + 2.45 * l), (6.1, 2.45, 2.44), c, rot(a)) for i, j, l, a, c in ((-1, -2, 0, 0, (.35, .16, .12)), (-1, 0, 0, 2, (.16, .24, .3)), (0, 1, 0, 0, (.18, .28, .2)), (0, -3, 0, 0, (.38, .28, .12)), (0, -3, 1, 1, (.3, .3, .3)), (1, 2, 0, -4, (.35, .16, .12)))]
hall("GiantHall", 5, 3, "hold", 0); foot = gangway("Giant", SEA, DT, hb(0, 8.0), -1.3)   # (the gap in the hull's own bulwark is amidships)
site(id="ghostbig", name="Giant", at=(-1250, 18250), z=-223.74 - SEA, sea=SEA, cfg=dict(x0=x0, nx=nx, z=z, wet=2, w=w, leg=40, pockets=.10, least=8, ways=[(4, ec, 2, 4), (1, gc, 2 + w[1][gc] // 2, 1)], hall=(2, 4, 12, 16, 1, 3)), hall="GiantHall", kit="S", parts=["Hull", "Deck", "Gangway"], foot=foot, view=(-150, 170, 45), DT=DT, L=225)
# ==== B2: a tanker, dark and dry, the engine room as its middle ====
sc2 = (1.25, 1.0, 1.1); z = [-3.55, -.75, 2.05, 4.85]; DT, SEA, x0, nx = 7.77, -5.3, -72., 23; hb = raw_hb(sc2); w = widths(x0, nx, z, hb); ec = 18; ex = x0 + (ec + .5) * CX
raw_hull("Tanker", sc2, DT, [(ex - 2, ex + 2, -.85, .85)], [], (.22, .10, .08)); D = sc("TankerDeck", "Ext"); slabs(D, np.arange(-60, 70, 4.), edge(hb, 7.0), DT, [(ex - 2, ex + 2, -.85, .85)], (.26, .16, .12)); companion(D, ex, DT)
for y in (-6.4, -5.6, 5.6): D.tube([(-44, y, DT + .9), (30, y, DT + .9)], .28, RUST, 10); [D.box((x, y, DT + .3), (.25, .5, .7), STEEL) for x in np.arange(-42, 30, 9)]
for x in (-34, -14, 6, 24): D.box((x, 0, DT + .25), (.5, 22, .5), RUST); D.tube([(x + 6, 9, DT), (x + 6, 9, DT + 1.1)], 1.1, PAINT, 14); D.tube([(x + 6, -9.5, DT), (x + 6, -9.5, DT + 1.1)], 1.1, PAINT, 14)
D.box((-4, 0, DT + 1.2), (3.2, 3.2, 2.4), STEEL); D.tube([(-4, 0, DT + 2.4), (-4, 0, DT + 9)], .7, RUST, 12); D.beam((-4, 0, DT + 8.6), (-4, 11, DT + 12), .7, RUST); hall("TankerHall", 5, 3, "engine", 0); foot = gangway("Tanker", SEA, DT, hb(0, 7.0), -1.35)
site(id="tanker", name="Tanker", at=(-19500, -18000), z=-223.74 - SEA, sea=SEA, cfg=dict(x0=x0, nx=nx, z=z, wet=0, w=w, leg=0, pockets=0, least=8, ways=[(3, ec, 2, 4)], hall=(0, 2, 5, 9, 1, 3)), hall="TankerHall", kit="S", parts=["Hull", "Deck", "Gangway"], foot=foot, view=(-120, 140, 35), DT=DT, L=181)
# ==== B3: a ferry that stands on the ground, three decks under water, the car deck among them ====
L, B, H, DEP = 130, 27.4, 15.6, 26.8; SEA = DEP - .8; z = [SEA + 1.7 - 11.2, SEA + 1.7 - 8.4, SEA + 1.7 - 5.6, SEA + 1.7, SEA + 4.5]; DT = SEA + 7.42; hb1 = hb_ship(L, B, 3.6, 9); hb = lambda x, q: hb1(x) - .2; x0, nx = -54., 17; w = widths(x0, nx, z, hb); ec = 12; ex = x0 + (ec + .5) * CX; gc = 3; gx = x0 + (gc + .5) * CX; zg = z[0]
gone = lambda x, y, q: not (abs(x - gx) < 1.9 and y > 5 and zg - .9 < q < zg + 3.2) and not (22 < x < 25.4 and y > 5 and q > DT); S = sc("FerryHull", "Hull"); shell(S, np.arange(-65, 65.1, 2.), ship_sect(hb1, H, 5), gone, lambda x, y, q: (.10, .16, .24) if q < 9 else (.46, .46, .43), seed=9)
for s in (-1, 1): shell(S, np.arange(-61, 53.1, 2.), lambda x: [(x, s * hb1(x), q) for q in [*np.linspace(H - .1, DT - .15, 16), DT + 1.0]], gone, (.46, .46, .43), seed=11)
D = sc("FerryDeck", "Ext"); [D.wall((x, -hb1(x) + .1), (x, hb1(x) - .1), H - .1, DT + 1.0, .25, (.46, .46, .43)) for x in (-61, 53)]; slabs(D, np.arange(-61, 53.1, 4.), hb1, DT, [(ex - 2, ex + 2, -.85, .85)], FLOOR); slabs(D, [*np.arange(-64, 64, 4.)], hb1, H, [(x0 - .1, x0 + nx * CX + .1, -12.2, 12.2)], FLOOR); companion(D, ex, DT, (.46, .46, .43)); throat(D, gx, 1, w[0][gc] * CY / 2, hb1(gx), zg)
[D.box((x, s * (hb1(x) + .03), q), (1.6, .12, 1.1), GLASS) for x in np.arange(-56, 50, 3.) for q in (H + 2.2, H + 5.2, DT - 2.4) for s in (-1, 1) if q < DT - 1]; house_(D, -44, -14, 15, DT, 3, (.46, .46, .43)); house_(D, 32, 46, 18, DT, 3.2, (.46, .46, .43)); D.tube([(-30, 0, DT + 3), (-32, 0, DT + 11)], [2.6, 2.2], (.10, .16, .24), 16); D.beam((40, 0, DT + 3), (40, 0, DT + 12), .5, STEEL); [D.box((x, s * 11.2, DT + .74), (7, 2.4, 1.5), (.5, .2, .06)) for x in (-8, 6, 24) for s in (-1, 1)]
hall("FerryHall", 6, 2, "cars", 0); foot = gangway("Ferry", SEA, DT, hb1(0), 22.); site(id="ferry", name="Ferry", at=(-13500, 7750), z=-223.74 - SEA, sea=SEA, cfg=dict(x0=x0, nx=nx, z=z, wet=3, w=w, leg=40, pockets=.10, least=7, ways=[(4, ec, 2, 4), (0, gc, 2 + w[0][gc] // 2, 1)], hall=(0, 1, 6, 11, 1, 3)), hall="FerryHall", kit="S", parts=["Hull", "Deck", "Gangway"], foot=foot, view=(-110, 120, 60), DT=DT, L=130)
# ==== the liners ====
def liner(n, L, B, H, xa, xb, bow, z, x0, nx, ways, hl, at, dep, yaw, funnels, **k):
    hb1 = hb_ship(L, B, 3.2, 5); hb = lambda x, q: hb1(x) - .2 if q > .28 * H else hb1(x) * .9 - .2; w = widths(x0, nx, z, hb); DT = z[-1] + 2.92; HX0, HX1 = x0 + (hl[2] + 1) * CX, x0 + hl[3] * CX; hole = [(HX0, HX1, -2.4, 2.4)]
    S = sc(n + "Hull", "Hull"); tear = np.random.default_rng(5); jag = {}
    end = (lambda x, y, q: x - xa > 4 * jag.setdefault((round(y, 1), round(q, 1)), tear.uniform(0, 1))) if bow else (lambda x, y, q: xb - x > 4 * jag.setdefault((round(y, 1), round(q, 1)), tear.uniform(0, 1)))
    shell(S, np.arange(xa, xb + .1, 2.), ship_sect(hb1, DT, 5), end, lambda x, y, q: (.05, .05, .06) if q < .62 * DT else (.40, .38, .32), seed=21 if bow else 23)
    D = sc(n + "Deck", "Ext"); a, b = (xa + 5, xb - 6) if bow else (xa + 4, xb - 5); slabs(D, np.arange(a, b, 4.), hb1, DT, hole, OAK); [D.tube([(x, s * (hb1(x) - .4), q), (x, s * (hb1(x) + .12), q)], .42, (.35, .33, .2), 10) for x in np.arange(a + 2, b - 8 if bow else b, 6.) for q in (.68 * DT, .84 * DT) for s in (-1, 1)]
    hx = (HX0 + HX1) / 2; [D.beam((hx + (HX1 - HX0) / 2 * np.cos(q) * 1.25, 3.2 * np.sin(q), DT - .06), (hx + 1.6 * np.cos(q), 1.0 * np.sin(q), DT + 3.2), .16, DARK) for q in np.arange(0, 6.28, .52)]   # the broken dome over the great stairs
    for m, (u, ww, h) in enumerate(((.62, .86, 2.9), (.56, .74, 2.9), (.46, .6, 2.7))):   # deck houses, open round the dome
        lo_, hi_ = max(-L / 2 * u, a + 2), min(L / 2 * u, b - 2); zz = DT + sum((2.9, 2.9, 2.7)[:m]); [house_(D, p, q, B * ww, zz, h, (.42, .40, .34)) for p, q in ((lo_, HX0 - 3), (HX1 + 3, hi_)) if q - p > 5]
    ztop = DT + 8.5
    for x, st in funnels: assert not st or HX1 + 6.3 < x < hi_ - 3 or lo_ + 3 < x < HX0 - 6.3, (n, x, lo_, HX0, HX1, hi_); D.tube([(x, 0, ztop), (x - .6, 0, ztop + 7), (x - 1.2, 0, ztop + 13)] if st else [(x, B / 2 + 3, 2.6), (x + 6, B / 2 + 8, 2.2), (x + 11, B / 2 + 11, 2.8)], [3.3, 3.2, 3.1], (.42, .26, .12), 18)
    mx = (hi_ + b) / 2 if bow else (lo_ + a) / 2; D.beam((mx, 0, DT), (mx - 3, 0, DT + 26), .7, WOOD); [D.beam((x, s * (hb1(x) - 1), DT), (x, s * (hb1(x) + 1.8), DT + 5.5), .3, STEEL) for x in np.arange(lo_, hi_, 13) for s in (-1, 1)]
    q = xa if bow else xb; sg = -1 if bow else 1; r = np.random.default_rng(6); [D.box((q + sg * r.uniform(3, 34), r.uniform(-20, 20), 1.5 + r.uniform(0, .3) / 2), r.uniform(.6, 4, 3) * [1, 1, .3], (RUST, OAK, STEEL)[r.integers(3)], rot(r.uniform(0, 360), r.uniform(-20, 20))) for _ in range(60)]; [D.beam((q + sg * r.uniform(2, 14), y, 1), (q + sg * r.uniform(6, 20), y + 2, r.uniform(4, 10)), .35, RUST) for y in r.uniform(-14, 14, 9)]
    pk = (q + sg * 58, -34); D.box((*pk, 1.9), (44, 26, 1.2), (.24, .22, .19))   # a fallen piece of side, flat: a submarine can lie on it, close to the way in
    hall(n + "Hall", hl[3] - hl[2] + 1, hl[1] - hl[0] + 1, "grand", 1); return site(id=k["id"], name=n, at=at, z=-223.74 - dep - 1.5, yaw=yaw, cfg=dict(x0=x0, nx=nx, z=z, wet=len(z), w=w, leg=90, pockets=.10, least=k.get("least", 8), ways=ways, hall=hl), hall=n + "Hall", kit="L", parts=["Hull", "Deck"], foot=(*pk, 2.5), view=(q + sg * 40, -70, 38), DT=DT, L=xb - xa)
liner("LinerA", 250, 29, 19, -20., 124., True, [2.4, 5.2, 8.0, 10.8, 13.6, 16.4], -16., 19, [(2, 0, 2, 2), (5, 7, 2, 4), (4, 0, 1, 2)], (3, 5, 6, 9, 1, 3), (3000, -22000), 110, 24, ((8, 1), (58, 0)), id="linera")
liner("LinerB", 215, 26.6, 16, -106., 12., False, [2.4, 5.2, 8.0, 10.8, 13.6], -92., 17, [(2, 16, 2, 0), (4, 8, 2, 4), (1, 16, 2, 0)], (2, 4, 7, 10, 1, 3), (22750, 19750), 110, -38, ((-8, 1), (-25, 1)), id="linerb")
# ==== submarines: two decks in a tube ====
def sub(n, a, b, xs, taper, x0, nx, ways, at, dep, yaw, roll, sail, id_, gash=None, least=5, extra=()):
    lo, hi = xs; f = lambda x: np.clip(1 - (max(0, lo + taper - x) / taper) ** 2.2 if x < lo + taper and taper else 1 - (max(0, x - hi + taper) / taper) ** 2.6 if taper else 1, .03, 1) ** .5
    z = [-2.8, 0.]; hb = lambda x, q: a * f(x) * np.sqrt(max(0, 1 - (q / (b * f(x))) ** 2)); w = widths(x0, nx, z, hb); K = 28; ph = np.arange(K) * 2 * np.pi / K; sect = lambda x: [(x, a * f(x) * np.cos(q), b * f(x) * np.sin(q)) for q in ph]
    S = sc(n + "Hull", "Hull"); D = sc(n + "Deck", "Ext"); R = rot(0, 0, roll); sx, sl = sail; hatch = next((x0 + (c + .5) * CX for d, c, r, s in ways if s == 4), None); holes = [(x0 + (c + .5) * CX, 1 if s == 1 else -1, z[d]) for d, c, r, s in ways if s in (1, 3)]
    def keep(x, y, q): return not any(abs(x - hx) < 1.7 and y * s > 3 and hz - .8 < q < hz + 3 for hx, s, hz in holes) and not (hatch is not None and abs(x - hatch) < 2.3 and abs(y) < 1.3 and q > 3)
    shell(S, np.linspace(lo, hi, round((hi - lo) / 1.5) + 1), sect, keep, (.09, .10, .11), closed=True, seed=len(SC), r0=.22)
    if taper: [S.add(*cap(x_, a * f(x_), b * f(x_), e), DARK) for x_, e in ((lo, -1), (hi, 1))]
    for hx, s, hz in holes: r = hx - x0; c = int(r / CX); d = z.index(hz); throat(D, hx, s, w[d][c] * CY / 2, hb(hx, hz + 1.2), hz)
    P = lambda p: R @ np.array(p, float)
    if hatch is None: D.hull(np.array([P((sx + u * sl / 2, v * 1.5 * (1 - .5 * abs(u) ** 3), q)) for u in (-1, -.6, .6, 1) for v in (-1, 1) for q in (b * .9, b + 5.2)]), (.09, .10, .11)); 
    else:   # the sail is hollow round the shaft down to the hatch
        T_ = b + 5.; [D.box((hatch + e * 2.35, 0, (2.86 + T_) / 2), (.3, 2.3, T_ - 2.86), DARK) for e in (-1, 1)]; [D.box((hatch, e * 1.05, (2.86 + T_) / 2), (5, .3, T_ - 2.86), DARK) for e in (-1, 1)]; [D.hull(np.array([(hatch + e * (2.5 + u), v * 1.2 * (1 - .8 * u / 5), q) for u in (0, 5) for v in (-1, 1) for q in (b * .93, T_)]), (.09, .10, .11)) for e in (-1, 1)]
    [D.beam(P((sx + q, 0, b + 5)), P((sx + q, 0, b + 8.4)), .22, STEEL) for q in (-.6, .9)] if hatch is None else None; X_ = lo + 2.5; [D.hull(np.array([P((X_ + u, s * (1 + v), q)) for u, v in ((0, 0), (4, 0), (.5, b * .9), (2.5, b * .9)) for q in (-.15, .15)]), DARK) for s in (-1, 1)] if taper else None; D.hull(np.array([P((X_ + u, q, 1 + v)) for u, v in ((0, 0), (4, 0), (.5, b * .9), (2.5, b * .9)) for q in (-.15, .15)]), DARK) if taper else None
    for g in extra: g(D, S)
    return site(id=id_, name=n, at=at, z=-223.74 - dep + b - .9, yaw=yaw, cfg=dict(x0=x0, nx=nx, z=z, wet=2, w=w, leg=60, pockets=.12, least=least, apart=2, ways=ways, hall=None), kit="S", parts=["Hull", "Deck"], foot=(x0 - 8, a + 14, -b + 1.2), view=(lo - 6, 46, 22), DT=b, L=hi - lo)
def cap(x, a, b, e): q = np.arange(28) * 2 * np.pi / 28; v = np.concatenate([np.stack([np.full(28, x), a * np.cos(q), b * np.sin(q)], 1), [[x + e * .3, 0, 0]], np.stack([np.full(28, x - e * .16), a * np.cos(q), b * np.sin(q)], 1)]); t = [(i, (i + 1) % 28, 28) if e > 0 else ((i + 1) % 28, i, 28) for i in range(28)]; t += [(29, 29 + (i + 1) % 28, 29 + i) if e > 0 else (29, 29 + i, 29 + (i + 1) % 28) for i in range(1, 27)]; t += [q_ for i in range(28) for q_ in (((i, 29 + i, 29 + (i + 1) % 28), (i, 29 + (i + 1) % 28, (i + 1) % 28)) if e > 0 else ((i, 29 + (i + 1) % 28, 29 + i), (i, (i + 1) % 28, 29 + (i + 1) % 28)))]; return v, t
def chunk(x, y, z_, yaw, l, a, b, point):   # another piece of the boat, lying apart, empty
    def g(D, S):
        R = rot(yaw, 6, 14); q = np.arange(28) * 2 * np.pi / 28; T = Scene2(3); f = lambda u: np.clip(1 - (max(0, u - l * .35) / (l * .66)) ** 2.4, .03, 1) ** .5 if point else 1; shell(T, np.arange(0, l + .1, 1.5), lambda u: [(u, a * f(u) * np.cos(k), b * f(u) * np.sin(k)) for k in q], lambda *k: True, (.09, .10, .11), closed=True, seed=31, r0=.25); v = np.concatenate(T.v) @ R.T + [x, y, z_]; S.add(v, np.concatenate(T.t), np.concatenate(T.c), 0)
    return g
sub("SubA", 9.6, 7., (-62, 60), 18, -48., 16, [(0, 0, 3, 1), (1, 9, 2, 4), (0, 13, 1, 3)], (15000, -22000), 110, 12, 0, (9, 10), "suba")
sub("SubB", 8.3, 8.3, (-24, 24), 0, -21., 7, [(0, 0, 2, 2), (1, 6, 2, 0)], (-18250, -1750), 93.3, 60, 0, (3, 8), "subb", least=3, extra=(chunk(34, 9, -.6, 25, 24, 8.3, 8.3, True), chunk(-33, -7, -.4, 200, 27, 8.3, 8.3, True)))
sub("SubC", 8.4, 8.4, (-38, 38), 9, -30., 10, [(0, 2, 3, 1), (1, 7, 1, 3)], (-1750, 4250), 32.3, -50, 78, (4, 9), "subc", least=4)

import sub2; sub2.add(globals())
# ==== out ====
print("wall joints looked through:", sum(seams(S, n) for n, S in SC.items()), "rays, all closed")
def whole(S): return np.concatenate(S.v), np.concatenate(S.t), np.concatenate(S.c), np.concatenate(S.k)
M = {n: whole(SC[n]) for n in SC}; [os.remove(p) for p in glob.glob(W + "/out_*.npz")]; names = sorted(SC); tot = 0
for n in names:
    v, t, c, k = M[n]; main, col = FLAG[n]; u, i = np.unique(t, return_inverse=True); t = i.reshape(-1, 3); v = v[u]; ar = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); m = ar > 1e-6; t, c = t[m], c[m]; tot += len(t); np.savez_compressed(f"{W}/out_SM_EX_Wreck_{n}.npz", v=v, t=t, c=c, slots=np.array([main]), slot=np.zeros(len(t), int))
json.dump(["SM_EX_Wreck_" + n for n in names if not FLAG[n][1]], open(W + "/nocol.json", "w")); json.dump(SITES, open(W + "/sites.json", "w")); print(len(names), "meshes,", tot, "triangles;", {n: len(M[n][1]) for n in names if len(M[n][1]) > 8000})
num = lambda q: (lambda s: s + ("f" if "." in s else ".f"))(("%.3f" % q).rstrip("0").rstrip(".")); f = lambda *v: ", ".join(num(q) for q in v); cfg = []
for s in SITES:
    c = s["cfg"]; W_ = [[c["w"][d][q] if d < len(c["z"]) and q < c["nx"] else 0 for q in range(DR)] for d in range(6)]; h = c["hall"] or (1, 0, 0, 0, 0, 0); assert c["nx"] <= DR and all(W_[d][q] > abs(r - 2) * 2 for d, q, r, _ in c["ways"]), (s["id"], c["ways"], W_)
    if c["hall"]: assert all(W_[d][q] >= 3 for d in range(h[0], h[1] + 1) for q in range(h[2], h[3] + 1)), (s["id"], "the great room does not fit", W_)
    cfg.append('{"%s", %d, %d, %d, %d, %d, %d, %s, {%s}, {%s}, %s, %s, %d, %d, {%s}, {%s}}' % (s["id"], len(c["z"]), c["nx"], c["wet"], len(c["ways"]), c.get("always", 1), c.get("open", len(c["ways"]) - 1), num(c["x0"]), f(*c["z"], *[c["z"][-1] + RISE * (i + 1) for i in range(6 - len(c["z"]))]), ", ".join("{%d, %d, %d, %d}" % tuple(q) for q in c["ways"]), num(c["leg"]), num(c["pockets"]), c["least"], c.get("apart", 4), ", ".join(map(str, h)), ", ".join("{%s}" % ", ".join(map(str, r)) for r in W_)))
    print(s["id"], "rooms", sum(map(sum, c["w"])), "decks", len(c["z"]), "rows", [max(r) for r in c["w"]])
open(W + "/explore_wrecks_cfg.inc", "w").write("// GENERATED by dc_work/explore/wreck/wrecks.py -- edit that, not this\nstatic const decks2::Cfg kCfg2[] = {\n%s};\n" % ",\n".join(cfg))
G = "/Game/DC/Explore/Ghost/SM_EX_Ghost_"; Wr = "/Game/DC/Explore/Wreck/SM_EX_Wreck_"; full = lambda p: f'L"{p}.{p.rsplit("/", 1)[1]}"'
kitS = [G + n for n in ("Floor", "FloorHole", "Stairs", "WallX", "WallXDoor", "WallY", "WallYDoor", "Crate", "Barrel", "Bunk", "Shelf", "Pipes", "Lamp")] + [Wr + "Wheel"] + [Wr + "Plate"] * 6; kitL = [Wr + n for n in ("LFloor", "LHole", "LStairs", "LWallX", "LWallXDoor", "LWallY", "LWallYDoor")] + kitS[7:]
meshes = [Wr + s["name"] + p for s in SITES for p in s["parts"]] + [Wr + s["hall"] for s in SITES if s["hall"]]; rows, first = [], []; rng = np.random.default_rng(12)
for s in SITES:
    first.append(len(rows)); rows += ["{%d, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 1.f, 1.f, 1.f, 0}" % meshes.index(Wr + s["name"] + p) for p in s["parts"]]
    if s["hall"]: c = s["cfg"]; h = c["hall"]; rows.append("{%d, %s, 0.f, %s, 0.f, 0.f, 0.f, 1.f, 1.f, 1.f, 0}" % (meshes.index(Wr + s["hall"]), num(100 * (c["x0"] + (h[2] + h[3] + 1) / 2 * CX)), num(100 * c["z"][h[0]])))
st = []
for i, s in enumerate(SITES): an = rng.uniform(0, 6.28); st.append('{"%s", %.0f, %.0f, %.0f, %.0f, -1, %d, %d, 0, 0, 0, 6, {0, 0, 0, 0, 0, 0}, 0, %.0f, %.0f}' % (s["id"], s["at"][0] * 100, s["at"][1] * 100, s["z"] * 100, s["yaw"], first[i], first[i + 1] if i + 1 < len(first) else len(rows), s["at"][0] * 100 + 13000 * np.cos(an), s["at"][1] * 100 + 13000 * np.sin(an)))
more = ["{%d, %s, %s, {%s}, {%s}, %s}" % (s["kit"] == "L", "true" if s["sea"] is not None else "false", num(100 * (s["sea"] or 0)), f(*[100 * q for q in s["foot"]]), f(*[100 * q for q in s["view"]]), num(100 * s["DT"])) for s in SITES]
open(W + "/explore_wrecks.inc", "w").write("\n".join(["// GENERATED by dc_work/explore/wreck/wrecks.py -- edit that, not this", "#pragma once", "namespace wrecks {", "static const wchar_t* const kMesh[] = {%s};" % ", ".join(map(full, meshes)), "static const wchar_t* const kKit[2][decks2::kUnits] = {{%s},\n {%s}};" % (", ".join(map(full, kitS)), ", ".join(map(full, kitL))),
    "static const SPiece kPiece[] = {%s};" % ", ".join(rows), "static const SSite kSite0[] = {%s};" % ",\n ".join(st), "struct More { int kit; bool floats; float sea, foot[3], view[3], top; };   // floats: the sea itself fills the flooded decks; foot = where you land, view = a look from outside", "static const More kMore[] = {%s};" % ", ".join(more), "}"]) + "\n")
