"""ghost.py (27 Dec 2026): the ghost ship for the game. Metres, x toward the bow, z 0 = the hull mesh's own zero; the water stands at z SEA. The maze is
sites2/ghostship.py's (same function); here it is 16 voyages, each built from the same 18 unit pieces (instances), so any voyage costs the same.
-> work/out_*.npz (export.py), mt_loader/plugins/explore_ghost.inc.   python ghost.py [all = draw and walk through every voyage again, quick = walk through none, seed N = only check that one]"""
import os, sys, json, glob; import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/..", H + "/../sites2", H + "/../sites"]; REPO = os.path.abspath(H + "/../../.."); W = H + "/work"
from kit2 import *
from walkcheck import Walk; import heap29
# 28 Dec 2026: 0.8 m between the end of a stair's opening and a door right behind it is no way through: that door is a wall, and a room it was the only way into
# is not there (no floor, no loot, walls all round). A layout that would lose more than three rooms, or a stair, is not used.
CLOSE = """    [E.pop(e(up, (up[0], up[1] + 1, up[2])), None) for *_, up in ST]
    near, Q = {(2, 9, 0)}, [(2, 9, 0)]
    for n in Q: [(near.add(m), Q.append(m)) for q in list(E) if n in q for m in q if m not in near]
    shut = [n for n in C if n not in near]; assert len(shut) <= 3 and not set(shut) & {(0, 1, 1), (3, 12, 2), (1, 9, 4), *[t[:3] for t in ST], *[t[3] for t in ST]}, "too many rooms closed"
    C = [n for n in C if n in near]; E = {q: k for q, k in E.items() if q[0] in near and q[1] in near}
"""
s_ = open(H + "/../sites2/ghostship.py").read(); a_ = s_.index("CX, CY, X0"); exec(s_[a_:s_.index("ok = 0")].replace("Z = (-6.6, -2.9, .4, 3.7)", "Z = (-4.2, -1.4, 1.4, 4.2)").replace("SEA = -3.2", "SEA = -5.4").replace("    G = {n: [] for n in C}; [(G[a]", CLOSE + "    G = {n: [] for n in C}; [(G[a]"))
RISE, DT, WT = 2.8, 7.12, 2.66; ENTRY = (3, 12, 2); VOY = 16   # deck to deck, the main deck's top, a wall's height
PAINT, STEEL, RUST, DARK, FLOOR, WOOD, AMBER = (.42, .47, .43), (.34, .36, .36), (.40, .23, .14), (.13, .14, .14), (.25, .24, .22), (.42, .30, .18), (1, .66, .2)
SC, FLAG = {}, {}
def sc(n, main="Kit", col=True): SC[n] = Scene2(len(SC) + 3); FLAG[n] = (main, col); return SC[n]
# ---- the unit pieces: origin = the middle of a room's floor, or of a wall's foot ----
S = sc("Floor"); S.slab(-CX / 2, CX / 2, -CY / 2, CY / 2, 0, .14, FLOOR, plank=1.2)
S = sc("FloorHole"); S.slab(-CX / 2, CX / 2, -CY / 2, CY / 2, 0, .14, FLOOR, hole=(-2.0, 2.0, -.8, .8), plank=1.2)
for s in (-1, 1): S.beam((-.9, s * .83, .95), (2.05, s * .83, .95), .05, RUST); [S.beam((x, s * .83, -.05), (x, s * .83, .95), .05, RUST) for x in (-.9, .6, 2.05)]
S.beam((2.07, -.83, .95), (2.07, .83, .95), .05, RUST)
S = sc("Stairs"); S.stairs((2.0, 0, 0), (-1.8, 0, RISE), 1.4, RUST)
def leaf(S, l): S.box((l * 1.30, .11, 1.1), (1.0, .06, 2.1), RUST, rot(3)); S.box((l * 1.30 + .3, .17, 1.1), (.18, .05, .05), STEEL, rot(3)); S.beam((-.76, 0, 2.3), (.76, 0, 2.3), .16, RUST); [S.beam((q, 0, 0), (q, 0, 2.3), .15, RUST) for q in (-.79, .79)]
for n, l, door in (("WallX", CX, 0), ("WallXDoor", CX, 1), ("WallY", CY, 0), ("WallYDoor", CY, 1)):
    S = sc(n); S.wall((-l / 2, 0), (l / 2, 0), 0, WT, .12, PAINT, [(l / 2, 1.47, .02, 2.25)] if door else (), panel=.8)
    if door: leaf(S, 1)
    elif l == CX: S.beam((-2.4, .09, 1.95), (2.4, .09, 1.95), .05, RUST)
