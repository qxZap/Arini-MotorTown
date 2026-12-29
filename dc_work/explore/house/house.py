"""house.py (27 Dec 2026): the haunted house for the game. Metres; x right, y back, front door at y-, z 0 = the clearing's ground at its middle.
-> work/out_<mesh>.npz (export.py -> FBX), mt_loader/plugins/explore_house.inc. Checks: a player's body can walk from the garden into every
room for each of the three blocked doors, reaches every hiding place, and none of the loose props is in the way.   python house.py"""
import os, sys, json, glob; import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/../sites2", H + "/../sites"]; REPO = os.path.abspath(H + "/../../.."); W = H + "/work"
from kit2 import Scene2, rot, noise, seams
C, F0, F1, AT, RIDGE = .10, 3.0, 6.4, 9.8, 15.0; HX, HY, HW = 8.0, 5.5, 2.3; STX, CSX = 1.53, -1.53   # half length, half depth, half hall; the main stairs' and the cellar / attic stairs' x
SIDE, TRIM, WOOD, DARK, PAPER, STONE, EARTH, GOLD, PALE = (.31, .28, .23), (.44, .41, .35), (.30, .20, .13), (.16, .11, .08), (.36, .30, .26), (.30, .29, .28), (.17, .15, .09), (1, .78, .22), (.80, .82, .80)
IRON, RUST, BRASS, CLOTH, GREEN, WHITE = (.16, .16, .17), (.35, .2, .13), (.62, .47, .20), (.34, .10, .10), (.16, .24, .20), (.62, .62, .58)
SC, FLAG = {}, {}; rng = np.random.default_rng(13)   # meshes; FLAG: slots' main name, collision
def sc(n, main="Kit", col=True): SC[n] = Scene2(len(SC) + 3); FLAG[n] = (main, col); return SC[n]
X, I0, IG, IU, IA = sc("Outside", "Ext"), sc("Cellar"), sc("Ground"), sc("Upper"), sc("Attic")
at = lambda S: (lambda p, size, col, yaw=0, pit=0, rol=0, **k: S.box(np.array(p, float), size, col, rot(yaw, pit, rol), **k))
bx, b0, bg, bu, ba = map(at, (X, I0, IG, IU, IA))
# ---- the bank, the cellar walls, the outside ----
def bank():
    a, b, o = HX + .32, HY + .32, 6.0   # four sloping sides that share their corner lines; the front one leaves the steps free
    q = lambda x, y, z: (x, y, z); T, B = F0 - .35, -2.6
    def side(p): X.hull(np.array(p), EARTH, k=5)
    side([q(-a, b, T), q(a, b, T), q(-a, b, B), q(a, b, B), q(-a - o, b + o, -.9), q(a + o, b + o, -.9), q(-a - o, b + o, B), q(a + o, b + o, B)])
    for s in (-1, 1):
        side([q(s * a, -b, T), q(s * a, b, T), q(s * a, -b, B), q(s * a, b, B), q(s * (a + o), -b - o, -.9), q(s * (a + o), b + o, -.9), q(s * (a + o), -b - o, B), q(s * (a + o), b + o, B)])
        side([q(s * 1.6, -b, T), q(s * a, -b, T), q(s * 1.6, -b, B), q(s * a, -b, B), q(s * 1.6, -b - o, -.9), q(s * (a + o), -b - o, -.9), q(s * 1.6, -b - o, B), q(s * (a + o), -b - o, B)])
bank(); X.box((0, -HY - .32 - .15, 1.0), (3.4, .3, 3.0), STONE)
for a, b in (((-HX, -HY), (HX, -HY)), ((HX, HY), (-HX, HY)), ((-HX, HY), (-HX, -HY)), ((HX, -HY), (HX, HY))): I0.wall(a, b, -.6, F0 - .21, .4, STONE, panel=.9)
def outer(S, a, b, z0, z1, holes, glass=True, lit=()):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); o = np.array([d[1], -d[0]]); yaw = np.degrees(np.arctan2(d[1], d[0])); X.wall(a + o * .09 - d * .16, b + o * .09 + d * .16, z0 - (.2 if z0 == F0 else 0), z1, .12, SIDE, [(h[0] + .16, *h[1:]) for h in holes], panel=.45, jit=.12, relief=.12); S.wall(a - o * .07, b - o * .07, z0, z1 - .21, .10, PAPER, holes, panel=.6)
    for i, (m, w, h0, h1) in enumerate(holes):
        if h0 < z0 + .3: continue
        p = a + d * m
        for u, v, su, sv in ((0, h0, w + .3, .12), (0, h1, w + .3, .14), (-w / 2, (h0 + h1) / 2, .1, h1 - h0 - .14), (w / 2, (h0 + h1) / 2, .1, h1 - h0 - .14), (0, (h0 + h1) / 2, .05, h1 - h0 - .14)): bx((*(p + d * u + o * .19), v), (su, .10, sv), TRIM, yaw)
        for u in (-1, 1): bx((*(p + d * u * (w / 4 + .012) + o * .186), (h0 + h1) / 2), (w / 2 - .08, .055, .05), TRIM, yaw); S.box((*(p + d * u * (w / 2 + .05) - o * .15), (h0 + h1) / 2), (.1, .06, h1 - h0 + .1), DARK, rot(yaw))
        S.box((*(p - o * .16), h1 + .1), (w + .3, .07, .12), DARK, rot(yaw)); S.box((*(p - o * .17), h0 - .05), (w + .3, .12, .06), DARK, rot(yaw))
        if (i, z0) not in lit: X.box((*(p + o * .10), (h0 + h1) / 2), (w + .02, .03, h1 - h0 + .02), (.02, .025, .03), rot(yaw), k=3, jit=0)   # the panes: old, black, nothing to see through
        if rng.uniform() < .3: bx((*(p + o * .28), rng.uniform(h0 + .4, h1 - .4)), (w + .5, .05, .2), WOOD, yaw, 0, 0)
