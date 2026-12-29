"""estate.py (27 Dec 2026): four ruined estates over a wine cellar labyrinth, for the game. Metres, each in its own frame: 0,0,0 = the terrace's top over the stair tower,
-y = the front. The labyrinth is drawn in the game (explore_cellar.hpp) from the unit pieces made here; per estate this bakes the ruin (terrace, walls, garden, well), the
stair tower and well shaft, and the hill with its two holes.   python sites.py first; python estate.py [check] -> work/out_*.npz, mt_loader/plugins/explore_estate.inc"""
import os, sys, json, glob; import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/..", H + "/../sites2", H + "/../sites"]; REPO = os.path.abspath(H + "/../../.."); W = H + "/work"; os.makedirs(W, exist_ok=True)
from kit2 import *; import shapely as sh; from shapely.geometry import Polygon; from find_mines import xf; import heap29
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work"   # (kit2 has its own H)
BRICK, STONE, WOOD, DARK, RUST, IRON, FLAG_, EARTH, CLOTH = (.34, .19, .14), (.33, .31, .28), (.30, .19, .12), (.10, .09, .08), (.40, .23, .14), (.13, .13, .14), (.27, .25, .23), (.22, .17, .12), (.42, .36, .28)
C, SPRING, CROWN, TOP, FL = 5., 2.6, 4.4, 4.75, 3.5; NX, NY = 14, 11; SITES = json.load(open(H + "/work/sites.json")); WELL = [(1, 5), (12, 4), (1, 3), (12, 6)]   # the well's vault of each estate
SC, META = {}, {}
def sc(n, main="Kit", col=True): SC[n] = Scene2(99 if n == "ArchRack" else len(SC) - ("ArchRack" in SC) + 3); META[n] = (main, col); return SC[n]
cell = lambda i, j: np.array([(i - 7) * C, 5 + j * C])
# ---- the unit pieces of the labyrinth; a vault's origin = the middle of its floor; a wall stands on x = 0 along y, its middle at 0 ----
def ceil_(x, y, k=2.1): f = lambda q: np.where(np.abs(q) < k, SPRING + (CROWN - SPRING) * np.sqrt(np.clip(1 - (q / k) ** 2, 0, 1)), SPRING); return np.maximum(f(x), f(y))
def vault(S, hole=0):
    S.slab(-C / 2, C / 2, -C / 2, C / 2, 0, .3, FLAG_, plank=.83); [S.box((a * 2.3, b * 2.3, SPRING / 2), (.4, .4, SPRING), STONE) for a in (-1, 1) for b in (-1, 1)]; [S.box((a * 2.235, b * 2.235, SPRING - .1), (.51, .51, .21), STONE) for a in (-1, 1) for b in (-1, 1)]
    n = 24; g = np.linspace(-C / 2, C / 2, n + 1); X, Y = np.meshgrid(g, g, indexing="ij"); Z = ceil_(X, Y); I = np.arange((n + 1) ** 2).reshape(n + 1, n + 1); a, b, c, d = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); mx, my = (X[:-1, :-1] + X[1:, 1:]).ravel() / 2, (Y[:-1, :-1] + Y[1:, 1:]).ravel() / 2; k = np.hypot(mx, my) > hole
    v = np.concatenate([np.stack([X, Y, Z], 2).reshape(-1, 3), np.stack([X, Y, 0 * Z + TOP], 2).reshape(-1, 3)]); m = (n + 1) ** 2; t = [np.stack([a, c, b], 1)[k], np.stack([a, d, c], 1)[k], np.stack([a, b, c], 1)[k] + m, np.stack([a, c, d], 1)[k] + m]
    E = np.sort(np.concatenate([t[0][:, [0, 1]], t[0][:, [1, 2]], t[0][:, [2, 0]], t[1][:, [0, 1]], t[1][:, [1, 2]], t[1][:, [2, 0]]]), 1); u, q = np.unique(E, axis=0, return_counts=True); rim = u[q == 1]; t += [np.stack([rim[:, 0], rim[:, 1], rim[:, 1] + m], 1), np.stack([rim[:, 0], rim[:, 1] + m, rim[:, 0] + m], 1)]; course = np.floor(np.r_[np.arange(k.sum()), np.arange(k.sum())] / 3)
    t = np.concatenate(t); S.add(v, t, np.array(BRICK) * (1 + .13 * np.sin(np.floor(v[t].mean(1)[:, 0] / .42) * 2.1 + np.floor(v[t].mean(1)[:, 1] / .42) * 3.7))[:, None], .03)
