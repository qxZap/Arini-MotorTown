"""sub2.py (28 Dec 2026): the Silent Submarine whose inside is drawn from the code: sub.py's boat (176 m, broken in two) without its decks, as one more site of
wreck/wrecks.py (`import sub2; sub2.add(globals())` before its "out" part). Rooms, stairs, bulkheads, air and treasure come from explore_decks.hpp. Metres, z = 0 the sea floor."""
import numpy as np
import sub
from sub import CZ, RO, RI, HULL, RUST, STEEL, rad, nz, tear, P
X0, NX, Z = -58., 22, [CZ + q for q in (-8.4, -5.6, -2.8, 0., 2.8, 5.6)]; GAP = range(7, 11)   # columns: stern half 0..6, the break 7..10, bow half 11..21
WAYS = [(2, 11, 2, 2), (4, 11, 1, 2), (3, 6, 2, 0), (1, 6, 3, 0), (3, 14, 3, 1), (2, 16, 1, 3), (5, 18, 2, 4), (5, 3, 2, 4)]   # two doorways in each torn end, a gash in either side, a hatch on either half's back; the code opens 1 to 5
GASH, HATCH = [(d, c, 1 if e == 1 else -1) for d, c, _, e in WAYS if e in (1, 3)], [c for _, c, _, e in WAYS if e == 4]
def add(G):
    CX, CY = G["CX"], G["CY"]; sc, throat, hall, site = [G[k] for k in ("sc", "throat", "hall", "site")]; mid = lambda c: X0 + (c + .5) * CX; GA, HA = [(mid(c), Z[d] - CZ, sd) for d, c, sd in GASH], [mid(c) for c in HATCH]
    H, D = sc("SilentHull", "Hull"), sc("SilentDeck", "Ext"); w = [[0 if c in GAP else 1 if d in (0, 5) else 3 for c in range(NX)] for d in range(6)]
    def side(R): return lambda x, a: any(abs(x - gx) < 1.95 and np.cos(a) * sd > 0 and -.8 < R * np.sin(a) - z < 3. for gx, z, sd in GA)
    top = lambda R: lambda x, a: any(abs(x - hx) < 2.1 for hx in HA) and abs(R * np.cos(a)) < 1. and np.sin(a) > 0
    sub.S = H; g1, g2, t1, t2 = side(RO), side(RI), top(RO), top(RI); sub.curved(-86, 89, 1, 1, 96, lambda x, a: tear(x, a) or g1(x, a) or t1(x, a), HULL, .25, prof=rad)
    sub.S = D; [sub.curved(a, b, RI, 1 if a in (24, 46, -44) else 2, 72, lambda x, a: g2(x, a) or t2(x, a), (.36, .40, .38)) for a, b in ((8, 24), (24, 46), (46, 58), (58, 76), (-60, -44), (-44, -30), (-30, -14))]
    for x in (8.6, -15.2): sub.curved(x, x + .3, RI - .1, .3, 48, lambda a, b: False, STEEL, .3)
    from shapely.geometry import box as B, Point; from shapely.ops import unary_union
    face = Point(0, 0).buffer(RI - .06, 32).difference(unary_union([B(-7.15, -5.7, 7.15, 5.55), B(-2.35, -8.5, 2.35, 8.35)]))   # between the rooms and the pressure hull: closed at both torn ends
    for x in (8., -16.): sub.plate(face, lambda u, k: np.c_[np.full(len(u), x - .09 + .18 * k), u[:, 0], CZ + u[:, 1]], (.42, .46, .42))
    [throat(D, gx, sd, 1.5 * CY, 11.8 * np.cos(np.arcsin((z + 1.2) / 12)), CZ + z) for gx, z, sd in GA]; r = np.random.default_rng(3); DARK = (.13, .14, .14)
    [D.box((gx + e * r.uniform(2.6, 3.4), sd * (12.1 + r.uniform(0, .5)), CZ + z + r.uniform(-1, 4)), (1.6, .1, 2.6), (HULL, RUST)[i % 2], G["rot"](r.uniform(-35, 35), r.uniform(-25, 25), r.uniform(-30, 30))) for gx, z, sd in GA for i in range(8) for e in (-1, 1)]
    z0, z1 = Z[5] + 2.66, CZ + RO + .35   # the shaft from the hatch down to the stairs of the topmost room
    for hx in HA: [D.box((hx + e * 2.12, 0, (z0 + z1) / 2), (.2, 2.1, z1 - z0), DARK) for e in (-1, 1)]; [D.box((hx, e * 1.02, (z0 + z1) / 2), (4.04, .3, z1 - z0), DARK) for e in (-1, 1)]; [D.beam((hx + 1.98, -.4, q), (hx + 1.98, .4, q), .05, STEEL) for q in np.arange(z0 + .3, z1, .4)]; D.box((hx - 3.3, 0, z1 + .9), (.25, 2.1, 2.3), RUST, G["rot"](0, -20))
    sub.S = H   # sail, planes, screws, hatches: sub.py's
    c = [P(x, y * (1 - abs((x - 33) / 13) ** 3 * .75), z) for x in np.linspace(22, 44, 9) for y in (-2.1, 2.1) for z in (RO - 1.2, RO + 8.5)]; H.hull(np.array(c), HULL)
    for x in (31, 34, 37): H.tube([P(x, 0, RO + 8), P(x + (x - 34) * .3, .4, RO + 13 - abs(x - 34))], .28, STEEL, 8)
    H.box(P(32, 0, RO + 6), (4, 17, .5), HULL, G["rot"](0, 0, 4)); H.box(P(-74, 0, 0), (8, 26, .8), HULL); H.box(P(-74, 0, 6.5), (7, .9, 13), HULL)
    H.tube([P(-86.3, 0, 0), P(-85.7, 0, 0)], 1.95, HULL, 24)
    for y in (-5.5, 5.5): H.tube([P(-66, y, -1), P(-84, y, -1)], .8, HULL, 10); [H.box(P(-84.4, y + 2.1 * np.cos(a), -1 + 2.1 * np.sin(a)), (.18, 3.6, 1.1), (.66, .50, .22), np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]) @ G["rot"](24)) for a in np.arange(5) * 2 * np.pi / 5]
    for x in 46 + np.arange(6) * 5.4:
        if min(abs(x - hx) for hx in HA) > 4.3: [H.tube([P(x, y, 11.3), P(x, y, 11.62)], 1.7, STEEL, 16) for y in (-2.8, 2.8)]
    for _ in range(60): x, y = r.uniform(-14, 6), r.uniform(-14, 14); D.box((x, y, .1), r.uniform(.3, 2.6, 3) * [1, 1, .3], (HULL, RUST, STEEL)[r.integers(3)], G["rot"](*r.uniform(-60, 60, 3)))   # torn plates in the break
    for i in range(16): a = r.uniform(0, 6.28); y0, z_ = RI * np.cos(a), RI * np.sin(a); s, q = ((7.6, -1), (-15.6, 1))[i % 2]; D.tube([P(s, y0, z_), P(s + q * r.uniform(1.6, 4), y0 * .9, z_ - 1), P(s + q * r.uniform(2, 6), y0 * .85, z_ - 2.4)], .06, (.1, .1, .1), 6) if abs(y0) > 2.4 else None
    hall("SilentHall", 4, 2, "engine", 0)
    return site(id="submarine", name="Silent", at=sub.GAME, z=-322.813, yaw=35, cfg=dict(x0=X0, nx=NX, z=Z, wet=6, w=w, leg=60, pockets=.12, least=6, apart=3, ways=WAYS, always=0, open=5, hall=(2, 3, 1, 4, 1, 3)), hall="SilentHall", kit="S", parts=["Hull", "Deck"], foot=(-5, 26, 1.2), view=(-20, 62, 34), DT=CZ + RO, L=176)
