"""parts.py (27 Dec 2026): the pieces every mine shares, each one mesh with its own origin (metres, z up, floor at z 0). Closed solids made by
kit.Scene, colours in the vertices, k 1 = glows. A mine is these pieces placed, so ten mines cost little more than one.   PARTS[name] -> Scene"""
import numpy as np
from kit import Scene, rot
WOOD, WOLD, IRON, RUST, RUB, STRAW = (.62, .42, .23), (.44, .32, .21), (.42, .36, .33), (.45, .30, .22), (.52, .42, .33), (.66, .58, .38)
ORES = dict(gold=(.95, .72, .20), iron=(.55, .22, .14), copper=(.20, .58, .46), coal=(.10, .10, .11), sulphur=(.86, .82, .22), amethyst=(.56, .30, .78))
PARTS, FLAGS = {}, {}   # FLAGS: 3 = no collision (small things, and what hangs overhead)
def part(name, seed=1, flag=0):
    def w(f): S = Scene(seed); f(S); PARTS[name] = S; FLAGS[name] = flag; return f
    return w
def timber(S, col, broken=False):   # one set for a passage of half width 1.3, 2.7 high; scaled in y and z to others
    w, h = 1.16, 2.18
    S.beam((0, w, -.1), (.02, w - .1, h), .24, col)
    if broken: S.beam((0, -w, -.1), (.05, -w + .08, h * .55), .24, col); S.beam((.1, w + .1, h + .1), (.25, -w - .1, h * .92), .26, col)   # (28 Dec 2026: it hung at 1.4 m and shut the passage)
    else: S.beam((0, -w, -.1), (-.02, -w + .1, h), .24, col); S.beam((0, w + .24, h + .13), (0, -w - .24, h + .1), .27, col)
    if not broken: [S.beam((-.2, y, h + .285), (2.35, y, h + .30), .28, col, .05) for y in (-.62, .02, .6)]
part("Set", 2)(lambda S: timber(S, WOOD)); part("SetOld", 3)(lambda S: timber(S, WOLD)); part("SetBroken", 4)(lambda S: timber(S, WOLD, True))
@part("Rail", 5)
def _(S):
    for y in (-.38, .38): S.beam((0, y, .13), (2.4, y, .13), .07, IRON, .1)
    for x in (.3, 1.1, 1.9): S.beam((x, -.62, .04), (x + .02, .62, .04), .2, WOOD, .09)
@part("Cart", 6)
def _(S):
    for x, y, sx, sy in ((0, .46, 1.5, .06), (0, -.46, 1.5, .06), (.77, 0, .06, .97), (-.77, 0, .06, .97)): S.box((x, y, .82 + .006 * (y == 0)), (sx, sy, .7), RUST)
    S.box((0, 0, .46), (1.46, .84, .08), IRON); [S.tube([(x, y - .05, .24), (x, y + .05, .24)], .22, IRON, 10) for x in (-.45, .45) for y in (-.4, .4)]
def _cart(S):
    T = PARTS["Cart"]
    for v, t, c, k in zip(T.v, T.t, T.c, T.k): S.add(v, t - t.min(), c, 0, int(k[0]))