win = lambda m, z: (m, 1.05, z + .85, z + 2.35); LITWIN = (-HX + 2.6, F1)   # someone's light, upstairs left
for z, S in ((F0, IG), (F1, IU)):
    outer(S, (-HX, -HY), (HX, -HY), z, z + 3.4, [win(2.6, z), win(2 * HX - 2.6, z), (HX, 1.5, z + .02, z + 2.40) if z == F0 else win(HX, z)], lit={(0, F1)}); outer(S, (HX, HY), (-HX, HY), z, z + 3.4, [win(2.6, z), win(2 * HX - 2.6, z)]); outer(S, (HX, -HY), (HX, HY), z, z + 3.4, [win(2.8, z), win(8.4, z)]); outer(S, (-HX, HY), (-HX, -HY), z, z + 3.4, [win(2.8, z), win(8.4, z)])
    for s in (-1, 1): S.wall((s * HW, -HY + .13), (s * HW, HY - .13), z, z + 3.19, .14, PAPER, [(HY - 3.13, 1.45, z + .02, z + 2.35)] + ([(HY + 4.42, 1.45, z + .02, z + 2.35)] if z == F0 and s > 0 else []), panel=.6); S.wall((s * (HW + .08), .15), (s * (HX - .13), .15), z, z + 3.19, .14, PAPER, [(5.1 - HW - .08, 1.45, z + .02, z + 2.35)], panel=.6)
    for s in (-1, 1):   # door frames, a dark dado
        for x, y, along in ((s * HW, -3.0, 0), (s * 5.1, .15, 1)) + (((HW, 4.55, 0),) if z == F0 and s > 0 else ()):
            for u in (-.755, .755): S.box((x + (u if along else 0), y + (0 if along else u), z + 1.185), (.08, .22, 2.36) if along else (.22, .08, 2.36), DARK)
            S.box((x, y, z + 2.42), (1.75, .23, .12) if along else (.23, 1.75, .12), DARK)
# ---- floors and stairs ----
I0.slab(-HX + .2, HX - .2, -HY + .2, HY - .2, C, .3, STONE, plank=1.4)
for s in (-1, 1): I0.wall((s * HW, -HY + .2), (s * HW, HY - .2), C, F0 - .21, .2, STONE, [(HY - 3.2, 1.5, C + .02, C + 2.35)], panel=.8)
IG.slab(-HX + .1, HX - .1, -HY + .1, HY - .1, F0, .2, WOOD, hole=(CSX - .72, CSX + .72, .4, 4.3), plank=.35); IU.slab(-HX + .1, HX - .1, -HY + .1, HY - .1, F1, .2, WOOD, hole=(STX - .72, STX + .72, -.4, 3.6), plank=.35); IA.slab(-HX + .1, HX - .1, -HY + .1, HY - .1, AT, .2, WOOD, hole=(CSX - .72, CSX + .72, -1.0, 3.2), plank=.35)
IG.stairs((STX, -1.3, F0), (STX, 3.6, F1), 1.4, WOOD, 17); IU.stairs((CSX, 3.9, F1), (CSX, -1.0, AT), 1.4, WOOD, 17); I0.stairs((CSX, 4.3, C), (CSX, .4, F0), 1.4, WOOD, 15)
def rail(S, a, b, h=.95, n=10): a, b = np.array(a, float), np.array(b, float); [S.beam(a + (b - a) * i / n, a + (b - a) * i / n + [0, 0, h], .05, DARK) for i in range(n + 1)]; S.beam(a + [0, 0, h], b + [0, 0, h], .08, DARK)
rail(IG, (STX - .77, -1.2, F0 + .1), (STX - .77, 3.5, F1 - .05), n=14); rail(IU, (STX - .79, -.4, F1), (STX - .79, 3.5, F1)); rail(IU, (STX - .72, -.48, F1), (STX + .72, -.48, F1), n=3); rail(IG, (CSX + .79, .5, F0), (CSX + .79, 4.35, F0)); rail(IG, (CSX - .65, 4.38, F0), (CSX + .72, 4.38, F0), n=3); rail(IA, (CSX + .79, -.9, AT), (CSX + .79, 3.2, AT)); rail(IA, (CSX - .79, -.9, AT), (CSX - .79, 3.2, AT)); rail(IA, (CSX - .72, 3.28, AT), (CSX + .72, 3.28, AT), n=3)
# ---- roof: shingles outside, tight boards under them, rafters, gables, chimney, porch, steps ----
for s in (-1, 1):
    n = 14; e, r = np.array([s * (HY + .9), AT - .45]), np.array([0, RIDGE]); ang = np.degrees(np.arctan2(r[1] - e[1], abs(e[0]))) * s; nrm = np.array([s * np.sin(np.radians(abs(ang))), np.cos(np.radians(ang))])
    for i in range(n):
        m = e + (r - e) * (i + .5) / n
        for x in np.arange(-HX - .5, HX + .49, 1.0):
            if rng.uniform() < .05: continue
            X.box((x + .5, m[0], m[1] + .03 * (i % 2)), (.98, np.linalg.norm(r - e) / n * 1.12, .09), (.12, .12, .14), rot(0, 0, -ang + s * 3), jit=.25)
    m = (e + r) / 2 - nrm * .13; X.box((0, *m), (2 * HX + .7, np.linalg.norm(r - e), .06), (.10, .09, .09), rot(0, 0, -ang)); IA.box((0, *(m - nrm * .07)), (2 * HX - .1, np.linalg.norm(r - e) - .9, .06), WOOD, rot(0, 0, -ang))
    for x in np.arange(-HX + .4, HX, 1.8): IA.beam((x, s * (HY - .25), AT + .1), (x, s * .1, RIDGE - .55), .14, DARK, .18)