S = sc("Rail"); [S.box((0, 0, z), (CX, .06, .06), RUST) for z in (.55, 1.1)]; [S.box((x, 0, .55), (.06, .06, 1.1), RUST) for x in (-2.95, 0)]
S = sc("Crate"); S.box((0, 0, .4), (.8, .8, .8), WOOD); [S.box((0, s * .41, z), (.82, .03, .1), DARK) for s in (-1, 1) for z in (.12, .68)]
S = sc("Barrel"); S.tube([(0, 0, 0), (0, 0, .02), (0, 0, .43), (0, 0, .45), (0, 0, .47), (0, 0, .88), (0, 0, .9)], [.3, .3, .3, .32, .3, .3, .3], RUST, 14)
S = sc("Bunk"); [S.box((0, 0, z), (2.0, .86, .12), (.5, .46, .4)) for z in (.5, 1.5)]; [S.box((x, y, .9), (.06, .06, 1.8), STEEL) for x in (-.97, .97) for y in (-.4, .4)]
S = sc("Shelf"); [S.box((0, 0, z), (1.6, .42, .04), STEEL) for z in (.3, .9, 1.5)]; [S.box((x, y, .85), (.05, .05, 1.7), RUST) for x in (-.78, .78) for y in (-.18, .18)]; [S.box((x, 0, z + .16), (.3, .28, .28), c) for x, z, c in ((-.5, .3, WOOD), (.1, .3, STEEL), (.45, .9, WOOD), (-.3, 1.5, RUST), (-.35, .9, (.3, .12, .1)))]
S = sc("Pipes"); S.tube([(-CX / 2, -1.9, 2.44), (CX / 2, -1.9, 2.44)], .12, STEEL, 8); [S.tube([(-CX / 2, y, 2.45), (CX / 2, y, 2.45)], .06, RUST, 7) for y in (1.75, 1.95)]
S = sc("Lamp", col=False); S.box((0, 0, -.05), (.95, .2, .06), STEEL); S.box((0, 0, -.11), (.86, .12, .05), (.10, .10, .09))
S = sc("LampOn", col=False); S.box((0, 0, -.115), (.88, .14, .06), (1, .74, .44), k=1)
S = sc("FuseBox", col=False); S.box((0, 0, 1.4), (.7, .16, .9), (.50, .45, .18)); S.box((0, -.09, 1.4), (.56, .03, .74), DARK); [S.box((x, -.115, 1.5), (.1, .05, .3), STEEL) for x in (-.2, .2)]; [S.box((0, -.115, 1.5 + z), (.12, .04, .05), AMBER, k=0) for z in (-.17, .17)]; S.tube([(0, 0, 1.8), (0, 0, WT)], .04, RUST, 7)
# ---- pieces there is one or a few of ----
S = sc("Gen"); S.box((0, .9, .75), (2.8, 1.3, 1.1), (.42, .36, .15)); S.box((0, .9, .1), (3.0, 1.45, .2), STEEL); [S.tube([(x, .9, 1.25), (x, .9, 1.65)], .22, STEEL, 12) for x in (-.9, -.3, .3, .9)]; S.tube([(1.41, .9, .85), (2.1, .9, .85)], .5, STEEL, 16); S.tube([(-1.2, .9, 1.31), (-1.2, .9, WT)], .13, RUST, 10); S.box((1.0, .22, 1.0), (.5, .08, .5), DARK); S.tube([(-.55, .4, 1.25), (-.55, .4, 1.42)], .09, (.6, .12, .08), 10)
S = sc("Can", col=False); S.box((0, 0, .24), (.4, .2, .46), (.62, .12, .08)); S.box((0, 0, .51), (.22, .05, .06), DARK); S.tube([(.14, 0, .47), (.17, 0, .56)], .035, DARK, 8); [S.box((0, s * .105, .24), (.3, .02, .3), (.5, .09, .06), rot(0, 0, 0)) for s in (-1, 1)]
S = sc("Fuse", col=False); S.tube([(0, 0, 0), (0, 0, .05)], .045, (.62, .47, .2), 10); S.tube([(0, 0, .05), (0, 0, .23)], .038, AMBER, 10, k=1); S.tube([(0, 0, .23), (0, 0, .28)], .045, (.62, .47, .2), 10)
for n, c in (("Red", (1, .08, .04)), ("Green", (.1, 1, .25))): S = sc(n, col=False); S.box((0, 0, 0), (.07, .04, .07), c, k=1)
# ---- the hull, cut open over the hold and over the companionway; the main deck; the hold's cargo; the gangway ----
HX0, HX1, HY = X0 + HOLD[0] * CX + 1.5, X0 + HOLD[1] * CX - 1.5, 5.5; EX = X0 + (ENTRY[1] + .5) * CX; E0, E1 = EX - 2.0, EX + 2.0; S = sc("Hull", "Hull")
# (the dump is Unreal's: its triangles run the other way round than ours, or the hull is seen from the inside only)
for q in json.load(open(REPO + "/dc_work/boats_1226/large/geom/SM_ContainerShip_Hull.json")):
    v = np.array(q["v"]) / 100; P = v[np.array(q["t"]).reshape(-1, 3)]; small = "StreetRacer" in q["slot"]
    if not small: P = fine(P, 3.0)[0]
    v = P.reshape(-1, 3); t = np.arange(len(v)).reshape(-1, 3); m = P.mean(1); up = np.abs(m[:, 2] - 7.07) < .3; b0, b1 = P[..., 0].min(1), P[..., 0].max(1); y0, y1 = P[..., 1].min(1), P[..., 1].max(1)
    cut = up & (((b1 > HX0) & (b0 < HX1) & (y1 > -HY) & (y0 < HY)) | ((b1 > E0) & (b0 < E1) & (y1 > -.85) & (y0 < .85))); r = noise(m[:, 0], m[:, 1], m[:, 2], 3.5, 4) + .5 * noise(m[:, 0], m[:, 1] * 2, m[:, 2] * .4, 1.1, 6); r = np.clip(r * .7 + .35 + np.clip((SEA + 4 - m[:, 2]) * .15, 0, .5), 0, 1)[:, None]
    base = np.array(DARK if q["slot"] == "Windows" else (.45, .47, .45) if q["slot"] == "Body_1" else (.20, .23, .25)); S.add(v, t[~cut][:, ::-1], (base * (1 - r) + np.array(RUST) * r)[~cut], .08)
