"""sub.py: the sunken submarine (metres; x = toward the bow, z = 0 the sea floor). A 176 m boat, 24 m beam, broken in two;
three decks inside a pressure hull. Imported by export_sites.py; python sub.py checks it."""
import os, json
import numpy as np
from kit import *
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/sub"; os.makedirs(W, exist_ok=True); GAME = (-13600., 10100.)   # game metres, 99 m deep, 1.7 m of relief over 220 m
S = Scene(7); HULL, RUST, STEEL, PALE, RED, SAND = (.27, .33, .34), (.42, .25, .16), (.40, .44, .45), (.62, .64, .56), (.62, .16, .12), (.46, .55, .50); rng = S.rng
RO, RI, CZ = 12.0, 9.2, 8.4            # outer hull, pressure hull, the axis over the sand (the keel is dug in 3.6 m)
DK = (-6.0, -1.6, 2.9)                 # deck tops against the axis: lower, main, upper (4.4 m apart); the air is trapped above AIR
AIR = 2.5                              # the water in the bow part stands just under the upper deck: that one is dry
rad = lambda x: RO * np.where(x > 60, np.sqrt(np.clip(1 - ((x - 60) / 30) ** 2, 0, 1)), np.where(x < -46, np.clip(1 - (np.maximum(-46 - x, 0) / 42) ** 1.7 * .92, .08, 1), 1.))
def curved(x0, x1, R, dx, na, hole, col, wall=.12, a0=0, a1=2 * np.pi, prof=None, k=0):
    """a hull skin with thickness, squares dropped where hole(x, angle) says so"""
    xs = np.arange(x0, x1 + 1e-6, dx); nx = len(xs) - 1; full = a1 - a0 > 6.28; an = np.linspace(a0, a1, na + 1)[:na if full else na + 1]; m = len(an); r = lambda x: (prof(x) if prof else 1.) * R; mid = a0 + (np.arange(na) + .5) * (a1 - a0) / na
    V = np.array([(x, q * np.cos(a), CZ + q * np.sin(a)) for x in xs for a in an for q in (max(r(x), .05), max(r(x) - wall, .02))]); on = np.array([[not hole((xs[i] + xs[i + 1]) / 2, a) for a in mid] for i in range(nx)]); T = []; I = lambda i, j, k: (i * m + j % m) * 2 + k; open_ = lambda i, j: not (0 <= i < nx and (full or 0 <= j < na) and on[i, j % na])
    for i, j in zip(*np.where(on)):
        A, B, C, D = [[I(p, q, k) for k in (0, 1)] for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; F = [(A[0], B[0], C[0], D[0]), (D[1], C[1], B[1], A[1])]
        for e, (p, q) in (((i, j - 1), (A, B)), ((i + 1, j), (B, C)), ((i, j + 1), (C, D)), ((i - 1, j), (D, A))):
            if open_(*e): F.append((p[1], q[1], q[0], p[0]))
        T += [t for f in F for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]
    T = np.array(T)[:, ::-1]; m = V[T].mean(1); c = np.array(col) * (.85 + .3 * np.clip(noise(m[:, 0], m[:, 1], m[:, 2], 5, 2)[:, None] * .5 + .5, 0, 1)); q = noise(m[:, 0], m[:, 1], m[:, 2], 3.1, 6) > .75; c[q] = c[q] * .4 + np.array(RUST) * .6; o = m - [0, 0, CZ]; S.add(V, T, c, .05, k=k)
    p = V[T]; vol = np.einsum("ij,ij->", p[:, 0] - [x0, 0, CZ], np.cross(p[:, 1] - [x0, 0, CZ], p[:, 2] - [x0, 0, CZ])); assert vol > 0, "inside out"
nz = lambda x, a, s: noise(np.array([x]), np.array([a * 9.]), np.array([0.]), 3, s)[0]
BREAK = (-12, 6)                                                             # the boat is snapped here; both parts gape at each other
tear = lambda x, a: BREAK[0] - 3.2 * nz(3, a, 11) - 2 < x < BREAK[1] + 3.2 * nz(9, a, 12) + 2
gash = lambda x, a: (24 < x < 31 and .1 < a < .62 and nz(x, a, 4) > -.8)       # a hole in the side of the bow part
curved(-86, 89, 1, 2, 40, lambda x, a: tear(x, a) or gash(x, a), HULL, .25, prof=rad, k=2)
curved(8, 76, RI, 2, 30, lambda x, a: gash(x, a), (.36, .40, .38)); curved(-58, -14, RI, 2, 30, lambda x, a: False, (.36, .40, .38))
for x in np.arange(10.07, 76, 4): curved(x, x + .3, RI - .1, .3, 30, lambda a, b: gash(x, b), STEEL, .35)                                                     # frames
for x in np.arange(-55.9, -14.4, 4): curved(x, x + .3, RI - .1, .3, 30, lambda a, b: False, STEEL, .35)
# ---- decks with hatches, bulkheads with doors ----
half = lambda z, R=RI: np.sqrt(max(R * R - z * z, .1))
def plate(poly, f, col):
    """a flat polygon with holes as one closed slab; f(points n x 2, side 0/1) -> xyz"""
    import shapely as sh
    T = [np.array(t.exterior.coords)[:3] for t in sh.constrained_delaunay_triangles(poly).geoms]; u, i = np.unique(np.round(np.concatenate(T), 5), axis=0, return_inverse=True); t = i.reshape(-1, 3); q = u[t]; m = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) < 0; t[m] = t[m][:, ::-1]; n = len(u); e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); have = set(map(tuple, e.tolist())); rim = [(p, r) for p, r in e.tolist() if (r, p) not in have]
    S.add(np.concatenate([f(u, 0), f(u, 1)]), np.concatenate([t[:, ::-1], t + n, [(p, r, r + n) for p, r in rim], [(p, r + n, p + n) for p, r in rim]]), col, .03)