for s in (-1, 1): X.hull(np.array([(s * HX + o * s, y, z) for o in (.0, .16) for y, z in ((-HY - .15, AT - .1), (HY + .15, AT - .1), (0, RIDGE - .22))]), SIDE); IA.hull(np.array([(s * HX - o * s, y, z) for o in (.02, .1) for y, z in ((-HY + .1, AT), (HY - .1, AT), (0, RIDGE - .5))]), WOOD)
IA.beam((-HX + .12, 0, RIDGE - .62), (HX - .12, 0, RIDGE - .62), .2, DARK); X.box((5.4, 1.9, 13.9), (1.1, 1.1, 5.0), STONE, rot(0, 2, 0)); IA.box((5.4, 1.9, 11.4), (1.14, 1.14, 3.2), STONE); IA.wall((4.0, -HY + .2), (4.0, HY - .2), AT, AT + 2.3, .1, WOOD, [(HY - .2, 1.5, AT, AT + 2.3)], panel=.3); IA.wall((4.0, -3.0), (4.0, 3.0), AT + 2.31, AT + 2.7, .1, WOOD, panel=.3)
X.slab(-3.4, 3.4, -8.0, -HY - .2, F0 - .05, .18, WOOD, plank=.3); [X.beam((x, -7.8, F0 - .1), (x, -7.8, F0 + 2.7), .16, TRIM) for x in (-3.2, -1.35, 1.35, 3.2)]; [X.beam((x, -7.8, -.9), (x, -7.8, F0 - .1), .2, STONE) for x in (-3.2, -1.35, 1.35, 3.2)]
X.hull(np.array([(x, y, z) for x in (-3.8, 3.8) for y, z in ((-8.4, F0 + 2.65), (-8.4, F0 + 2.8), (-HY - .16, F0 + 3.2), (-HY - .16, F0 + 3.38))]), (.13, .13, .15)); X.stairs((0, -13.4, -.45), (0, -8.0, F0 - .05), 2.2, STONE, 18); [X.hull(np.array([(s * o, y, z) for o in (1.12, 1.3) for y, z in ((-13.4, -.9), (-13.4, -.35), (-8.0, F0 + .05), (-8.0, -.9))]), STONE) for s in (-1, 1)]
for s in (-1, 1): [X.beam((s * (1.35 + i * .33), -7.85, F0 - .05), (s * (1.35 + i * .33), -7.85, F0 + .8), .05, TRIM) for i in range(1, 6)]; X.beam((s * 1.35, -7.85, F0 + .82), (s * 3.2, -7.85, F0 + .82), .07, TRIM); [X.beam((s * 3.3, y, F0 - .05), (s * 3.3, y, F0 + .8), .05, TRIM) for y in np.arange(-7.4, -5.8, .35)]; X.beam((s * 3.3, -7.8, F0 + .82), (s * 3.3, -5.7, F0 + .82), .07, TRIM)
# ---- furniture ----
def tube(S, p, h, r, col, n=12, **k): p = np.array(p, float); r = r if isinstance(r, (list, tuple)) else [r, r]; S.tube([p + [0, 0, h * i / (len(r) - 1)] for i in range(len(r))], list(r), col, n, **k)
barrel = lambda S, p: tube(S, p, .9, [.27, .34, .27], WOOD)
def table(S, x, y, z, w, d, h=.76, col=DARK): S.box((x, y, z + h), (w, d, .06), col); [S.box((x + sx * (w / 2 - .08), y + sy * (d / 2 - .08), z + h / 2 - .02), (.08, .08, h - .04), col) for sx in (-1, 1) for sy in (-1, 1)]
def chair(S, x, y, z, yaw, col=DARK):
    R = rot(yaw); f = lambda *p: np.array([x, y, z]) + R @ np.array(p, float); S.box(f(0, 0, .45), (.42, .42, .05), col, R); [S.box(f(a, b, .21), (.05, .05, .42), col, R) for a in (-.17, .17) for b in (-.17, .17)]; S.box(f(-.19, 0, .78), (.05, .42, .6), col, R)
def shelf(S, x, y, z, w, h, yaw, books=True):
    R = rot(yaw); f = lambda *p: np.array([x, y, z]) + R @ np.array(p, float); S.box(f(0, 0, h / 2), (w, .04, h), DARK, R); [S.box(f(s * (w / 2 - .025), .17, h / 2), (.05, .30, h), DARK, R) for s in (-1, 1)]
    for i in range(6):
        q = .05 + i * (h - .1) / 5; S.box(f(0, .17, q), (w - .1, .29, .04), DARK, R)
        if books and i < 5:
            u = -w / 2 + .08
            while u < w / 2 - .16:
                b = rng.uniform(.03, .07); t = rng.uniform(.18, .30)
                if rng.uniform() < .8: S.box(f(u + b / 2, .16, q + .02 + t / 2), (b, .2, t), [(.32, .1, .09), (.12, .18, .14), (.2, .16, .1), (.1, .12, .2)][rng.integers(4)], R)
                u += b + .006