D = sc("Deck", "Ext"); hy = lambda x: 14.8 if x < 41 else 13.6
xs = sorted({-46., 46., HX0, HX1, E0, E1, *np.arange(-46, 46, 4.).tolist()})
for a, b in zip(xs[:-1], xs[1:]):
    if b - a < .05: continue
    m = (a + b) / 2; y = hy(b); h = HY if HX0 < m < HX1 else .85 if E0 < m < E1 else 0
    for u, w in (((-y, -h), (h, y)) if h else ((-y, y),)): D.box((m, (u + w) / 2, DT - .15), (b - a, w - u, .3), FLOOR)
for a, b in (((HX0 - .08, -HY), (HX1 + .08, -HY)), ((HX0 - .08, HY), (HX1 + .08, HY)), ((HX0, -HY), (HX0, HY)), ((HX1, -HY), (HX1, HY))): D.wall(a, b, DT - .02, DT + 1.0, .16, RUST)
D.box((HX0 - 3.6, 0, DT + 1.55), (7, 11.5, .35), RUST, rot(0, -24, 2))
for s in (-1, 1): D.wall((E0 + .3, s * .98), (E1 + .4, s * .98), DT - .02, DT + 2.35, .12, PAINT)
D.wall((E1 + .34, -.95), (E1 + .34, .95), DT - .02, DT + 2.35, .12, PAINT); D.box((EX + .3, 0, DT + 2.42), (4.6, 2.3, .14), RUST)   # the companionway: the way down from the deck
D.box((-16, 7, DT + .6), (3, 2.4, 1.2), RUST); D.box((36, -8, DT + .5), (2.6, 2.0, 1.0), PAINT); [D.tube([(x, y, DT), (x, y, DT + .5), (x, y, DT + .55)], [.22, .22, .32], RUST, 12) for x in (-30, -28.6, 34, 35.4) for y in (-12.5, 12.5)]; D.heap((-24, -8, DT), 2.2, 1.6, .7, RUST, 18, (.2, .5))
G = sc("Gangway", "Ext"); GX0, GY = -19.5, 17.55; G.box((GX0 - 2.6, GY, SEA + .1), (6.4, 3.4, .7), (.26, .25, .22)); [G.tube([(GX0 - 5.2 + i * 2.6, GY + s * 1.2, SEA - .5), (GX0 - 4.0 + i * 2.6, GY + s * 1.2, SEA - .5)], .42, RUST, 10) for i in range(3) for s in (-1, 1)]
G.stairs((GX0, GY, SEA + .45), (-1.4, GY, DT + .02), 1.6, RUST, 64); G.box((.2, 16.7, DT - .06), (3.2, 3.4, .16), RUST); [G.beam((x, GY + .83, z0), (x, GY + .83, z0 + 1.0), .05, RUST) for x, z0 in [(GX0 + (i + .3) * 1.8, SEA + .45 + (i + .3) * 1.8 / (-1.4 - GX0) * (DT - SEA - .45)) for i in range(10)]]; G.beam((GX0 + .3, GY + .83, SEA + 1.6), (-1.4, GY + .83, DT + 1.0), .05, RUST); [G.beam(a, b, .05, RUST) for a, b in (((1.75, 15.6, DT + 1), (1.75, 18.3, DT + 1)), ((-1.4, 18.3, DT + 1), (1.75, 18.3, DT + 1)), ((1.75, 18.3, DT), (1.75, 18.3, DT + 1)), ((-1.4, 18.3, DT), (-1.4, 18.3, DT + 1)))]
G.stairs((GX0 - 8.8, GY, SEA - 1.9), (GX0 - 5.8, GY, SEA + .45), 2.4, RUST, 12)   # and down into the water, for a swimmer
C = sc("Hold"); hz = Z[1]
for x, y, z, yaw, col in ((4.8, -8.6, 0, 0, (.35, .16, .12)), (13, -8.8, 0, 4, (.16, .24, .30)), (5.0, -8.7, 2.45, -3, (.18, .28, .20)), (14, 8.8, 0, 182, (.38, .28, .12)), (4.3, 8.9, 0, 3, (.2, .22, .25))):
    if z == 0: C.box((x, y, hz + 1.22), (5.4, 2.4, 2.4), col, rot(yaw)); [C.box(np.array([x, y, hz + 1.22]) + rot(yaw) @ np.array([u, 0, 0]), (.12, 2.5, 2.3), tuple(np.array(col) * .7), rot(yaw)) for u in np.arange(-2.4, 2.5, .6)]