S = Scene(7); _cart(S); [S.rock((S.rng.uniform(-.5, .5), S.rng.uniform(-.26, .26), 1.02), .25, RUB, 10) for _ in range(9)]; PARTS["CartOre"] = S; FLAGS["CartOre"] = 0
@part("Crate", 8)
def _(S): S.box((0, 0, .35), (.7, .7, .7), WOOD); [S.box((0, y, z), (.74, .06, .09), WOLD) for y in (-.35, .35) for z in (.09, .61)]; [S.box((x, 0, z), (.06, .63, .09), WOLD) for x in (-.35, .35) for z in (.10, .60)]
@part("CrateOpen", 9)
def _(S): S.box((0, 0, .04), (.8, .6, .08), WOOD); [S.box((0, y, .3), (.8, .05, .44), WOOD) for y in (-.28, .28)]; [S.box((x, 0, .3), (.05, .505, .42), WOLD) for x in (-.37, .37)]; S.beam((.55, -.4, .06), (.75, .45, .5), .6, WOOD, .05); S.heap((0, 0, .1), .24, .14, .1, STRAW, 9, (.08, .13))
@part("Barrel", 10)
def _(S): S.tube([(0, 0, 0), (0, 0, .45), (0, 0, .9)], [.27, .34, .27], WOOD, 12); [S.tube([(0, 0, z), (0, 0, z + .05)], .345, IRON, 12) for z in (.2, .65)]
@part("Lantern", 11, 3)
def _(S): S.tube([(0, 0, -.16), (0, 0, .12)], .085, (1, .78, .42), 8, k=1); S.tube([(0, 0, .13), (0, 0, .21)], [.12, .04], IRON, 8); S.tube([(0, 0, -.21), (0, 0, -.17)], .1, IRON, 8); S.beam((0, 0, .2), (0, 0, .55), .02, IRON)
part("LanternDead", 12, 3)(lambda S: (S.tube([(0, 0, -.16), (0, 0, .12)], .085, (.30, .27, .20), 8), S.tube([(0, 0, .13), (0, 0, .21)], [.12, .04], RUST, 8), S.beam((0, 0, .2), (0, 0, .55), .02, IRON)))
part("Heap", 13)(lambda S: S.heap((0, 0, -.2), 2.0, 2.0, 2.6, RUB, 46, (.35, .9)))
part("HeapLow", 14)(lambda S: S.heap((0, 0, -.1), 1.2, .9, .7, RUB, 18, (.2, .5)))
part("Boulder", 15)(lambda S: S.rock((0, 0, .35), .8, RUB, 22, .8))
part("Fallen", 16)(lambda S: [S.beam((-1.4 + i * .5, -.7 + i * .35, .05), (.6 + i * .3, .3 + i * .2, 1.9 - i * .35), .24, WOLD) for i in range(4)])
@part("Bunk", 17)
def _(S):
    for z in (.4, 1.35): S.box((0, 0, z), (1.95, .8, .1), WOLD); S.box((-.05, 0, z + .115), (1.75, .7, .12), STRAW); S.box((.8, 0, z + .17), (.28, .5, .22), (.55, .52, .46))
    [S.beam((x, y, 0), (x, y, 1.9), .09, WOOD) for x in (-1.03, 1.03) for y in (-.42, .42)]
@part("Table", 18)
def _(S): S.box((0, 0, .8), (1.7, .9, .08), WOOD); [S.beam((x, y, 0), (x, y, .755), .1, WOLD) for x in (-.72, .72) for y in (-.34, .34)]; S.tube([(.3, .1, .845), (.3, .1, .95)], .05, RUST, 8); S.box((-.35, -.1, .86), (.34, .26, .03), (.8, .76, .62), rot(20))
part("Stool", 19)(lambda S: (S.tube([(0, 0, .4), (0, 0, .47)], .2, WOOD, 10), [S.beam((np.cos(a) * .17, np.sin(a) * .17, 0), (np.cos(a) * .1, np.sin(a) * .1, .4), .05, WOLD) for a in (0, 2.1, 4.2)]))
@part("Shelf", 20)
def _(S):
    [S.box((0, 0, z), (1.6, .42, .05), WOOD) for z in (.35, .95, 1.55)]; [S.beam((x, y, 0), (x, y, 1.95), .07, WOLD) for x in (-.84, .84) for y in (-.18, .18)]
    for z in (.375, .975, 1.575):
        for x in S.rng.uniform(-.65, .65, 4): S.tube([(x, 0, z), (x, 0, z + S.rng.uniform(.12, .3))], S.rng.uniform(.05, .1), [(.3, .42, .34), RUST, (.62, .60, .52)][S.rng.integers(3)], 8)