def deck(x0, x1, z, holes=(), col=(.33, .36, .36)):
    from shapely.geometry import box as B
    w = half(z) - .06; p = B(x0, -w, x1, w)
    for x, y, a, b in holes: p = p.difference(B(x - a, y - b, x + a, y + b))
    plate(p, lambda u, k: np.c_[u, np.full(len(u), CZ + z - .12 * (1 - k))], col)
def bulk(x, door, col=(.42, .46, .42), R=RI):
    """a wall across the hull; door = [(y, floor z)] holes 1.6 x 2.4 m, a 6 cm sill"""
    from shapely.geometry import box as B, Point
    p = Point(0, 0).buffer(R - .06, 24)
    for y, z in door: p = p.difference(B(y - .8, z + .06, y + .8, z + 2.46))
    plate(p, lambda u, k: np.c_[np.full(len(u), x - .08 + .16 * k), u[:, 0], CZ + u[:, 1]], col)
    for d in door:
        for sd in (-.89, .89): S.box((x, d[0] + sd, CZ + d[1] + 1.26), (.34, .14, 2.5), RED)
        S.box((x, d[0], CZ + d[1] + 2.55), (.33, 1.9, .14), RED)
HOL = {0: [(20, 3, 1, 1), (52, -3, 1, 1)], 1: [(20, 3, 1, 1), (56, 4, 1, 1), (66, -2, 1, 1)], 2: [(31, -.8, 3, .95), (43.5, 4.1, 3, .95)]}
for i, z in enumerate(DK): deck(8.06, 73.95, z, HOL[i]); deck(-55.95, -14.06, z, [(-22, 3, 1, 1), (-46, -3, 1, 1)] if i else [])
DB = {24: [(0, DK[1]), (3, DK[0])], 38: [(2, DK[1]), (3, DK[2]), (-3, DK[0])], 50: [(-2, DK[1]), (-1, DK[2])], 62: [(1, DK[1]), (2, DK[2]), (0, DK[0])], 74: [], -26: [(1, DK[1]), (-2, DK[2])], -40: [(-2, DK[1]), (2, DK[2])], -56: [(0, DK[1])]}
for x, d in DB.items(): bulk(x, d)
P = lambda x, y, z: np.array([x, y, CZ + z])
def ladder(x, y, z0, z1):
    for o in (-.25, .25): S.beam(P(x, y + o, z0), P(x, y + o, z1), .07, STEEL)
    for z in np.arange(z0 + .3, z1, .35): S.beam(P(x, y - .25, z), P(x, y + .25, z), .05, STEEL)