S = sc("Vault"); vault(S)
S = sc("VaultWell"); vault(S, 1.3); [S.box((1.42 * np.cos(q), 1.42 * np.sin(q), 4.42 + .013 * (j % 4 + (j == 12))), (.5, .78, 1.1), STONE, rot(np.degrees(q))) for j, q in enumerate(np.arange(0, 6.28, .4833))]; S.tube([(0, 0, .0), (0, 0, .015)], 1.6, (.05, .06, .06), 18); S.heap((.9, .8, 0), .7, .6, .35, BRICK, 14, (.08, .2))
def bricks(S, y0, y1, z0, z1, th, col=BRICK):   # courses of big blocks on a mortar core, a joint of a centimetre or two between them: blocks never lie in each other or in one plane
    z, r = z0, 0; S.box((0, (y0 + y1) / 2, (z0 + z1) / 2), (th - .035, y1 - y0, z1 - z0), np.array(col) * .45)
    while z < z1 - .02:
        h = min(.47, z1 - z); cut = sorted({y0, y1, *[q for q in np.arange(-3 + .55 * (r % 2), 3, 1.1) if y0 + .15 < q < y1 - .15]}); [S.box((0, (a + b) / 2, z + h / 2), (th + S.rng.uniform(0, .035), b - a - .016, h - .016), np.array(col) * S.rng.uniform(.80, 1.16), jit=.007) for a, b in zip(cut[:-1], cut[1:])]; z += h; r += 1
def arch(S, half=1.0, h=2.45, slot=0):   # the bricks end inside the jambs and over the lintel's underside: no two faces in one plane. slot = +1: the jamb there is two cheeks, a rack slides in between them
    [bricks(S, *((-2.5, -half - .12) if s < 0 else (half + .12, 2.5)), 0, 4.6, .4) for s in (-1, 1)]; bricks(S, -half - .12, half + .12, h + .05, 4.6, .4); S.box((0, 0, h + .13), (.58, 2 * half + .5, .26), STONE)
    for s in (-1, 1): [S.box((x, s * (half + .12), h / 2), (b, .24, h), STONE) for x, b in (((-.235, .09), (.235, .09)) if s == slot else ((0, .56),))]
def rack(S, y0, y1, side, h=2.3, dep=.36, base=.2):
    x = side * (base + dep / 2); m = round((y1 - y0) / .8); ys = np.linspace(y0 + .03, y1 - .03, m + 1); [S.box((x, y, h / 2), (dep, .06, h), WOOD) for y in ys]; zs = np.arange(.12, h, .36); [S.box((x, (y0 + y1) / 2, z), (dep - .03, y1 - y0 - .02, .04), WOOD) for z in zs]
    for z in zs[:-1]:
        for y in np.arange(y0 + .15, y1 - .1, .125):
            if S.rng.uniform() < .72 and abs(ys - y).min() > .07: q = S.rng.uniform(-.03, .03); S.tube([(side * (base + .03), y, z + .065), (side * (base + .24) + q, y, z + .065), (side * (base + .30) + q, y, z + .065), (side * (base + .37) + q, y, z + .065)], [.042, .042, .016, .015], ((.06, .12, .07), (.09, .06, .04), (.05, .07, .08))[S.rng.integers(3)], 6)
S = sc("Wall"); bricks(S, -2.5, 2.5, 0, 4.6, .4)
S = sc("WallRack"); bricks(S, -2.5, 2.5, 0, 4.6, .4); [rack(S, -1.7, 1.7, s) for s in (-1, 1)]
S = sc("Arch"); arch(S)
S = sc("ArchRack"); arch(S, slot=1)
S = sc("Gate"); [S.tube([(0, y, .04), (0, y, 2.42)], .022, IRON, 6) for y in np.arange(-.92, .93, .184)]; [S.box((0, 0, z), (.05, 1.96, .07), IRON) for z in (.18, 1.25, 2.3)]
SLIDE = 2.01   # explore_estate_fit.hpp kSlide: the rack goes 2.01 m along +y into the wall, 3 cm deep of the jamb; it is 34 cm thick, the wall 40
S = sc("RackDoor"); S.box((0, 0, 1.2125), (.02, 1.90, 2.365), DARK); ys_ = np.linspace(-.955, .955, 5); [S.box((0, y, 1.22), (.34, .05, 2.40), WOOD) for y in ys_]; [S.box((0, 0, z), (.32, 1.91, .04), WOOD) for z in np.r_[np.arange(.10, 2.3, .36), 2.37]]
for z in np.arange(.10, 2.2, .36):   # bottles on both sides of the board, their necks towards you
    for y in np.arange(-.86, .87, .125):
        for a in (-1, 1):
            if S.rng.uniform() < .8 and abs(ys_ - y).min() > .07: S.tube([(a * .008, y, z + .065), (a * .085, y, z + .065), (a * .115, y, z + .065), (a * (.155 + S.rng.uniform(0, .012)), y, z + .065)], [.042, .042, .016, .015], ((.06, .12, .07), (.09, .06, .04), (.05, .07, .08))[S.rng.integers(3)], 6)