C.heap((13.5, 2.6, hz), 1.8, 1.4, .8, RUST, 26, (.2, .45)); [C.tube([(5.0 + i * .7, 3.2 + (i % 2) * .5, hz), (5.0 + i * .7, 3.2 + (i % 2) * .5, hz + .9)], .3, RUST, 12) for i in range(4)]
C.tube([(9.5, -1.0, DT + 4), (9.5, -1.0, hz + 1.6)], .03, (.8, .62, .4), 6); [C.beam(a, b, .22, RUST) for a, b in (((9.5, -7, DT), (9.5, -7, DT + 4.1)), ((9.5, 7, DT), (9.5, 7, DT + 4.1)), ((9.5, -7.1, DT + 4.0), (9.5, 7.1, DT + 4.0)))]
# ---- sixteen voyages ----
UNIT = ["Floor", "FloorHole", "Stairs", "WallX", "WallXDoor", "WallY", "WallYDoor", "Rail", "Crate", "Barrel", "Bunk", "Shelf", "Pipes", "Lamp", "FuseBox"]; U = {n: i for i, n in enumerate(UNIT)}
def voyage(seed):
    L = layout(seed); rng = np.random.default_rng(seed + 900); I = []; put = lambda u, c, p, yaw=0: I.append((sec(min(max(c, 0), NC - 1)), U[u], *[int(round(q * 100)) for q in p], int(round(yaw)) % 360))
    stn = {(d, c, r) for d, c, r, _ in L["ST"]} | {u for *_, u in L["ST"]}; keys = [*L["box"].values(), *L["fuse"].values(), *L["fuel"], *L["hide"]]; assert ENTRY not in stn and ENTRY not in keys and L["gen"] not in stn and not stn & set(keys), "a key room with stairs"
    G_ = L["G"]; free = lambda n: [m for m in ((n[0], n[1], n[2] + 1), (n[0], n[1], n[2] - 1)) if m not in G_[n]]; top = {u for *_, u in L["ST"]}; side = {}
    for n in L["C"]:
        d, c, r = n; p = pos(n); put("FloorHole" if n in top else "Floor", c, p)
        for m, x, y, w in (((d, c + 1, r), CX / 2, 0, "WallY"), ((d, c - 1, r), -CX / 2, 0, "WallY"), ((d, c, r + 1), 0, CY / 2, "WallX"), ((d, c, r - 1), 0, -CY / 2, "WallX")):
            k = L["E"].get(L["e"](n, m)); ins = m in G_
            if d >= 2 and HOLD[0] <= c < HOLD[1] and m[1] == c and m[2] in (1, 3) and w == "WallX": put("Rail", c, p + [x, y, 0]); continue
            if (ins and n > m) or k == "open": continue
            put(w + ("Door" if k == "door" else ""), c, p + [x, y, 0], (90 if w == "WallY" else 0) + (180 if rng.uniform() < .5 else 0))
        if d >= 1 and not HOLD[0] <= c < HOLD[1] and n not in top and n != ENTRY and r % 2 == 0: put("Pipes", c, p)
    for d, c, r, up in L["ST"]: q = pos(up); put("Stairs", c, (q[0], q[1], Z[d]))
    put("Stairs", ENTRY[1], pos(ENTRY) + [0, 0, 0])
    for n in L["C"]:
        if n in stn or n == ENTRY or n == L["gen"] or HOLD[0] <= n[1] < HOLD[1]: continue
        p = pos(n); s0 = -1 if n in keys and free(n) and free(n)[0][2] > n[2] else 1; big = n not in keys and rng.uniform() < .35
        if big: s = rng.choice([-1, 1]); put("Bunk" if n[0] >= 2 and rng.uniform() < .6 else "Shelf", n[1], p + [rng.choice([-1, 1]) * 1.75, s * 1.88, 0])
        for x in (-1, 1):
            for s in (-1, 1):
                if rng.uniform() < (.2 if big else .45) and not (n in keys and s == -s0): put("Crate" if rng.uniform() < .5 else "Barrel", n[1], p + [x * 2.2, s * rng.uniform(1.5, 1.8), 0], rng.uniform(0, 360) if False else rng.integers(-10, 11)) if not big else None
    def wallside(n):   # the side wall (y) of a room that has no door in it
        f = free(n); assert f, "no wall for it"; return f[0][2] - n[2]
    box = []; [box.append((n, wallside(n))) for n in (L["box"][k] for k in range(4))]
    for n, s in box: put("FuseBox", n[1], pos(n) + [0, s * (CY / 2 - .16), 0], 0 if s > 0 else 180)
    spot = lambda n: pos(n) + [0, wallside(n) * 1.75, 0]
    for n in [*L["hide"], *L["fuse"].values()]: put("Crate", n[1], spot(n), 7)
    lamps = []
    for k in range(4):
        C_ = [n for n in L["C"] if sec(n[1]) == k and n not in top]; pick = [L["gen"] if k == 0 else C_[0]]
        while len(pick) < 9: pick.append(max(C_, key=lambda n: min(np.linalg.norm((pos(n) - pos(m)) * [1, 1, 2.5]) for m in pick)))
        for n in pick: z = Z[n[0]] + RISE - .14 if n[0] < 3 else DT - .3; put("Lamp", n[1], (pos(n)[0], pos(n)[1], z)); lamps.append((k, pos(n)[0], pos(n)[1], z))
    return L, sorted(I), dict(box=[(pos(n) + [0, s * (CY / 2 - .3), 1.4]).tolist() for n, s in box], fuse=[(spot(L["fuse"][k]) + [0, 0, .81]).tolist() for k in range(4)], fuel=[(pos(n) + ([0, 0, 0] if HOLD[0] <= n[1] < HOLD[1] else [0, wallside(n) * 1.6, 0])).tolist() for n in L["fuel"]], hide=[(spot(n) + [0, 0, .80]).tolist() for n in L["hide"]], lamp=lamps)