for x, y, a in ((20.9, 3, 0), (52.9, -3, 0), (66.9, -2, 1), (20.9, 3, 1), (-21.1, 3, 1), (-45.1, -3, 1)): ladder(x, y, DK[a], DK[a + 1] + .9)
def stair(x0, x1, y):   # up toward +x through the hole in the dry deck, 37 degrees: swimmers walk out of the water on it
    z0, z1 = DK[1] - .05, DK[2] - .02; l = np.hypot(x1 - x0, z1 - z0); a = np.degrees(np.arctan2(z1 - z0, x1 - x0)); R = rot(0, a); c = P((x0 + x1) / 2, y, (z0 + z1) / 2); n = R @ np.array([0, 0, 1.]); S.box(c - n * .05, (l, 1.6, .1), STEEL, R)
    [S.box(c + R @ np.array([t, 0, .008]), (.07, 1.46, .05), RUST, R) for t in np.arange(-l / 2 + .3, l / 2 - .1, .42)]; [S.beam(P(x0 + .3, y + o, z0 + 1.0), P(x1, y + o, z1 + .85), .06, STEEL) for o in (-.85, .85)]; [S.beam(P(x0 + (x1 - x0) * t, y + o, z0 + (z1 - z0) * t), P(x0 + (x1 - x0) * t, y + o, z0 + (z1 - z0) * t + .9), .05, STEEL) for t in (.1, .5, .9) for o in (-.85, .85)]
stair(28.2, 34, -.8); stair(40.7, 46.5, 4.1)
def pipes(x0, x1, z, side):
    for i in range(4): y = side * (half(z + i * .35) - .5); S.tube([P(x0, y, z + i * .35), P(x1, y, z + i * .35)], .1 + .03 * (i % 2), (RUST, STEEL, RED, PALE)[i], 8)
for z in (DK[0] + 2.6, DK[1] + 2.7, DK[2] + 2.4): [pipes(8, 73, z, s) for s in (-1, 1)]; [pipes(-54.8, -14.3, z, s) for s in (-1, 1)]
# torpedo room (bow, x 62-74, main deck): six tubes, racks
for y in (-3, 0, 3):
    for z in (-.7, 1.2): S.tube([P(73.3, y, z), P(73.9, y, z)], .62, STEEL, 14); S.tube([P(72.9, y, z), P(73.3, y, z)], .72, (.55, .45, .2), 14)
for y in (-5.4, -4.1, 4.1, 5.4):
    for z in (-1.1, .1): S.tube([P(63.4, y, z), P(64, y, z), P(69.6, y, z), P(70.4, y, z), P(70.7, y, z)], [.12, .27, .27, .2, .03], (.24, .34, .24), 10)
    S.box(P(65, y, -.5), (.12, .9, 2.2), STEEL); S.box(P(69, y, -.5), (.12, .9, 2.2), STEEL)
S.tube([P(64, 2, -1.3), P(65, 1.7, -1.3), P(70, .4, -1.2), P(70.6, .2, -1.2)], [.1, .27, .27, .03], (.24, .34, .24), 10)
# control room (x 38-50, upper deck, DRY): consoles, periscopes, chart table, chairs
for y in np.arange(-6, 6.1, 1.6):
    if abs(y + 1) > 1.2: S.box(P(49.2, y, DK[2] + .55), (.9, 1.45, 1.1), (.36, .42, .40)); S.box(P(49.5, y, DK[2] + 1.5), (.35, 1.4, .8), (.28, .32, .32)); [S.box(P(49.3, y + o, DK[2] + 1.55), (.06, .32, .24), (.2, .85, .55) if rng.uniform() > .45 else (.1, .16, .14), k=1 if rng.uniform() > .5 else 0) for o in (-.45, 0, .45)]