S = sc("Scrape"); [S.box((s * x, .12 + o, .001), (.02 + .01 * (o > 0), l, .022), (.45, .42, .37)) for s in (-1, 1) for x, o, l in ((.33, .0, 1.7), (.37, .15, 1.2), (.42, -.1, .8))]   # what gives a hidden door away: marks on the floor, along the wall
S = sc("Fallen"); bricks(S, -2.5, -1.75, 0, 4.6, .4); bricks(S, 1.75, 2.5, 0, 4.6, .4); [S.rock((0, s * 1.65, z), .3, BRICK) for s in (-1, 1) for z in np.arange(2.5, 4.3, .42)]
S.hull(np.array([(x * a, y * b, z) for z, a, b in ((-.05, 1.35, 2.05), (1.88, .62, 1.75)) for x in (-1, 1) for y in (-1, 1)]), BRICK); [S.hull(np.array([(e * x, y * b, z) for z, x, b in ((-.04, .3, 1.72), (-.04, 2.15, 1.6), (.93, .3, 1.6), (.93, 1.95, 1.45)) for y in (-1, 1)]), BRICK) for e in (-1, 1)]; [S.box((S.rng.uniform(-.5, .5), S.rng.uniform(-1.4, 1.4), 1.80 + .008 * j), (.45, .3, .16), BRICK, rot(S.rng.uniform(0, 90))) for j in range(9)]
for _ in range(80): z = S.rng.uniform(0, 1) ** 1.5 * 1.6; s = S.rng.choice([-1, 1]); S.box((s * (1.33 - .34 * z), S.rng.uniform(-1.7, 1.7), z + .1), S.rng.uniform(.16, .36, 3), BRICK, rot(*S.rng.uniform(-40, 40, 3)), jit=.2)
def cask(S, x, y, z, r, l):   # lying along x
    q = np.linspace(-l / 2, l / 2, 7); S.tube([(x + a, y, z) for a in q], [r * (1 - .17 * (2 * a / l) ** 2) for a in q], WOOD, 16); [S.tube([(x + a - .035, y, z), (x + a + .035, y, z)], r * (1 - .17 * (2 * a / l) ** 2) + .012, IRON, 16) for a in (-.36 * l, -.15 * l, .15 * l, .36 * l)]; S.tube([(x + l / 2 - .01, y, z - r * .5), (x + l / 2 + .1, y, z - r * .5)], .03, (.5, .38, .15), 6)