GOOD = W + "/good.json"; seeds = [int(sys.argv[2])] if "seed" in sys.argv else json.load(open(GOOD))
def drawn(q):
    try: return voyage(q)
    except AssertionError as x: print("seed", q, "no:", x); return None
if "all" in sys.argv:   # every candidate in a process of its own (python ghost.py seed 31); the first sixteen without a fault are the voyages
    import subprocess; from concurrent.futures import ThreadPoolExecutor
    def one(q): r = subprocess.run([sys.executable, "-X", "utf8", __file__, "seed", str(q)], capture_output=True, text=True); print(q, "OK" if not r.returncode else "no", "|", " | ".join((r.stdout + r.stderr[-200:]).splitlines()[-4:])[:420], flush=True); return not r.returncode
    seeds = []; c = [q for q in range(27, 27 + 120) if drawn(q)]; print(len(c), "candidates", flush=True)
    while len(seeds) < VOY and c: seeds += [q for q, k in zip(c[:8], ThreadPoolExecutor(8).map(one, c[:8])) if k]; c = c[8:]
    seeds = seeds[:VOY]; assert len(seeds) == VOY; json.dump(seeds, open(GOOD, "w"))
V = [drawn(q) for q in seeds]
if "seed" in sys.argv and not V[0]: sys.exit(1)
print("voyages from seeds", seeds, "; pieces each", [len(v[1]) for v in V][:4], "...")
print("wall joints looked through:", sum(seams(S, n) for n, S in SC.items()), "rays, all closed")
def whole(S): return np.concatenate(S.v), np.concatenate(S.t), np.concatenate(S.c), np.concatenate(S.k)
SC["Gen"].v = [np.c_[(q[:, 0] - .3) * .8, (q[:, 1] - .9) * .8 + .9, np.interp(q[:, 2], (0, 1.7, 2.66), (0, 1.36, 2.66))] for q in SC["Gen"].v]   # doors come on any side of its room: small, and in the middle
M = {n: whole(SC[n]) for n in SC}; gen = pos((0, 1, 1)) + [0, -.9, 0]; print("a voyage has", max(sum(len(M[UNIT[i[1]]][1]) for i in v[1]) for v in V), "triangles at most, the hull", len(M["Hull"][1]))
def check(v):
    L, I, K = v; w = Walk((-50, -18, -7.5), (52, 20, 10.5), .1); parts = [M["Hull"][:2], M["Deck"][:2], M["Gangway"][:2], M["Hold"][:2], (M["Gen"][0] + gen, M["Gen"][1])]
    for _, u, x, y, z, yaw in I:
        if FLAG[UNIT[u]][1]: parts.append((M[UNIT[u]][0] @ rot(yaw).T + np.array([x, y, z]) / 100, M[UNIT[u]][1]))
    w.flood(w.solid(parts), (GX0 - 2.6, GY, SEA + .45)); bad = [str(n) for n in L["C"] if not w.reach(pos(n), 1.6)]; q = [(k, i) for k in ("box", "fuse", "fuel", "hide") for i, p in enumerate(K[k]) if not w.reach((p[0], p[1], p[2] - (1.4 if k == "box" else 0)), 1.35, 1.0)]
    print("  from the pontoon: rooms out of reach", bad or "none", "; things out of reach", q or "none", "; generator", w.reach(gen + [0, -.6, 0], .6)); return not bad and not q