for x in (40, 42): S.tube([P(x, 0, DK[2]), P(x, 0, DK[2] + 5.6)], .16, STEEL, 12); S.box(P(x, 0, DK[2] + 1.5), (.35, .9, .35), (.25, .27, .27))
S.box(P(41, -4, DK[2] + .9), (2.2, 1.3, .1), PALE); S.box(P(41, -4, DK[2] + .45), (1.8, .9, .85), STEEL); [S.box(P(47.4, y, DK[2] + .5), (.5, .5, .1), RED) for y in (-4.4, -2.8, 1.8, 3.4)]
# bunks (x 24-38, main deck), mess (x 24-38 upper), stores below
for x in np.arange(25.4, 37, 2.3):
    for y in (-6.6, -3.6, 5.2, 7.4):
        if abs(x - 32.3) < .1 and y in (-3.6, 5.2): continue   # the way into the aisle behind the row
        for z in (.35, 1.25, 2.15): S.box(P(x, y, DK[1] + z), (1.95, .8, .12), STEEL); S.box(P(x, y, DK[1] + z + .11), (1.85, .72, .12), (.42, .46, .52)); S.box(P(x + .75, y, DK[1] + z + .2), (.32, .5, .1), PALE)
        [S.beam(P(x + a, y + .42, DK[1]), P(x + a, y + .42, DK[1] + 2.6), .06, STEEL) for a in (-.95, .95)]
for x in (27, 30.5, 34): S.box(P(x, 2.6, DK[2] + .8), (2.2, .9, .08), PALE); [S.box(P(x, 2.6 + o, DK[2] + .45), (2.2, .35, .06), RED) for o in (-.9, .9)]; S.box(P(x, 2.6, DK[2] + .4), (.2, .5, .75), STEEL)
for _ in range(26): S.box(P(rng.uniform(25, 37), rng.uniform(-5, 5), DK[0] + .4), (.8, .8, .8), (.50, .42, .28), rot(rng.uniform(0, 90), rng.uniform(-15, 15)))
# captain's cabin and the safe room (x 50-62 upper deck)
S.box(P(61.2, -3.5, DK[2] + 1), (1.2, 2.2, 2), (.30, .34, .30)); S.tube([P(60.5, -3.5, DK[2] + 1.1), P(60.62, -3.5, DK[2] + 1.1)], .32, (.8, .65, .25), 14); S.box(P(56, 4.4, DK[2] + .8), (1.9, 1, .1), (.45, .28, .16)); S.box(P(56, 4.4, DK[2] + .4), (1.7, .8, .75), (.45, .28, .16)); S.box(P(52.6, 4.6, DK[2] + .4), (2, .95, .5), (.42, .46, .52))
# engine room (stern part, x -56 .. -26): two turbines, shafts, gratings
for y in (-3.6, 3.6):
    S.tube([P(-53, y, .1), P(-51, y, .1), P(-46, y, .1), P(-45, y, .1), P(-39, y, .1), P(-37.5, y, .1), P(-32, y, .1)], [.9, 1.5, 1.5, 1.1, 1.1, 1.75, 1.75], (.38, .46, .40), 16); S.tube([P(-32, y, .1), P(-28, y, .1)], .3, STEEL, 12); [S.tube([P(x, y, .1), P(x + .25, y, .1)], 1.9 if x > -38 else 1.65, RUST, 16) for x in (-50, -47, -36, -33)]
    [S.tube([P(x, y, 1.5), P(x, y * .9, 2.7)], .22, PALE, 8) for x in (-49, -42, -35)]