# things that stand against a wall: the wall is at x = 0, they reach out to +x, the middle is at y = 0
S = sc("Casks"); [cask(S, .82, y, .62, .5, 1.1) for y in (-1.15, 0, 1.15)]; [cask(S, .82, y, 1.42, .5, 1.1) for y in (-.58, .58)]; [S.box((x, 0, .09), (.14, 3.6, .18), DARK) for x in (.5, 1.15)]
S = sc("Tun"); cask(S, 1.15, 0, 1.33, 1.2, 1.7); [S.box((x, 0, .13), (.24, 2.2, .26), DARK) for x in (.62, 1.68)]
S = sc("Crates"); [S.box((x, y, z), (.72, .8, .5), WOOD, rot(a)) for x, y, z, a in ((.7, -.6, .25, 4), (.75, .5, .25, -7), (.68, -.1, .76, 12))]; [S.box((x, y, z + .255), (.74, .06, .02), DARK, rot(a)) for x, y, z, a in ((.7, -.6, .25, 4), (.75, .5, .25, -7), (.68, -.1, .76, 12))]
S = sc("Table"); S.box((.85, 0, .74), (.9, 1.7, .07), WOOD); [S.box((.85 + a * .35, b * .7, .35), (.09, .09, .70), WOOD) for a in (-1, 1) for b in (-1, 1)]; S.tube([(.8, .5, .78), (.8, .5, .79), (.8, .5, .8), (.8, .5, .93)], [.09, .09, .03, .028], (.8, .76, .62), 8); S.tube([(.8, .5, .935), (.8, .5, .96), (.8, .5, .99)], [.008, .013, .003], (1, .62, .25), 6, k=1); [S.tube([(1.0, y, .775), (1.0, y, .95), (1.0, y, 1.0), (1.0, y, 1.07)], [.04, .04, .015, .014], (.06, .12, .07), 7) for y in (-.3, -.45)]; S.box((.75, -.1, .785), (.3, .22, .015), CLOTH, rot(15)); S.box((1.55, .1, .24), (.36, .4, .06), WOOD); [S.box((1.55 + a * .13, .1 + b * .15, .11), (.05, .05, .21), WOOD) for a in (-1, 1) for b in (-1, 1)]
S = sc("Wheel"); S.box((.10, 0, 1.2), (.2, .5, 1.5), STONE); S.tube([(.18, 0, 1.25), (.42, 0, 1.25)], .05, IRON, 8); q = np.linspace(0, 2 * np.pi, 17); S.tube([(.40, .42 * np.cos(a), 1.25 + .42 * np.sin(a)) for a in q], .028, RUST, 6); [S.tube([(.40, 0, 1.25), (.40, .42 * np.cos(a), 1.25 + .42 * np.sin(a))], .02, RUST, 6) for a in np.arange(0, 6.2, 1.047)]; [S.tube([(.12 + .02 * (i % 2), .16, 1.93 + .1 * i), (.12 + .02 * (i % 2), .16, 2.02 + .1 * i)], .022, IRON, 6) for i in range(26)]
S = sc("Rubble", col=False); S.heap((0, 0, 0), .8, .7, .2, BRICK, 16, (.05, .15))
# ---- one estate: the ruin over the ground, the tower and the well under it, the hill ----
HM = json.load(open(W + "/hills.json")); ROW = {}
for l in open(REPO + "/static_meshes_parts/sm_00000.jsonl"):
    if any('"%s"' % s["hill"] in l for s in SITES): r = json.loads(l); ROW[r["actor_label"]] = r
def grounded(s):
    r = ROW[s["hill"]]; q = HM[r["asset_key"]]["secs"][0]; T = xf(r, np.array(q["v"]))[np.array(q["t"]).reshape(-1, 3)] - np.array(s["p"]); T = T @ rot(s["yaw"]); m = (T[:, :, 0].min(1) < 60) & (T[:, :, 0].max(1) > -60) & (T[:, :, 1].min(1) < 75) & (T[:, :, 1].max(1) > -50); T = T[m]; M = np.linalg.pinv(np.concatenate([T[:, :, :2], np.ones((len(T), 3, 1))], 2)); P = np.einsum("nij,nj->ni", M, T[:, :, 2]); I = np.linalg.pinv(np.concatenate([T[:, :, :2], np.ones((len(T), 3, 1))], 2).transpose(0, 2, 1))
    def z(x, y): w = I @ np.array([x, y, 1.]); k = (w > -1e-6).all(1); return float((P[k] @ np.array([x, y, 1.])).max()) if k.any() else -99.
    return z
def standing_only(S, L):   # L: a wall's stones as (column, from, to, the pieces it is made of): what hangs on nothing (over a window, its neighbours lower) is not there
    ok = {i for i, q in enumerate(L) if q[4]}; Q = list(ok)
    for i in Q: [(ok.add(j), Q.append(j)) for j, q in enumerate(L) if j not in ok and abs(q[0] - L[i][0]) <= 1 and min(q[2], L[i][2]) - max(q[1], L[i][1]) > (.1 if q[0] != L[i][0] else -.01)]
    for i, q in enumerate(L):
        if i not in ok:
            for n in range(*q[3]): S.t[n], S.c[n], S.k[n] = S.t[n][:0], S.c[n][:0], S.k[n][:0]; S.g[n] = S.g[n][:0]
def ruin(S, a, b, h, z, holes=(), th=.55, col=STONE, wave=0., low=.5):   # a burnt wall; z = where its foot stands, a number or the ground's function
    a, b = np.array(a, float), np.array(b, float); l = np.linalg.norm(b - a); m = max(1, int(l / .9)); dd = (b - a) / l; yw = np.degrees(np.arctan2(dd[1], dd[0])); L = []
    for i in range(m):
        u = (i + .5) * l / m; p = a + dd * u; f = z if np.isscalar(z) else min(z(*(p + dd * q)) for q in (-.5, .5)) - .5; g0 = z if np.isscalar(z) else z(*p); top = max(low, h * (.66 + .30 * np.sin(u * .27 + wave * 2.1) + .12 * np.sin(u * .9 + wave))) + S.rng.uniform(-.2, .2); lo = f
        for _, _, z0, z1 in [q for q in holes if q[0] < u < q[1]]:
            if g0 + z0 - lo > .05: n0 = len(S.t); blocks(S, p, lo, g0 + z0, l / m, th, col, yw); L.append((i, lo, g0 + z0, (n0, len(S.t)), lo == f))
            lo = g0 + z1
        if g0 + top - lo > .2: n0 = len(S.t); blocks(S, p, lo, g0 + top, l / m, th, col, yw); L.append((i, lo, g0 + top, (n0, len(S.t)), lo == f))
    standing_only(S, L)