def wide(v, q):   # (the grid ends at the stern wall, x -48: the gap behind it cannot be reached, checked 28 Dec, and only gives false hits)  the same clearance as clearance.py: nowhere under 0.95 m as it reads (up to 0.4 m too narrow on stairs; the 0.8 m corner reads 0.8), and nowhere to be stuck for good (a dozen cells = on a bunk: he steps off as he stepped on)
    import _clearance_ship as c, io, contextlib; L, I, K = v; P = [M["Hull"][:2], M["Deck"][:2], M["Gangway"][:2], M["Hold"][:2], (M["Gen"][0] + gen, M["Gen"][1]), *[(M[UNIT[u]][0] @ rot(w).T + np.array([x, y, z]) / 100, M[UNIT[u]][1]) for _, u, x, y, z, w in I if FLAG[UNIT[u]][1]]]
    t = io.StringIO()
    with contextlib.redirect_stdout(t): c.check("ghost_%d" % q, P, (-48.2, -18, -7.5), (52, 20, 13), (GX0 - 2.6, GY, SEA + .45), {"room%d" % i: (tuple(pos(n)), 1.7) for i, n in enumerate(L["C"])}, st=.1)
    t = t.getvalue(); print(" ".join(t.split())); n = [float(a.split()[0]) for a in t.split("narrowest ")[1:]]; k = [int(b.split(")")[0]) for b in t.split("narrowest")[0].split("], ")[1:]]; return max(k or [0]) <= 20 and "not reached none" in t and min(n) >= .95