@part("Tools", 21, 3)
def _(S): S.beam((0, 0, .02), (.12, .05, 1.0), .045, WOOD); S.tube([(-.22, 0, .86), (.12, .05, .98), (.42, .1, .84)], [.01, .035, .01], IRON, 6); S.beam((.6, 0, .25), (.68, .06, 1.2), .045, WOOD); S.box((.58, 0, .14), (.24, .04, .3), IRON)
@part("Ladder", 22)
def _(S): [S.beam((0, y, 0), (0, y, 3), .08, WOOD) for y in (-.28, .28)]; [S.beam((0, -.26, z), (0, .26, z), .055, WOLD) for z in np.arange(.25, 2.95, .36)]
@part("Trestle", 23)     # a platform 1.8 x 1.8, its top at z 0, legs to 7.6 m under it
def _(S): [S.box((x, 0, -.06), (.34, 1.8 + .1 * (i % 2), .12), WOOD) for i, x in enumerate(np.arange(-.72, .73, .36))]; [S.beam((x * .62, y * .72, -.125), (x * 1.0, y * 1.12, -7.6), .24, WOLD) for x in (-1, 1) for y in (-1, 1)]; [S.beam((-.8, y, -6.2), (.8, y, -2.6), .13, WOOD) for y in (-.92, .92)]
@part("Winder", 25)      # the wheel and beams over a shaft of radius 2.3
def _(S): [S.beam((-3.0, y, 2.5), (3.0, y, 2.5), .32, WOOD) for y in (-.85, .85)]; S.tube([(0, -.1, 2.95), (0, .1, 2.95)], .78, IRON, 18); S.beam((0, -.95, 2.95), (0, .95, 2.95), .12, IRON); S.tube([(.74, 0, 2.9), (.72, 0, -5.5)], .03, IRON, 6)
@part("Cage", 26)
def _(S): S.box((0, 0, 0), (1.6, 1.6, .1), WOLD); S.box((0, 0, 2.1), (1.6, 1.6, .08), RUST); [S.beam((a, b, .05), (a, b, 2.06), .08, RUST) for a in (-.74, .74) for b in (-.74, .74)]
@part("Safe", 27)
def _(S): S.box((0, 0, .5), (.7, .75, 1.0), (.22, .27, .24)); S.box((.37, 0, .5), (.06, .62, .86), (.28, .34, .30)); S.tube([(.4, .12, .55), (.46, .12, .55)], .1, (.75, .62, .28), 12)
@part("Pump", 28)
def _(S): S.tube([(0, 0, 0), (0, 0, 1.3)], .26, (.30, .40, .34), 12); S.tube([(0, 0, 1.3), (0, 0, 1.5)], [.32, .1], RUST, 12); S.tube([(.35, -.06, .95), (.35, .06, .95)], .5, RUST, 16); S.beam((0, 0, 1.45), (-.9, 0, 1.75), .07, IRON); S.tube([(-.2, 0, .3), (-1.4, .1, .3), (-1.5, .1, -.2)], .09, RUST, 8)
@part("Mushrooms", 29, 3)
def _(S):
    for _ in range(11): a, r, h = S.rng.uniform(0, 6.3), S.rng.uniform(.05, .75), S.rng.uniform(.12, .5); p = np.array([r * np.cos(a), r * np.sin(a), 0]); S.tube([p, p + [.02, 0, h]], .03, (.75, .85, .80), 6); S.tube([p + [.02, 0, h - .03], p + [.02, 0, h + .02], p + [.02, 0, h + .1]], [.12, .13, .03], (.30, .95, .78), 9, k=1)
@part("Skeleton", 30, 3)
def _(S):
    B = (.86, .82, .70); S.tube([(.1, 0, .12), (.02, 0, .45), (.05, 0, .72)], [.09, .05, .04], B, 7); S.rock((.12, 0, .88), .13, B, 18); [S.tube([(.02, y * .5, z), (.17, y, z - .02), (.24, y * .25, z - .04)], .018, B, 5) for z in (.42, .51, .60) for y in (-.16, .16)]
    [S.tube([(.12, y, .1), (.55, y * 1.6, .3), (.95, y * 1.8, .05)], .035, B, 6) for y in (-.1, .1)]; [S.tube([(.05, y, .66), (.18, y * 1.8, .4), (.42, y * 1.2, .22)], .025, B, 6) for y in (-.17, .17)]; S.tube([(.12, 0, .96), (.12, 0, 1.06)], [.17, .1], (.8, .62, .15), 10)