def blocks(S, p, z0, z1, l, th, col, yw):   # one column of a wall, stone on stone
    n = max(1, round((z1 - z0) / .52)); h = (z1 - z0) / n
    for i in range(n): S.box((*p, z0 + (i + .5) * h), (l, th + S.rng.uniform(0, .05), h), np.array(col) * S.rng.uniform(.80, 1.18), rot(yw), jit=.015)
win = lambda *u: [(q - .75, q + .75, .9 + f, 2.7 + f) for q in u for f in (0, 3.6)]
def estate(k, s):
    z = grounded(s); over = max(z(x, y) for x in np.arange(-20, 20.1, 1) for y in np.arange(-11, 16.1, 1)) + .15; s["p"][2] = round(s["p"][2] + over, 2); z = grounded(s)   # the terrace clears every bump under it
    n = 1
    while -n * FL + TOP + 1. > min(z(x, y) for x in np.arange(-38, 33.1, 2.5) for y in np.arange(-3, 58.1, 2.5)): n += 1   # the vaults lie at least a metre under the slope
    ZC = -n * FL; s["flights"] = n; w = cell(*WELL[k]); S = sc(f"Ruin{k}", "Ext"); r = S.rng; g = lambda x, y: min(z(x + a, y + b) for a in (-1, 1) for b in (-1, 1))
    # the terrace: flags over a retaining wall that goes down into the slope
    X0, X1, Y0, Y1 = -20., 20., -11., 16.; S.slab(X0, X1, Y0, Y1, 0, .35, STONE, hole=(-2.5, 2.5, -2.5, 2.5), plank=1.35, jit=.12); low = min(z(x, y) for x in np.arange(X0, X1 + .1, 2) for y in np.arange(Y0, Y1 + .1, 2)); assert max(z(x, y) for x in np.arange(X0 + 1, X1, 2) for y in np.arange(Y0 + 1, Y1, 2)) < -.05, (k, "the hill comes through the terrace")
    for a, b in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0))):
        a, b = np.array(a), np.array(b); l = np.linalg.norm(b - a); d = (b - a) / l; m = int(l / 2); nrm = np.array([d[1], -d[0]])
        for i in range(m): p = a + d * (i + .5) * l / m + nrm * -.33; f = min(z(*(p + d * q)) for q in (-1, 0, 1)) - 1.0; blocks(S, p, f, -.36, l / m, .62, STONE, np.degrees(np.arctan2(d[1], d[0])))
    # steps at the front, down to the slope
    y, h, i = Y0, 0., 0
    while h - .17 > max(z(x, y - .3) for x in (-1.5, 0, 1.5)) - .1 and i < 60: h -= .17; S.box((0, y - .16, h - .45), (3.6 + .004 * (i % 2), .34, .9), STONE); y -= .32; i += 1
    # the house: outer walls, two cross walls, chimneys, what fell down
    q = k * 1.7; ruin(S, (-18, -9), (18, -9), 8.0, 0, win(4, 9, 27, 32) + [(16.6, 19.4, 0, 3.1)], wave=q); ruin(S, (18, -9), (18, 14), 6.5, 0, win(5, 12, 18), wave=q + 1); ruin(S, (18, 14), (-18, 14), 7.5, 0, win(5, 11, 25, 31) + [(17, 19, 0, 2.6)], wave=q + 2); ruin(S, (-18, 14), (-18, -9), 5.5, 0, win(6, 15), wave=q + 3)
    [ruin(S, (x, -8.6), (x, 13.6), 4.6, 0, [(12.2, 14.4, 0, 2.5)], .4, BRICK, q + x) for x in (-9.2, 9.2)]; [S.box((x, 13.0, hh / 2), (2.3, 1.3, hh), BRICK) for x, hh in ((-13.5, 9 + 2.2 * np.sin(q)), (13.5, 7.5 - 2 * np.sin(q)))]; [S.box((x, 12.25, .6), (1.3, .3, 1.2), DARK) for x in (-13.5, 13.5)]
    [S.beam((x, -8.8, 3.5), (x + r.uniform(-2, 2), r.uniform(0, 12), .12), .28, DARK) for x in (-16.5, -14.5, -12, 11, 12.7, 15.2, 16.6)]; [S.heap((x, yy, 0), rr, rr * .8, rr * .35, STONE, 34, (.15, .5)) for x, yy, rr in ((-14, 2.5, 2.6), (13.5, 6, 2.4), (-5.5, 11, 1.8), (6, -6, 1.5))]
    # round the stairs down: a low wall on three sides, open towards the back of the hall
    [S.box((*p, .52), d, STONE) for p, d in (((-2.68, 0), (.32, 5.7, 1.04)), ((2.68, 0), (.32, 5.7, 1.04)), ((0, -2.68), (5.04, .32, 1.04)))]; [S.box((x, 2.9, 1.0), (.5, .5, 2.0), STONE) for x in (-2.68, 2.68)]; [S.rock((x, 2.9, 2.15), .28, STONE) for x in (-2.68, 2.68)]
    # the garden wall on the ground as it lies, a gate, the well
    GX, G0, G1 = 34., -30., 44.; gate = (GX - 2.2, GX + 2.2, -.6, 9.); ruin(S, (-GX, G0), (GX, G0), 2.5, z, [gate], .6, wave=q, low=.35); ruin(S, (GX, G0), (GX, G1), 2.3, z, (), .6, wave=q + 4, low=.35); ruin(S, (GX, G1), (-GX, G1), 2.3, z, (), .6, wave=q + 5, low=.35); ruin(S, (-GX, G1), (-GX, G0), 2.4, z, (), .6, wave=q + 6, low=.35)
    for x in (-2.8, 2.8): f = z(x, G0); S.box((x, G0, f + 1.4), (1.1, 1.1, 4.2), STONE); S.rock((x, G0, f + 3.75), .55, STONE)
    gz = max(z(w[0] + 1.6 * np.cos(a), w[1] + 1.6 * np.sin(a)) for a in np.arange(0, 6.3, .5)); lo_ = min(z(w[0] + 1.8 * np.cos(a), w[1] + 1.8 * np.sin(a)) for a in np.arange(0, 6.3, .5)); R_ = lambda S, z0, z1, col=STONE: [S.box((w[0] + 1.42 * np.cos(a), w[1] + 1.42 * np.sin(a), (z0 + z1) / 2 + .013 * (j % 4 + (j == 12))), (.42, .70 + .004 * (j % 2), z1 - z0), col, rot(np.degrees(a))) for j, a in enumerate(np.arange(0, 6.28, .4833))]
    R_(S, lo_ - .8, gz + .85); [S.beam((w[0] + o * 1.45, w[1], gz + .7), (w[0] + o * 1.45, w[1], gz + 2.9), .18, DARK) for o in (-1, 1)]; S.beam((w[0] - 1.7, w[1], gz + 2.85), (w[0] + 1.7, w[1], gz + 2.85), .2, DARK); S.tube([(w[0] - .5, w[1], gz + 2.67), (w[0] + .5, w[1], gz + 2.67)], .1, WOOD, 8)
    # the tower: one turn = 3.5 m; the side towards the cellar (+y) of each turn is level, the other three rise
    D = sc(f"Shaft{k}"); # walls at 2.3, the core 0.7 m half: flights 1.6 m wide
    for f in range(n + 1):
        zz = ZC + f * FL
        if f: D.slab(-2.5, 2.5, .9, 2.5, zz, .25, FLAG_, plank=.8)
        else: D.slab(-2.5, 2.5, -2.5, 2.5, zz, .3, FLAG_, plank=.83)
        if f == n: break
        D.stairs((1.5, .9, zz), (1.5, -.9, zz + FL / 3), 1.65, STONE, 6); D.slab(.9, 2.5, -2.5, -.9, zz + FL / 3, .22, FLAG_); D.stairs((.9, -1.5, zz + FL / 3), (-.9, -1.5, zz + 2 * FL / 3), 1.65, STONE, 6); D.slab(-2.5, -.9, -2.5, -.9, zz + 2 * FL / 3, .22, FLAG_); D.stairs((-1.5, -.9, zz + 2 * FL / 3), (-1.5, .9, zz + FL), 1.65, STONE, 6)
    D.box((0, 0, ZC + (n * FL + .0) / 2 - .13), (1.38, 1.38, n * FL - .28), BRICK); th = .3
    for x, yy, lx, ly in ((-2.45, 0, th, 5.2), (2.45, 0, th, 5.2), (0, -2.45, 5.2, th)): [D.box((x, yy, ZC + (j + .5) * .7), (lx + .012 * (j % 2), ly - .012 * (j % 2), .7), np.array(BRICK) * r.uniform(.82, 1.15), jit=.015) for j in range(int(n * FL / .7 + .5)) if ZC + (j + 1) * .7 < -.3]
    for j in range(int(n * FL / .7 + .5)):   # towards the cellar: closed over the first vault's height, below that the way in
        zz = ZC + (j + .5) * .7
        if zz + .35 < -.3 and zz > ZC + 4.8: D.box((0, 2.45, zz + .02), (5.2, th + .012 * (j % 2), .7), BRICK, jit=.14)   # (lower down the first vault's arch closes it)
    zt = ZC + 4.6; [R_(D, a, min(a + 1.4, lo_ - .8), BRICK if j % 2 else STONE) for j, a in enumerate(np.arange(zt, lo_ - .85, 1.4))]
    # the hill: two plumb holes, the tower's square and the well's round, cut out of its triangles
    s.update(zc=ZC, well=[*w.tolist(), gz], front=[0., float(y - 1.2), float(z(0, y - 1.2))], gate=[0., G0 - 3, float(z(0, G0 - 3))]); return z