if "seed" in sys.argv: sys.exit(0 if check(V[0]) and wide(V[0], seeds[0]) else 1)
if "all" not in sys.argv and "quick" not in sys.argv: assert check(V[0])
V = V[:VOY]; assert len(V) == VOY; json.dump(dict(put=[[UNIT[u], *q] for _, u, *q in V[0][1]], gen=gen.tolist(), foot=[GX0 - 2.6, GY, SEA + .45], room=[pos(n).tolist() for n in V[0][0]["C"]]), open(W + "/voyage0.json", "w"), default=float)   # for clearance.py
[os.remove(p) for p in glob.glob(W + "/out_*.npz")]; names = sorted(SC)
for n in names:
    v, t, c, k = M[n]; main, col = FLAG[n]; slots = ([main] if (k != 1).any() else []) + (["Glow"] if (k == 1).any() else []); u, i = np.unique(t, return_inverse=True); np.savez_compressed(f"{W}/out_SM_EX_Ghost_{n}.npz", v=v[u], t=i.reshape(-1, 3), c=c, slots=np.array(slots), slot=np.where(k == 1, len(slots) - 1, 0))
json.dump(sorted("SM_EX_Ghost_" + n for n in names if not FLAG[n][1]), open(W + "/nocol.json", "w"))
num = lambda q: (lambda s: s + ("f" if "." in s else ".f"))(("%.2f" % q).rstrip("0").rstrip(".")); f = lambda *v: ", ".join(num(q) for q in v); cm = lambda p: [q * 100 for q in p]; SITE = (18650, 2080, -223.74 - SEA); r = np.random.default_rng(8); an = r.uniform(0, 6.28)
fixed = [("Hull", (0, 0, 0)), ("Deck", (0, 0, 0)), ("Gangway", (0, 0, 0)), ("Hold", (0, 0, 0)), ("Gen", gen)]; rows, at = [], []
for v in V:
    at.append([[0] * (len(UNIT) + 1) for _ in range(4)])
    for s in range(4):
        for u in range(len(UNIT)): at[-1][s][u] = len(rows); rows += [i[2:] for i in v[1] if i[0] == s and i[1] == u]
        at[-1][s][len(UNIT)] = len(rows)