part("Rope", 31, 3)(lambda S: [S.tube([(np.cos(a) * r, np.sin(a) * r, .04 + .07 * i) for a in np.linspace(0, 6.2, 14)], .033, (.72, .62, .42), 6) for i, r in enumerate((.3, .27, .31))])
part("Stalactite", 32, 3)(lambda S: [S.tube([(x, y, .3), (x, y, -l * .5), (x, y, -l)], [r, r * .55, .02], RUB, 8) for x, y, l, r in ((0, 0, 1.4, .2), (.4, .2, .8, .13), (-.3, .35, 1.0, .15), (.1, -.4, .6, .1))])
part("Chest", 33)(lambda S: (S.box((0, 0, .2), (.735, .46, .4), WOLD), S.tube([(-.375, 0, .41), (.375, 0, .41)], .225, WOOD, 12), [S.box((x, 0, .21), (.06, .50, .44), IRON) for x in (-.25, .25)]))
part("Grate", 34)(lambda S: ([S.beam((0, y, 0), (0, y, 2.4), .06, RUST) for y in np.arange(-1.2, -.1, .22)], S.beam((0, -1.35, 1.2), (0, -.05, 1.25), .08, RUST)))
# closes a passage of half width 1.3, 2.7 high, for good (pool.py's variants); scaled like the sets
part("Cavein", 35)(lambda S: [S.rock((S.rng.uniform(-.5, .5), y + S.rng.uniform(-.1, .1), z), S.rng.uniform(.62, .8), RUB, 16) for y in np.arange(-1.35, 1.4, .54) for z in np.arange(.1, 3.0, .56)])
part("Boarded", 36)(lambda S: ([S.beam((x, y, -.15), (x, y, 2.9), .2, WOLD) for x, y in ((0, -.95), (0, .05), (0, 1.0))], [S.beam((.16 + .012 * (i % 3), -1.62, z), (.17 + .012 * (i % 3), 1.62, z + S.rng.uniform(-.03, .03)), .255, WOOD, .06) for i, z in enumerate(np.arange(.12, 2.95, .262))]))
part("Beam", 37)(lambda S: (S.beam((0, -1.9, 0), (0, 1.9, 0), .3, WOOD), S.tube([(-.16, 0, 0), (.16, 0, 0)], .22, IRON, 10)))   # over a shaft or a gap: something to hook into
# a ledge to climb by (28 Dec 2026: hooks reach 2 m, so nothing may need a longer throw): 1.5 m wide, its top at z 0, reaching 1.35 m in from the wall at x 0
part("Stage", 38)(lambda S: ([S.box((-.47, y, -.045), (1.76 + .05 * (i % 2), .285, .09), WOOD, jit=.1) for i, y in enumerate(np.arange(-.6, .61, .3))], [S.beam((-1.12, y, -.17), (.45, y, -.17), .15, WOLD) for y in (-.5, .5)], [S.beam((-.65, y, -.25), (.15, y, -.68), .12, WOLD) for y in (-.5, .5)]))
for n, c in ORES.items():
    def _ore(S, c=c, n=n):
        for _ in range(9):
            a, l = S.rng.uniform(0, 6.28), S.rng.uniform(.25, .8); d = np.array([np.cos(a) * S.rng.uniform(.1, .8), np.sin(a) * S.rng.uniform(.1, .8), 1.]); d /= np.linalg.norm(d); b = np.array([np.cos(a), np.sin(a), 0]) * S.rng.uniform(0, .5) - [0, 0, .1]; S.tube([b, b + d * l * .75, b + d * l], [l * .16, l * .14, .01], c, 6, k=1 if n == "amethyst" and S.rng.uniform() < .4 else 0)
    part("Ore_" + n, 40 + len(n), 3)(_ore)
def closed(S):
    """every edge of every solid is used exactly twice"""
    for t in S.t:
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); n = np.unique(e, axis=0, return_counts=True)[1]
        if (n % 2).any(): return False
    return True
def coplanar(V, T, tol=.003, area=.01):
    """pairs of same-facing triangles in one plane that overlap (z-fighting), as a list of centres"""
    from shapely.geometry import Polygon
    P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(n, axis=1); ok = np.where(A > 2 * area)[0]; n = n[ok] / A[ok][:, None]; P = P[ok]; d = np.einsum("ij,ij->i", n, P[:, 0]); bad = []
    key = {}
    for i, k in enumerate(map(tuple, np.concatenate([np.round(n * 200), np.round(d[:, None] / tol)], 1).astype(int))): key.setdefault(k, []).append(i)
    for I in key.values():
        if len(I) < 2: continue
        ax = np.argsort(np.abs(n[I[0]]))[:2]; Q = [Polygon(P[i][:, ax]) for i in I]
        for a in range(len(I)):
            for b in range(a):
                if Q[a].bounds[0] < Q[b].bounds[2] and Q[b].bounds[0] < Q[a].bounds[2] and Q[a].bounds[1] < Q[b].bounds[3] and Q[b].bounds[1] < Q[a].bounds[3] and Q[a].buffer(-.004).intersects(Q[b].buffer(-.004)): bad.append(P[I[a]].mean(0).round(2).tolist())
    return bad
if __name__ == "__main__":
    tot = 0
    for n, S in PARTS.items():
        V, T = np.concatenate(S.v), np.concatenate(S.t); tot += len(T); assert closed(S), n; b = coplanar(V, T); print(n, len(T), "tris", "COPLANAR %s" % b[:3] if b else "")
    print(len(PARTS), "pieces", tot, "triangles")