def frame(S, x, y, z, nx, ny, w, h, inner=(.30, .24, .17)): yaw = np.degrees(np.arctan2(nx, -ny)); S.box((x + nx * .03, y + ny * .03, z), (w, .05, h), BRASS, rot(yaw)); S.box((x + nx * .06, y + ny * .06, z), (w - .14, .03, h - .14), inner, rot(yaw))
# hall
bg((0, -3.4, F0 + .012), (1.5, 3.4, .02), CLOTH); frame(IG, 2.22, -4.3, F0 + 1.8, -1, 0, .7, .9); frame(IG, -2.22, -.6, F0 + 1.8, 1, 0, .8, 1.0); frame(IG, -2.22, -1.8, F0 + 1.9, 1, 0, .5, .6); bg((-1.95, -4.6, F0 + 1.0), (.4, .5, 2.0), DARK); [bg((-1.9, -4.6 + o, F0 + 2.05), (.3, .05, .1), BRASS) for o in (-.15, .15)]; table(IG, -1.9, 4.9, F0, .7, .6)
# living room (x -8..-2.3, y -5.5..0)
def sofa(S, x, y, z, w, yaw, col): R = rot(yaw); f = lambda *p: np.array([x, y, z]) + R @ np.array(p, float); S.box(f(0, 0, .22), (w, .85, .36), col, R); S.box(f(0, -.36, .66), (w, .2, .56), col, R); [S.box(f(s * (w / 2 + .1), 0, .32), (.2, .9, .60), col, R) for s in (-1, 1)]; [S.box(f(s * w / 4, .06, .45), (w / 2 - .04, .66, .14), np.array(col) * 1.2, R) for s in (-1, 1)]
sofa(IG, -5.2, -4.55, F0, 2.0, 0, GREEN); sofa(IG, -3.4, -1.0, F0, .8, 150, CLOTH); bg((-5.2, -2.9, F0 + .012), (2.6, 1.9, .02), (.22, .16, .2)); table(IG, -5.2, -3.1, F0, 1.1, .6, .42)
bg((-7.55, -2.6, F0 + .6), (.55, 1.9, 1.2), STONE); bg((-7.26, -2.6, F0 + .45), (.05, .95, .7), (.02, .02, .02)); bg((-7.5, -2.6, F0 + 1.25), (.7, 2.1, .1), DARK); bg((-7.62, -2.6, F0 + 2.2), (.4, 1.4, 1.78), STONE); frame(IG, -7.42, -2.6, F0 + 2.05, 1, 0, .9, 1.1); shelf(IG, -3.55, -.02 + .06, F0, 1.2, 2.2, 180)
# dining (y .2..5.5)
table(IG, -5.2, 3.0, F0, 2.4, 1.1); [chair(IG, x, 3.0 + s * .85, F0, -90 * s + 8 * (x + 5)) for x in (-6.0, -5.2, -4.4) for s in (-1, 1)]; [tube(IG, (x, 3.0, F0 + .79), .22, [.05, .02, .02, .04], BRASS, 8) for x in (-5.6, -4.8)]
CLK = (-7.55, 4.6); [bg((CLK[0], CLK[1] + s * .33, F0 + 1.05), (.5, .06, 2.1), DARK) for s in (-1, 1)]; bg((CLK[0] - .23, CLK[1], F0 + 1.05), (.04, .6, 2.1), DARK); bg((CLK[0], CLK[1], F0 + .2), (.5, .6, .06), DARK); bg((CLK[0], CLK[1], F0 + 2.14), (.6, .84, .08), DARK); bg((CLK[0] + .16, CLK[1], F0 + 1.8), (.06, .6, .56), DARK); IG.tube([(CLK[0] + .19, CLK[1], F0 + 1.8), (CLK[0] + .22, CLK[1], F0 + 1.8)], [.22, .22], PALE, 18)   # the clock: its case stands open below the dial
# study (x 2.3..8, y -5.5..0)
table(IG, 5.6, -2.6, F0, 1.7, .85); chair(IG, 5.6, -1.75, F0, -90, CLOTH); shelf(IG, 3.2, -.02 + .06, F0, 1.4, 2.4, 180); shelf(IG, 7.0, .04, F0, 1.3, 2.4, 180); bg((5.3, -2.65, F0 + .82), (.34, .26, .04), PALE, 12); tube(IG, (6.2, -2.7, F0 + .79), .34, [.07, .03, .03, .12], BRASS)
PN = (2.40, -4.55, F0 + 1.18)   # the portrait hangs open: a niche in the wall behind it (a box on the wall, the picture swung aside)
for p, s in (((.17, 0, -.02), (.34, .7, .04)), ((.17, 0, .62), (.34, .7, .04)), ((.17, -.33, .3), (.34, .04, .6)), ((.17, .33, .3), (.34, .04, .6)), ((.015, 0, .3), (.03, .62, .6))): bg(np.array(PN) + p, s, DARK)
bg((PN[0] + .56, PN[1] + .52, PN[2] + .3), (.05, .72, .74), BRASS, -52); bg((PN[0] + .585, PN[1] + .545, PN[2] + .3), (.05, .58, .6), (.30, .24, .17), -52)
# kitchen
bg((7.35, 2.9, F0 + .45), (.9, 3.4, .9), DARK); bg((7.33, 2.9, F0 + .93), (.96, 3.5, .06), STONE); bg((4.0, 5.0, F0 + .45), (1.1, .7, .9), IRON); [IG.tube([(4.0 + o, 5.0, F0 + .905), (4.0 + o, 5.0, F0 + .925)], [.17, .17], (.05, .05, .05), 12) for o in (-.27, .27)]; IG.tube([(4.0, 5.2, F0 + .9), (4.0, 5.2, F0 + 3.1)], [.09, .09], IRON, 10); table(IG, 5.0, 2.2, F0, 1.3, .8)
KU = (7.72, 2.9, F0 + 1.95); bg((KU[0] + .1, KU[1], KU[2]), (.03, 2.8, .8), DARK); [bg((KU[0] - .06, KU[1] + y, KU[2]), (.29, .04, .8), DARK) for y in (-1.38, -.69, 0, .69, 1.38)]; [bg((KU[0] - .06, KU[1], KU[2] + z), (.29, 2.8, .04), DARK) for z in (-.42, 0, .42)]; [IG.tube([(KU[0] - .06, KU[1] + y, KU[2] + z), (KU[0] - .06, KU[1] + y, KU[2] + z + .02 * n)], [.1, .11], WHITE, 10) for y, z, n in ((-1.05, -.39, 5), (-.35, .025, 4), (.35, -.39, 6), (1.05, .025, 3), (1.0, -.39, 4))]
# landing, bedroom, nursery, guest, bath
bu((0, -3.4, F1 + .012), (1.4, 3.2, .02), CLOTH); frame(IU, -2.22, -1.0, F1 + 1.8, 1, 0, .7, .9); bu((1.9, -4.8, F1 + .4), (.6, .9, .8), DARK)
WR = (-7.55, -2.75); bu((WR[0] - .27, WR[1], F1 + 1.05), (.05, 1.5, 2.1), DARK); [bu((WR[0] + .02, WR[1] + s * .77, F1 + 1.05), (.62, .06, 2.1), DARK) for s in (-1, 1)]; bu((WR[0] + .02, WR[1], F1 + 2.15), (.72, 1.7, .08), WOOD); bu((WR[0] + .02, WR[1], F1 + .04), (.6, 1.46, .06), DARK)
def bed(S, x, y, z, w, l, yaw, cov): R = rot(yaw); f = lambda *p: np.array([x, y, z]) + R @ np.array(p, float); S.box(f(0, 0, .3), (l, w, .22), DARK, R); S.box(f(0, 0, .50), (l - .1, w - .06, .18), WHITE, R); S.box(f(-l * .12, 0, .60), (l * .72, w + .04, .07), cov, R); S.box(f(l / 2 + .04, 0, .72), (.08, w + .1, 1.44), DARK, R); S.box(f(-l / 2 - .04, 0, .42), (.08, w + .1, .84), DARK, R); S.box(f(l / 2 - .32, 0, .65), (.42, w * .7, .12), PALE, R)
bed(IU, -4.5, -4.35, F1, 1.5, 2.0, 0, CLOTH); bu((-3.12, -5.05, F1 + .3), (.45, .45, .6), DARK); bu((-5.2, -2.0, F1 + .012), (1.8, 1.4, .02), (.2, .17, .2))
bed(IU, -7.0, 4.5, F1, .75, 1.4, 180, (.42, .38, .5)); [IU.beam((-6.3, y, F1 + .45), (-6.3, y, F1 + 1.05), .035, WHITE) for y in np.arange(4.15, 4.9, .14)]; bu((-3.3, 4.8, F1 + .25), (.9, .5, .5), WOOD, 5); IU.box((-3.3, 4.8, F1 + .53), (.96, .56, .05), CLOTH, rot(5)); [IU.box((-4.9 + a, 4.6 + b, F1 + .07), (.13, .13, .13), c, rot(w)) for a, b, c, w in ((0, 0, CLOTH, 10), (.2, .05, GREEN, 40), (.08, .25, GOLD, 70))]; tube(IU, (-6.9, 1.3, F1), .8, [.18, .05, .04, .15], WOOD); IU.rock((-6.9, 1.3, F1 + .92), .2, PALE, 20)
FB = (-3.3, 2.1); [bu((FB[0] + a, FB[1] + b, F1 + .05), s, WOOD) for a, b, s in ((-.33, 0, (.05, .7, .10)), (.33, 0, (.05, .7, .10)), (0, -.33, (.6, .05, .10)), (0, .33, (.6, .05, .10)))]; bu((FB[0] + .62, FB[1] + .1, F1 + .06), (.18, .8, .03), WOOD, 24, 0, 6); bu((FB[0] + .5, FB[1] - .5, F1 + .05), (.18, .8, .03), WOOD, 70)   # the loose floorboards
bed(IU, 6.4, -4.4, F1, 1.4, 2.0, 0, GREEN); IU.hull(np.concatenate([[(3.4 + sx * .6, -4.6 + sy * .4, F1 + .02) for sx in (-1, 1) for sy in (-1, 1)], [(3.4 + sx * .45, -4.6 + sy * .3, F1 + 1.3) for sx in (-1, 1) for sy in (-1, 1)]]), PALE); chair(IU, 3.4, -.7, F1, 200)
bu((6.9, 4.65, F1 + .3), (1.8, .85, .55), WHITE); bu((6.9, 4.65, F1 + .585), (1.55, .6, .03), (.09, .07, .06)); bu((3.2, 5.0, F1 + .4), (.65, .5, .8), WHITE); bu((3.2, 5.05, F1 + .82), (.4, .3, .03), (.1, .1, .1)); [bu((5.1 + a * .6, 1.9 + b * .6, F1 + .008), (.59, .59, .012), WHITE if (a + b) % 2 else (.12, .12, .12)) for a in range(-3, 4) for b in range(-1, 5)]
# the mirror: a tall dressing glass; behind the pane is a small dark box with somebody standing in it (seen only when its lamp comes on)
MR = (7.35, 2.35); [bu((MR[0], MR[1] + s * .52, F1 + 1.1), (.86, .06, 2.2), DARK) for s in (-1, 1)]; bu((MR[0] + .42, MR[1], F1 + 1.1), (.04, .98, 2.2), (.03, .03, .03)); bu((MR[0], MR[1], F1 + 2.23), (.9, 1.14, .08), BRASS); bu((MR[0], MR[1], F1 + .06), (.86, .98, .12), DARK); [bu((MR[0] - .44, MR[1] + s * .5, F1 + 1.15), (.05, .1, 2.1), BRASS) for s in (-1, 1)]; bu((MR[0] - .44, MR[1], F1 + .17), (.05, .9, .14), BRASS)
# attic, loft
TK = (-4.2, 1.2); ba((TK[0], TK[1], AT + .05), (1.1, .62, .08), WOOD); [ba((TK[0], TK[1] + s * .29, AT + .3), (1.1, .05, .5), WOOD) for s in (-1, 1)]; [ba((TK[0] + s * .54, TK[1], AT + .3), (.05, .53, .5), WOOD) for s in (-1, 1)]; ba((TK[0], TK[1] + .41, AT + .80), (1.1, .08, .6), WOOD, 0, 0, -14); [ba((TK[0] + x, TK[1] - .325, AT + .3), (.07, .03, .52), IRON) for x in (-.4, .4)]
for x, y, s in ((-6.9, -2, .7), (-6.6, 3.6, .8), (1.0, 4.0, .6), (2.9, -3.6, .8), (-3.0, -3.9, .7), (-6.8, -2.7, .5)): ba((x, y, AT + s / 2), (s, s, s), WOOD, rng.uniform(-12, 12))
IA.hull(np.concatenate([np.array([2.6, 2.4, AT]) + rng.uniform(-1, 1, (18, 3)) * [.8, .5, 0], np.array([2.6, 2.4, AT + 1.1]) + rng.uniform(-1, 1, (10, 3)) * [.4, .25, .25]]), PALE); [IA.beam((x, -HY + 1.5, AT + 2.3), (x, HY - 1.5, AT + 2.3), .16, DARK) for x in (-6.2, -3.4, .8, 3.2)]
LF = (7.0, -2.6); [ba((LF[0] - .5, LF[1] + d, AT + .32), (.04, .26, .64), WOOD, 0, 0, t) for d, t in ((-.55, 4), (.55, -6))]; ba((6.9, .6, AT + .2), (.9, .5, .4), CLOTH, 15)
# cellar: wine racks, boiler, ash box, barrels
for y in (-4.6, -3.4, 2.6):
    [b0((-5.6, y, C + .35 + i * .5), (2.6, .42, .05), DARK) for i in range(4)]; [b0((-5.6 + s * 1.3, y, C + 1.0), (.08, .44, 2.0), DARK) for s in (-1, 0, 1)]
    [I0.tube([(-5.6 + u, y - .17, C + .44 + i * .5), (-5.6 + u, y + .08, C + .44 + i * .5), (-5.6 + u, y + .2, C + .44 + i * .5)], [.045, .045, .016], (.08, .14, .09), 7) for i in range(4) for u in np.arange(-1.15, 1.2, .23) if abs(u) > .09 and rng.uniform() < .6]