S.box(P(-28.4, 0, DK[1] + 1), (.7, 3, 2), (.36, .42, .40)); [S.tube([P(-28.02, y, DK[1] + 1.4), P(-27.98, y, DK[1] + 1.4)], .2, PALE, 12) for y in (-1, 0, 1)]
# sail, planes, screws outside
c = [P(x, y * (1 - abs((x - 33) / 13) ** 3 * .75), z) for x in np.linspace(22, 44, 9) for y in (-2.1, 2.1) for z in (RO - 1.2, RO + 8.5)]; S.hull(np.array(c), HULL, k=2)
for x in (31, 34, 37): S.tube([P(x, 0, RO + 8), P(x + (x - 34) * .3, .4, RO + 13 - abs(x - 34))], .28, STEEL, 8)
S.box(P(32, 0, RO + 6), (4, 17, .5), HULL, rot(0, 0, 4), k=2); S.box(P(-74, 0, 0), (8, 26, .8), HULL, k=2); S.box(P(-74, 0, 6.5), (7, .9, 13), HULL, k=2)
for y in (-5.5, 5.5): S.tube([P(-66, y, -1), P(-84, y, -1)], .8, HULL, 10, k=2); [S.box(P(-84.4, y + 2.1 * np.cos(a), -1 + 2.1 * np.sin(a)), (.18, 3.6, 1.1), (.66, .50, .22), np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]) @ rot(24), k=2) for a in np.arange(5) * 2 * np.pi / 5]
for i in range(12): x = 46 + (i % 6) * 5.4; y = 2.8 if i < 6 else -2.8; S.tube([P(x, y, 11.3), P(x, y, 11.62)], 1.7, STEEL, 16, k=2)          # missile hatches on the back
for _ in range(60): x, y = rng.uniform(-14, 8), rng.uniform(-14, 14); S.box((x, y, .1), rng.uniform(.3, 2.6, 3) * [1, 1, .3], (HULL, RUST, STEEL)[rng.integers(3)], rot(*rng.uniform(-60, 60, 3)))   # torn plates in the break
for _ in range(16): a = rng.uniform(0, 6.28); y0, z0 = RI * np.cos(a), RI * np.sin(a); S.tube([P(7.6, y0, z0), P(rng.uniform(2, 6), y0 * .9, z0 - 1), P(rng.uniform(0, 5), y0 * .85, z0 - 2.4)], .06, (.1, .1, .1), 6)
RED_LAMPS = [(30, 1), (41, 0), (47, -2), (56, -1), (68, 0)]   # where there is air the emergency lamps still glow
for x, y in RED_LAMPS: S.tube([P(x, y, 7.6), P(x, y, 7.85)], .16, (1, .35, .22), 10, k=1)
DRY = (24.08, 73.9, -9.2, 9.2, CZ - 9.2, CZ + 9.2); LEVEL = CZ + AIR
HIDE = [((59.8, -1.9, DK[2]), "by the captain's safe"), ((45.8, -3.0, DK[2]), "in the control room"), ((35.6, 4.4, DK[2]), "in the mess"), ((66.5, 2.0, DK[2]), "in the crew's store"), ((71.6, 1.6, DK[1]), "under the torpedo tubes"), ((36.6, -5.0, DK[1]), "between the bunks"), ((31, 6.0, DK[0]), "in the hold"), ((-34, 0, DK[1]), "between the turbines"), ((-54.2, 5.2, DK[1]), "at the stern's end")]
HIDE = [([x, y, CZ + z + .02], n) for (x, y, z), n in HIDE]
WALKS = [[(30.4, -.8, 1.0), (34.4, -.8, 2.9), (35.5, -.3, 2.9), (36.4, 3, 2.9), (40, 3, 2.9), (45.8, 2.4, 2.9), (47.4, -1, 2.9), (52, -1, 2.9), (57, .5, 2.9), (60, 2, 2.9), (64, 2, 2.9)], [(43.0, 4.1, .2), (46.7, 4.1, 2.9), (47.6, 3.4, 2.9)]]   # dry ground a player must be able to walk (x, y, floor against the axis)
if __name__ == "__main__":
    from parts import closed, coplanar
    V, T, K = np.concatenate(S.v), np.concatenate(S.t), np.concatenate(S.k); print("submarine", len(T), "triangles, closed", closed(S)); b = coplanar(V, T); print("coplanar", len(b), b[::2])