for k, s in enumerate(SITES): s["z"] = estate(k, s); print(k, s["hill"], "cellar floor", s["zc"], "well", [round(q, 1) for q in s["well"]], "front", [round(q, 1) for q in s["front"]])
HILLS = []
for hill in dict.fromkeys(s["hill"] for s in SITES):
    r = ROW[hill]; q = HM[r["asset_key"]]["secs"][0]; sc_ = np.array([r["ScaleX"], r["ScaleY"], r["ScaleZ"]]); lv, nn, uv = [np.array(q[a], float) for a in ("v", "n", "uv")]; t = np.array(q["t"]).reshape(-1, 3); assert (sc_ > 0).all() and r["Pitch"] == 0 and r["Roll"] == 0; wv = xf(r, lv); lv = lv * sc_ / 100; nn = nn / sc_; nn /= np.linalg.norm(nn, axis=1)[:, None]; V = [list(lv), list(nn), list(uv)]; cur = t; holes = []
    for s in SITES:
        if s["hill"] == hill:
            for P in ([(-2.42, -2.42), (2.42, -2.42), (2.42, 2.42), (-2.42, 2.42)], [(s["well"][0] + 1.42 * np.cos(a), s["well"][1] + 1.42 * np.sin(a)) for a in np.arange(0, 6.28, .2618)]): holes.append((Polygon([(rot(s["yaw"]) @ np.array([*p, 0]) + s["p"])[:2] for p in P]), s["p"][2]))
    W3 = list(wv)
    for hole, zp in holes:
        keep, new, got = [], [], 0.; x0, y0, x1, y1 = hole.bounds
        for tri in cur:
            p = np.array([W3[i] for i in tri])
            if p[:, 0].min() > x1 or p[:, 0].max() < x0 or p[:, 1].min() > y1 or p[:, 1].max() < y0: keep.append(tri); continue
            P = Polygon(p[:, :2]); a = P.intersection(hole).area if P.area > 1e-9 else 0
            c = np.array(hole.centroid.coords[0]); zz = np.linalg.solve(np.c_[p[:, :2], np.ones(3)], p[:, 2]) @ [*c, 1] if P.area > 1e-9 else -1e9
            if a < 1e-6 or abs(zz - zp) > 25: keep.append(tri); continue
            got += a; M = np.linalg.inv(np.r_[p[:, :2].T, np.ones((1, 3))]); up = np.cross(p[1] - p[0], p[2] - p[0])[2] > 0
            for q3 in sh.constrained_delaunay_triangles(P.difference(hole)).geoms:
                e = np.array(q3.exterior.coords)[:3]; b = (M @ np.c_[e, np.ones(3)].T).T; i0 = len(W3); W3 += list(b @ p); [V[j].extend(b @ np.array([V[j][i] for i in tri])) for j in range(3)]; d = (e[1] - e[0])[0] * (e[2] - e[0])[1] - (e[1] - e[0])[1] * (e[2] - e[0])[0] > 0; new.append((i0, i0 + 1, i0 + 2) if d == up else (i0, i0 + 2, i0 + 1))
        assert abs(got - hole.area) < 1e-3 * hole.area, (hill, "hole", got, hole.area); cur = np.array(keep + new)
    v, m, u = [np.array(q) for q in V]; f = v[cur]; g = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); same = (np.einsum("ij,ij->i", g, m[cur].mean(1)) > 0).mean(); cur = cur if same > .5 else cur[:, ::-1]; i, j = np.unique(cur, return_inverse=True); name = f"SM_EX_Estate_Hill{len(HILLS)}"; HILLS.append((r, name, dict(v=v[i], t=j.reshape(-1, 3), n=m[i], uv=u[i], slots=np.array(["Hill"])))); print(hill, len(t), "->", len(cur), "triangles,", len(holes), "holes")