I0.tube([(5.6, 3.2, C + .15), (5.6, 3.2, C + 1.7), (5.6, 3.2, C + 2.0)], [.75, .75, .3], RUST, 16); I0.tube([(5.6, 3.2, C + 1.9), (5.6, 3.2, F0 - .25)], [.16, .16], IRON, 10); I0.beam((5.6, 3.2, C + 2.2), (5.6, HY - .15, C + 2.2), .12, RUST); b0((4.87, 3.2, C + .75), (.08, .5, .45), IRON); b0((5.6, 3.2, C + .08), (1.7, 1.7, .14), STONE)
AB = (3.6, 3.4); b0((AB[0], AB[1], C + .04), (.8, .7, .06), IRON); [b0((AB[0], AB[1] + s * .34, C + .24), (.8, .03, .4), IRON) for s in (-1, 1)]; [b0((AB[0] + s * .39, AB[1], C + .24), (.03, .65, .4), IRON) for s in (-1, 1)]
for x, y in ((1.7, -4.7), (1.6, -3.8), (7.2, -4.7), (6.5, -4.8), (-3.1, 4.7)): barrel(I0, (x, y, C))
for y in (.2, 1.0): b0((1.75, y, C + .35), (.7, .7, .7), WOOD, 8)
I0.beam((1.9, 4.8, C + 2.52), (1.9, -4.8, C + 2.52), .09, RUST); [I0.beam((-HW + .1, y, F0 - .275), (HW - .1, y, F0 - .275), .14, DARK) for y in (-4.4, -2.6, -.8)]
# ---- moving parts: their own meshes round their own hinge ----
S = sc("Door"); S.box((.75, 0, 1.18), (1.5, .07, 2.34), (.26, .10, .08)); S.box((1.32, -.05, 1.05), (.07, .09, .07), GOLD); S.box((1.32, .05, 1.05), (.07, .09, .07), GOLD); [S.box((.75, s * .04, z), (1.1, .03, .8), (.20, .08, .06)) for s in (-1, 1) for z in (.6, 1.6)]
S = sc("WardDoor"); S.box((0, .36, 1.05), (.05, .72, 2.0), WOOD); S.box((.04, .66, 1.05), (.05, .04, .12), GOLD); [S.box((.03, .36, z), (.03, .5, .8), DARK) for z in (.6, 1.5)]
S = sc("CupDoor"); S.box((0, .33, 0), (.03, .66, .80), WOOD); S.box((-.03, .58, 0), (.04, .03, .08), BRASS)
S = sc("CellDoor"); [S.beam((0, y, .05), (0, y, 2.30), .035, IRON) for y in np.arange(.04, 1.45, .117)]; [S.box((0, .72, z), (.05, 1.44, .06), IRON) for z in (.1, 1.18, 2.25)]
S = sc("Boards"); [S.box((.0, 0, z), (.07, 1.95, .22), WOOD, rot(0, 0, a)) for z, a in ((.5, 7), (1.1, -9), (1.75, 5))]; S.box((.05, .1, 1.1), (.05, .2, 2.3), DARK, rot(0, 0, 24)); S.box((-.06, -.0, 1.16), (.03, 1.43, 2.3), DARK)
S = sc("Rocker"); [S.beam((-.45 + i * .15, y, .02 + .10 * ((i - 3) / 3) ** 2), (-.30 + i * .15, y, .02 + .10 * ((i - 2) / 3) ** 2), .05, DARK) for i in range(6) for y in (-.24, .24)]; S.box((0, 0, .45), (.5, .52, .05), WOOD); [S.beam((x, y, .06), (x, y, .45), .05, DARK) for x in (-.2, .2) for y in (-.22, .22)]; [S.beam((-.24, y, .45), (-.36, y, 1.2), .04, DARK) for y in np.arange(-.22, .23, .11)]; S.box((-.36, 0, 1.2), (.06, .56, .12), WOOD); [S.beam((-.28, y, .70), (.22, y, .68), .05, WOOD) for y in (-.27, .27)]
def figure(S, lean=0, reach=.9, feet=True):
    """her: a long pale dress, black hair, arms out; faces +x"""
    R = rot(0, lean); f = lambda *p: R @ np.array(p, float); S.tube([f(0, 0, 0), f(0, 0, .5), f(0, 0, 1.0), f(0, 0, 1.4), f(0, 0, 1.52)], [.34, .27, .17, .20, .07], PALE, 14); S.tube([f(.03, 0, 1.5), f(.05, 0, 1.62), f(.05, 0, 1.74), f(.04, 0, 1.84)], [.07, .115, .12, .06], (.74, .76, .70), 14)
    [S.tube([f(-.02 + .1 * np.cos(a), .12 * np.sin(a), 1.84), f(-.03 + .13 * np.cos(a), .14 * np.sin(a), 1.6), f(-.05 + .14 * np.cos(a), .18 * np.sin(a), 1.1 + .1 * np.cos(3 * a))], [.045, .05, .015], (.02, .02, .02), 6) for a in np.radians(np.arange(50, 311, 16))]
    for y in (-.045, .045): S.box(f(.162, y, 1.7), (.03, .05, .035), (.01, .01, .01), R); S.box(f(.18, y, 1.7), (.01, .012, .012), (1, .3, .2), R, k=1)
    S.box(f(.16, 0, 1.585), (.03, .06, .08), (.02, 0, 0), R)
    for s in (-1, 1): S.tube([f(0, s * .2, 1.38), f(reach * .5, s * .28, 1.2), f(reach, s * .16, 1.42)], [.05, .04, .03], (.72, .74, .69), 7); [S.beam(f(reach, s * .16 + o, 1.42), f(reach + .17, s * .16 + o * 2, 1.40), .014, (.6, .6, .55)) for o in (-.03, 0, .03)]