pts = lambda key, n: ", ".join("{%s}" % ", ".join("{%s}" % f(*cm(p)) for p in v[2][key][:n]) for v in V)
inc = ["// GENERATED by dc_work/explore/ghost/ghost.py -- edit that, not this", "#pragma once", "namespace ghost {", "enum Mesh { %s };" % ", ".join("m" + n for n in names), "static const wchar_t* kMesh[] = {%s};" % ", ".join(f'L"/Game/DC/Explore/Ghost/SM_EX_Ghost_{n}.SM_EX_Ghost_{n}"' for n in names),
       "static const SPiece kPiece[] = {%s};" % ", ".join("{%d, %s, 0}" % (names.index(n), f(*cm(p), 0, 0, 0, 1, 1, 1)) for n, p in fixed),
       'static const SSite kSite0 = {"ghost", %.0f, %.0f, %.0f, 0, -1, 0, %d, 0, 0, 0, 6, {0, 0, 0, 0, 0, 0}, 0, %.0f, %.0f};' % (*(q * 100 for q in SITE), len(fixed), SITE[0] * 100 + 13000 * np.cos(an), SITE[1] * 100 + 13000 * np.sin(an)),
       f"static const int kVoyages = {VOY}, kUnits = {len(UNIT)}, kLampsEach = 9, uLamp = {U['Lamp']};", "static const int kUnit[] = {%s};" % ", ".join("m" + n for n in UNIT), "struct Inst { short x, y, z, yaw; };   // local cm, degrees",
       "static const Inst kInst[] = {%s};" % ",".join("{%d,%d,%d,%d}" % i for i in rows), "static const int kFrom[kVoyages][4][kUnits + 1] = {%s};" % ", ".join("{%s}" % ", ".join("{%s}" % ",".join(map(str, s)) for s in v) for v in at),
       "static const SHide kHides[kVoyages][6] = {%s};" % pts("hide", 6), "static const SHide kFuse[kVoyages][4] = {%s};" % pts("fuse", 4), "static const SHide kBox[kVoyages][4] = {%s};" % pts("box", 4), "static const SHide kFuel[kVoyages][2] = {%s};" % pts("fuel", 2),
       "static const SHide kLamps[kVoyages][4][kLampsEach] = {%s};" % ", ".join("{%s}" % ", ".join("{%s}" % ", ".join("{%s}" % f(*cm(q[1:])) for q in v[2]["lamp"] if q[0] == s) for s in range(4)) for v in V),
       "static const float kGen[3] = {%s}, kEntry[3] = {%s}, kSea = %s, kFoot[3] = {%s};" % (f(*cm(gen)), f(*cm(pos(ENTRY))), num(SEA * 100), f(*cm((GX0 - 2.6, GY, SEA + .45)))), "}"]
open(REPO + "/mt_loader/plugins/explore_ghost.inc", "w").write("\n".join(inc) + "\n"); print(len(names), "meshes,", len(rows), "instances in all voyages")