print("wall joints looked through:", sum(seams(S, n) for n, S in SC.items()), "rays, all closed")
def whole(S): return np.concatenate(S.v), np.concatenate(S.t), np.concatenate(S.c), np.concatenate(S.k)
M = {n: whole(SC[n]) for n in SC}; print({n: len(M[n][1]) for n in M})
if __name__ == "__main__":
    if "check" in sys.argv: import estate_check; estate_check.run(M, SITES); sys.exit()
    [os.remove(p) for p in glob.glob(W + "/out_*.npz")]; names = list(SC)
    for n in names:
        v, t, c, k = M[n]; main, col = META[n]; slots = ([main] if (k != 1).any() else []) + (["Glow"] if (k == 1).any() else []); u, i = np.unique(t, return_inverse=True); np.savez_compressed(f"{W}/out_SM_EX_Estate_{n}.npz", v=v[u], t=i.reshape(-1, 3), c=c, slots=np.array(slots), slot=np.where(k == 1, len(slots) - 1, 0))
    [np.savez_compressed(f"{W}/out_{n}.npz", **d) for _, n, d in HILLS]; json.dump(sorted("SM_EX_Estate_" + n for n in names if not META[n][1]), open(W + "/nocol.json", "w"))
    OFF = np.array([-5120.03, 1231.48, -221.80]); num = lambda q: (lambda s: s + ("f" if "." in s else ".f"))(("%.2f" % q).rstrip("0").rstrip(".")); f = lambda *v: ", ".join(num(q) for q in v); rr = np.random.default_rng(12); g = lambda n: f'L"/Game/DC/Explore/Estate/{n}.{n}"'; path = [g("SM_EX_Estate_" + n) for n in names] + [g(h[1]) for h in HILLS]; hill = {h[0]["actor_label"]: i for i, h in enumerate(HILLS)}; rows = []
    for k, s in enumerate(SITES): P = (np.array(s["p"]) + OFF) * 100; a = rr.uniform(0, 6.28); rows.append('{"estate%d", %.0f, %.0f, %.0f, %d, %d, %d, %d, 0, 0, 0, 6, {0, 0, 0, 0, 0, 0}, 0, %.0f, %.0f}' % (k + 1, *P, s["yaw"], hill[s["hill"]], 2 * k, 2 * k + 2, P[0] + 12000 * np.cos(a), P[1] + 12000 * np.sin(a)))
    inc = ["// GENERATED by dc_work/explore/estate/estate.py -- edit that, not this", "#pragma once", "namespace estate {", "enum Mesh { %s };" % ", ".join("m" + n for n in names), "static const wchar_t* kMesh[] = {%s};" % ", ".join(path), "static const SPiece kPiece[] = {%s};" % ", ".join("{%d, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 1.f, 1.f, 1.f, 0}" % names.index(n + str(k)) for k in range(4) for n in ("Ruin", "Shaft")),
           "static const SHill kHill[] = {%s};" % ", ".join('{"%s", %d, %.1f, %.1f, %.1f, %.3f}' % (h[0]["asset_key"], len(names) + i, *((np.array([h[0]["X"], h[0]["Y"], h[0]["Z"]]) + OFF * 100)), h[0]["Yaw"]) for i, h in enumerate(HILLS)), "static const SSite kSite0[] = {%s};   // hill = index into kHill" % ", ".join(rows),
           "struct More { float zc; int well; float mouth[3], front[3], gate[3]; };   // the cellar's floor; the well's vault; the well's rim, the foot of the front steps, outside the garden gate (local cm)", "static const More kMore[] = {%s};" % ", ".join("{%s, %d, {%s}, {%s}, {%s}}" % (num(s["zc"] * 100), WELL[k][0] + NX * WELL[k][1], *(f(*(np.array(s[a]) * 100)) for a in ("well", "front", "gate"))) for k, s in enumerate(SITES)), "}"]
    open(REPO + "/mt_loader/plugins/explore_estate.inc", "w").write("\n".join(inc) + "\n"); print(len(names) + len(HILLS), "meshes")