figure(sc("Ghost", "Ghost", False), 8, .6); figure(sc("GhostStill", "Ghost", False), 0, .12)
S = sc("Face", "Ghost", False); S.tube([(0, 0, 0), (.05, 0, 0), (.075, 0, 0)], [.13, .11, .04], (.70, .73, .68), 14); [S.box((.075, y, .03), (.03, .05, .035), (.01, .01, .01)) for y in (-.045, .045)]; S.box((.078, 0, -.06), (.03, .06, .07), (.02, 0, 0))
for s in (-1, 1): S.box((.01, s * .30, -.02), (.02, .09, .10), (.70, .73, .68)); [S.beam((.012, s * .30 + o, .02), (.012, s * .30 + o * 1.5, .13), .017, (.70, .73, .68)) for o in (-.035, -.012, .012, .035)]
S = sc("Sheet", "Ghost", False); a = np.arange(26) * 2 * np.pi / 26; S.tube([(0, 0, .15 * i) for i in range(12)] + [(0, 0, 1.72)], [.42 * (1 - .5 * (i / 12) ** 2) for i in range(12)] + [.08], PALE, 16)
S = sc("SheetFlat", "Ghost", False); S.rock((0, 0, .05), .7, PALE, 40, flat=.14)
S = sc("WinLight", "Ext", False); S.box((0, 0, 0), (1.07, .03, 1.52), (1, .52, .2), k=1, jit=0); [S.tube([(0, -.035, z) for z in (-.76, -.4, .0, .22, .3)], [.30, .24, .20, .22, .06], (.01, .01, .01), 10)]; S.tube([(0, -.035, z) for z in (.28, .42, .56)], [.08, .13, .06], (.01, .01, .01), 10)
S = sc("Pane", "Kit", False); S.box((0, 0, 0), (.02, .92, 1.95), (.02, .025, .03), k=6, jit=0)
S = sc("Candle", col=False); tube(S, (0, 0, 0), .14, [.03, .028], PALE); tube(S, (0, 0, .15), .05, [.012, .016, .002], (1, .62, .25), 6, k=1); tube(S, (0, 0, -.015), .012, [.07, .07], BRASS)
S = sc("Crates"); S.box((0, 0, .35), (.7, .7, .7), WOOD); S.box((.1, .06, .95), (.5, .5, .5), WOOD, rot(17))
S = sc("Junk"); S.rng = np.random.default_rng(4); [S.beam(S.rng.uniform((-.5, -.3, .03), (.5, .3, .25)) * [1, 1, 0] + [0, 0, .035], S.rng.uniform((-.5, -.3, .03), (.5, .3, .5)), .07, DARK) for _ in range(8)]; S.box((0, 0, .03), (.7, .5, .06), DARK, rot(20))
# ---- what goes where ----
HIDES = dict(attic=("in the trunk", (*TK, AT + .10)), loft=("behind the boards of the gable", (LF[0] + .1, LF[1], AT + .02)), wine=("behind the third rack", (-5.6, 3.4, C + .02)), boiler=("in the ash box", (*AB, C + .08)), nursery=("under the loose floorboards", (*FB, F1 + .02)), dining=("in the clock", (CLK[0] + .02, CLK[1], F0 + .24)), study=("behind the portrait", (PN[0] + .19, PN[1], PN[2] + .01)))
CANDLE = [(-5.2, -3.1, F0 + .46), (6.15, -2.4, F0 + .80), (-3.12, -5.05, F1 + .615), (1.75, .2, C + .715), (-1.9, 4.9, F0 + .805)]
BLOCK = [("hall", "study", (HW, -3.0, F0), 0), ("hall", "kitchen", (HW, 4.55, F0), 0), ("study", "kitchen", (5.1, .15, F0), 90)]
SPOTS = [("Crates", -7.2, -4.7, F0, 10), ("Junk", -3.2, 4.7, F0, 40), ("Crates", 7.0, -4.8, F0, 5), ("Junk", 3.3, 1.0, F0, 0), ("Junk", -3.2, -.7, F1, 20), ("Crates", -7.35, 2.6, F1, 8), ("Crates", 7.3, -.7, F1, 12), ("Junk", 4.3, 4.6, F1, 70), ("Crates", -.0, 4.6, AT, 9), ("Junk", -.2, -3.8, AT, 30), ("Crates", 6.9, 3.4, AT, 14), ("Junk", 7.1, -2.0, C, 10), ("Crates", -2.8, -4.9, C, 6), ("Junk", -7.2, .4, C, 50)]
ROOMS = dict(hall=(0, -3, F0), living=(-3.4, -2.6, F0), dining=(-3.2, 1.6, F0), study=(3.6, -2.0, F0), kitchen=(3.6, 2.9, F0), landing=(0, -2.4, F1), bedroom=(-5.2, -2.4, F1), nursery=(-5.0, 2.6, F1), guest=(5.0, -2.4, F1), bath=(5.0, 2.4, F1), attic=(-2.8, -2, AT), wine=(-3.4, -2, C), boiler=(4.5, .5, C), cellar=(0, -2, C), loft=(5.4, -1.2, AT))
print("wall joints looked through:", sum(seams(S, n) for n, S in SC.items()), "rays, all closed")
def whole(S): return np.concatenate(S.v), np.concatenate(S.t), np.concatenate(S.c), np.concatenate(S.k)
def put(n, x, y, z, yaw=0): v, t, *_ = whole(SC[n]); return v @ rot(yaw).T + [x, y, z], t
# ---- the walk: 5 cm voxels, a body 0.36 m round and 1.80 m tall, steps up to 0.42 m ----
from scipy.ndimage import distance_transform_edt, label
ST = .05; LO = np.array([-9.5, -14.6, -1.0]); N = ((np.array([9.5, 6.4, 13.4]) - LO) / ST).astype(int)
def solid(parts):
    g = np.zeros(N, bool)
    for v, t in parts:
        P = v[t]; L = np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1); n = np.maximum(1, np.ceil(L / .04).astype(int))
        for k in np.unique(n):
            q = P[n == k]; a, b = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k); m = a + b <= 1 + 1e-9; w = np.stack([1 - a[m] - b[m], a[m], b[m]], 1)
            for s in range(0, len(q), 4000): i = np.floor((np.einsum("kj,ijl->ikl", w, q[s:s + 4000]).reshape(-1, 3) - LO) / ST).astype(int); i = i[((i >= 0) & (i < N)).all(1)]; g[tuple(i.T)] = True
    return g
BASE = [whole(SC[n])[:2] for n in ("Outside", "Cellar", "Ground", "Upper", "Attic")]; gv = np.array([(x, y, z) for x in (-9.4, 9.4) for y in (-14.5, 6.3) for z in (-.42, -.40)]); base = solid(BASE); base[:, :int((-8.2 - LO[1]) / ST), :int((-.40 - LO[2]) / ST)] |= True   # the clearing before the steps
def walkable(extra):
    g = base | solid(extra) if extra else base; ok = np.zeros(N, bool); r = .36 / ST
    near = np.stack([distance_transform_edt(~g[:, :, k]) <= r for k in range(N[2])], 2); up = np.zeros(N, np.int16); c = np.zeros(N[:2], np.int16)   # per layer: something within the body's radius
    for k in range(N[2]): c = np.where(near[:, :, k], 0, c + 1); up[:, :, k] = c
    lo_, hi_ = int(.46 / ST), int(1.80 / ST); top = g & ~np.roll(g, -1, 2)
    for k in range(N[2] - hi_ - 1): ok[:, :, k] = top[:, :, k] & (up[:, :, k + hi_] >= hi_ - lo_)
    # flood over standing places: neighbours within 0.42 m of height
    from collections import deque
    s = np.array([0, -14.0, -.42]); c0 = np.floor((s - LO) / ST).astype(int); z0 = np.where(ok[c0[0], c0[1]])[0]; assert len(z0), "no ground at the start"; seen = np.zeros(N, bool); Q = deque([(c0[0], c0[1], int(z0[0]))]); seen[Q[0]] = True; dz = int(.42 / ST)
    while Q:
        x, y, z = Q.popleft()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            u, w = x + a, y + b
            if not (0 <= u < N[0] and 0 <= w < N[1]): continue
            for k in np.where(ok[u, w, max(0, z - dz * 3):z + dz + 1] & ~seen[u, w, max(0, z - dz * 3):z + dz + 1])[0]: q = (u, w, max(0, z - dz * 3) + int(k)); seen[q] = True; Q.append(q)
    return seen
def reach(seen, p, r, dz=.6): i = np.argwhere(seen); w = LO + (i + .5) * ST; d = np.hypot(w[:, 0] - p[0], w[:, 1] - p[1]); return bool(((d < r) & (np.abs(w[:, 2] - p[2]) < dz)).any())
if __name__ == "__main__":
    [os.remove(p) for p in glob.glob(W + "/out_*.npz")]
    door = put("Door", -.75, -5.41, F0, 82); fixed = [door, put("CellDoor", -HW, -3.72, C, 170), put("Rocker", -5.4, 3.4, F1, -60), *(put(q[0], *q[1:]) for q in SPOTS)]
    for a, b, p, yaw in BLOCK:
        s = walkable(fixed + [put("Boards", *p, yaw)]); bad = [n for n, q in ROOMS.items() if not reach(s, q, .5)] + ["hide " + n for n, (w, q) in HIDES.items() if not reach(s, q, .95, 1.3)]; print("blocked", a, "-", b, ": rooms and hiding places out of reach:", bad or "none"); assert not bad
    names = sorted(SC); tris = 0
    for n in names:
        v, t, c, k = whole(SC[n]); main, col = FLAG[n]; slots = ([main] if np.isin(k, (0, 2, 4)).any() else []) + [q for q, i in (("Glow", 1), ("Glass", 3), ("Earth", 5), ("Pane", 6)) if (k == i).any()]; ix = {0: 0, 4: 0, 2: 0, **{i: slots.index(q) for q, i in (("Glow", 1), ("Glass", 3), ("Earth", 5), ("Pane", 6)) if q in slots}}; u, i = np.unique(t, return_inverse=True); tris += len(t); np.savez_compressed(f"{W}/out_SM_EX_House_{n}.npz", v=v[u], t=i.reshape(-1, 3), c=c, slots=np.array(slots), slot=np.array([ix[int(q)] for q in k]))
    json.dump(sorted("SM_EX_House_" + n for n in names if not FLAG[n][1]), open(W + "/nocol.json", "w"))
    f = lambda *v: ", ".join(("%.2f" % q).rstrip("0").rstrip(".") + (".f" if "." not in ("%.2f" % q).rstrip("0").rstrip(".") else "f") for q in v); cm = lambda p: [q * 100 for q in p]; E, G = (-3009.7, 653.2, 239.9), (-8129.73, 1884.68, 18.1)
    st = ["Outside", "Cellar", "Ground", "Upper", "Attic"]; P = [f"{{{names.index(n)}, {f(0, 0, 0, 0, 0, 0, 1, 1, 1)}, 0}}" for n in st] + [f"{{{names.index('Candle')}, {f(*cm(p), 0, 0, 0, 1, 1, 1)}, 3}}" for p in CANDLE]
    pts = dict(HW=HW, F0=F0, F1=F1, AT=AT, C=C); r = np.random.default_rng(5); an, d = r.uniform(0, 6.28), 14000
    inc = ["// GENERATED by dc_work/explore/house/house.py -- edit that, not this", "#pragma once", "namespace house {", "enum Mesh { %s };" % ", ".join("m" + n for n in names), "static const wchar_t* kMesh[] = {%s};" % ", ".join(f'L"/Game/DC/Explore/House/SM_EX_House_{n}.SM_EX_House_{n}"' for n in names),
           "static const SPiece kPiece[] = {%s};" % ", ".join(P), "static const SLamp kLamp[] = {%s};" % ", ".join("{%s}" % f(p[0] * 100, p[1] * 100, p[2] * 100 + 26, .10, 1) for p in CANDLE), "static const SHide kHide[] = {%s};" % ", ".join("{%s}" % f(*cm(q[1])) for q in HIDES.values()),
           'static const SSite kSite = {"house", %.1f, %.1f, %.1f, 180, -1, 0, %d, 0, %d, 0, %d, {0, 0, 0, 0, 0, 0}, 0, %.0f, %.0f};' % (*(q * 100 for q in G), len(P), len(CANDLE), len(HIDES), G[0] * 100 + d * np.cos(an), G[1] * 100 + d * np.sin(an)),
           "struct Spot { int mesh; float x, y, z, yaw; };", "static const Spot kBlock[] = {%s};" % ", ".join("{mBoards, %s}" % f(*cm(p), y) for _, _, p, y in BLOCK), "static const Spot kSpot[] = {%s};" % ", ".join("{m%s, %s}" % (q[0], f(*cm(q[1:4]), q[4])) for q in SPOTS),
           "static const float " + ", ".join("k%s = %s" % (k, f(v * 100)) for k, v in dict(HW=HW, F0=F0, F1=F1, AT=AT, C=C, WRx=WR[0], WRy=WR[1], MRx=MR[0], MRy=MR[1], KUx=KU[0], KUy=KU[1], KUz=KU[2]).items()) + ";", "}"]
    open(REPO + "/mt_loader/plugins/explore_house.inc", "w").write("\n".join(inc) + "\n"); print(len(names), "meshes", tris, "triangles;", {n: len(whole(SC[n])[1]) for n in st})
