"""rock.py (28 Dec 2026): the rock pieces a mine is put together from, another one for every code (mt_loader/plugins/explore_rock.hpp draws it).
Cells of 12 x 12 m, levels 5.5 m apart. Every mouth lies in the middle of a cell's side and has one and the same outline (the doors' own: half width 1.95, 3.7 m high), without
noise near the border, so any two pieces meet vertex on vertex; a collar behind the joint and a timber set in it do the rest.
    python rock.py            -> work/rock/<name>.npz (v, t, c, rim, D) + pieces.json (mouths, places for things, lamps, hiding places)
Frame of a piece: metres, x to the east side, floor of its (upper) level at z 0, the middle of its cell at 0, 0. Sides: 0 +x, 1 +y, 2 -x, 3 -y."""
import os, json, sys
import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
from skimage.measure import marching_cubes
from kit import seg, room, shaft, noise
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/rock"; os.makedirs(W, exist_ok=True); ST, C, LV = .5, 6., 5.5; MW, MH = 1.95, 3.7
DIR = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)], float)
def line(pts, w=1.75, h=3.4): return [("seg", np.array(a, float), np.array(b, float), w, h) for a, b in zip(pts[:-1], pts[1:])]
def rm(x, y, sx, sy, h, z=0): return [("room", (x, y, z), sx, sy, h)]
def pillar(x, y, r, z0=-1, z1=12): return ("cyl", x, y, r, z0, z1)
def ledge(a, half, r0, z, z0): return ("sector", np.radians(a), np.radians(half), r0, z0, z)       # a rock step along a shaft's wall, from r0 outwards
def curve(pts, n=60):   # a smooth way through the points
    P = np.array(pts, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for a, b, c, d in zip(P[:-3], P[1:-2], P[2:-1], P[3:]):
        for t in np.linspace(0, 1, n // (len(pts) - 1), endpoint=False): o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o + [P[-2]])
def ramp(X, Y, Z, P, w, h):
    """a passage along P with one smooth floor: the height at a spot is a mean of the way's heights near it, so a bend has no steps"""
    e = np.full(X.shape, 9e9); a = np.zeros(X.shape); b = np.zeros(X.shape)
    for q in P: d = (X - q[0]) ** 2 + (Y - q[1]) ** 2; e = np.minimum(e, d); k = np.exp(-d / 2.2) + 1e-30 / (1 + d); a += k; b += k * q[2]
    z = Z - b / a; return np.maximum(-z, np.hypot(np.sqrt(e) / w, np.maximum(z - h * .45, 0) / (h * .55)) * w - w)
PIECE = {}
def piece(name, mouths, prims, solid=(), cells=((0, 0, 0),), size=1, calm=1., flat=True): PIECE[name] = dict(name=name, mouths=mouths, prims=prims, solid=list(solid), cells=[list(c) for c in cells], size=size, calm=calm, flat=flat)
# mouths: (side, x, y of the cell, level) ; cells it fills besides its own: (dx, dy, dz)
w, e, n, s = (2, 0, 0, 0), (0, 0, 0, 0), (1, 0, 0, 0), (3, 0, 0, 0); z3 = lambda p, z=0: [(x, y, z) for x, y in p]
piece("End1", [w], line(z3([(-4, 0), (-.5, .6), (1.8, .3)]), 1.6, 3.2) + rm(2.0, .2, 2.9, 2.7, 3.3))
piece("End2", [w], line(z3([(-4, 0), (-1, -.8), (1.4, 1.2), (2.2, 3.2)]), 1.65, 3.2))
piece("End3", [w], line(z3([(-4, 0), (0, .5), (3.6, -.6)]), 1.9, 3.3))
piece("End4", [w], line(z3([(-4, 0), (-2, 0)])) + rm(.7, .1, 4.7, 4.5, 4.6))                          # a room
piece("End5", [w], line(z3([(-4, 0), (-2, 0)])) + rm(.4, -.4, 4.4, 3.4, 3.9) + rm(1.8, 2.4, 2.8, 2.5, 3.2))
piece("Way1", [w, e], line(z3([(-4, 0), (-1.6, 1.5), (1.8, -1.3), (4, 0)])))
piece("Way2", [w, e], line(z3([(-4, 0), (-2, -2.6), (1.4, -3.), (4, 0)]), 1.7, 3.3))
piece("Way3", [w, e], line(z3([(-4, 0), (4, 0)]), 1.6, 3.3) + rm(-.3, .9, 3.7, 3.2, 4.1))
piece("Way4", [w, e], line(z3([(-4, 0), (4, 0)]), 1.6) + rm(0, 0, 4.7, 4.6, 4.6), [pillar(.2, .3, 1.15)])
piece("Way5", [w, e], line(z3([(-4, 0), (4, 0)]), 1.6) + rm(.1, -.3, 4.8, 4.5, 4.8))
piece("Way6", [w, e], line(z3([(-4, 0), (-.6, .5), (4, 0)]), 1.55, 3.0) + line(z3([(-.6, .5), (-.4, 3.9)]), 1.5, 2.9))   # a blind side cut
piece("Turn1", [w, s], line(z3([(-4, 0), (-1.7, -.5), (-.5, -1.7), (0, -4)]), 1.8))
piece("Turn2", [w, s], line(z3([(-4, 0), (-.6, 1.5), (1.8, .6), (1.4, -2), (0, -4)]), 1.7, 3.3))
piece("Turn3", [w, s], line(z3([(-4, 0), (0, 0), (0, -4)]), 1.6) + rm(.6, .6, 4.5, 4.4, 4.5))
piece("Turn4", [w, s], line(z3([(-4, 0), (-.5, -.5), (0, -4)]), 1.7) + line(z3([(-.5, -.5), (2.2, 1.4), (3.2, 2.6)]), 1.5, 2.9))
piece("Tee1", [w, e, s], line(z3([(-4, 0), (0, .3), (4, 0)])) + line(z3([(0, .3), (.4, -2), (0, -4)])))
piece("Tee2", [w, e, s], line(z3([(-4, 0), (4, 0)]), 1.6) + line(z3([(0, 0), (0, -4)]), 1.6) + rm(0, .4, 4.6, 4.4, 4.6))
piece("Tee3", [w, e, s], line(z3([(-4, 0), (-1.5, 1.8), (1.5, 1.8), (4, 0)]), 1.65, 3.2) + line(z3([(-3, .4), (-1.4, -2.2), (0, -4)]), 1.6, 3.2) + line(z3([(3, .4), (1.4, -2.2), (0, -4)]), 1.6, 3.2))   # round a block of rock
piece("Cross1", [w, e, n, s], line(z3([(-4, 0), (0, 0), (4, 0)])) + line(z3([(0, 4), (.2, 0), (0, -4)])) + rm(0, 0, 3., 2.9, 3.5))
piece("Cross2", [w, e, n, s], line(z3([(-4, 0), (4, 0)]), 1.6) + line(z3([(0, 4), (0, -4)]), 1.6) + rm(0, 0, 4.8, 4.7, 4.7), [pillar(1.3, 1.3, .9), pillar(-1.4, -1.2, .85)])
piece("Cap", [w], [])   # behind a mouth that leads nowhere: half a metre of rock face
lo = (0, 0, 1)
piece("Slope1", [w, (0, 0, 0, 1)], [("ramp", curve([(-5, 0, 0), (-3.4, .9, -.4), (-1.6, 2.7, -1.6), (0, 0, -2.75), (1.6, -2.7, -3.9), (3.4, -.9, -5.1), (5, 0, -LV)]), 1.95, 3.4)], cells=[(0, 0, 0), lo], flat=False)
piece("Slope2", [w, (3, 0, 0, 1)], [("ramp", curve([(-5, 0, 0), (-3.4, 1, -.4), (-.8, 3., -1.6), (2.4, 2.4, -2.9), (3.1, -.8, -4.1), (1.2, -3.3, -5.1), (0, -5, -LV)]), 1.95, 3.4)], cells=[(0, 0, 0), lo], flat=False)
piece("Slope3", [w, (2, 0, 0, 1)], line([(-4, 0, 0), (-1.2, 3.3, -1.0), (3.2, 2.3, -2.1), (3.2, -2.3, -3.3), (-1.2, -3.3, -4.4), (-4, 0, -LV)], 1.9, 3.0), cells=[(0, 0, 0), lo], flat=False)
def pit(name, low, deg):   # a round shaft with rock steps up its wall, 1.1 m each: nobody needs a hook, down or up
    piece(name, [w, (low, 0, 0, 1)], [("shaft", 0, 0, -LV, 1.2, 3.5)] + rm(0, 0, 3.9, 3.9, 4., 0) + line([(-4, 0, 0), (-3, 0, 0)]) + line([(0, 0, -LV), (*(DIR[low] * 4), -LV)]), [ledge(a, 24, 1.85, -LV + 1.1 * (i + 1), -LV - 1) for i, a in enumerate(deg)] + [ledge(180, 34, 2.0, -.02, -LV - 1)], cells=[(0, 0, 0), lo], calm=.45, flat=False)
pit("Pit1", 0, (-55, -84, -113, -141)); pit("Pit2", 3, (-28, 18, 64, 110))
q = 12.
piece("Hall1", [(2, 0, 0, 0), (0, 1, 1, 0), (1, 0, 1, 0), (3, 1, 0, 0)], line(z3([(-4, 0), (2, 3)]), 1.9, 3.6) + line(z3([(16, 12), (10, 9)]), 1.9, 3.6) + line(z3([(0, 16), (3, 10)]), 1.9, 3.6) + line(z3([(12, -4), (9, 2)]), 1.9, 3.6) + rm(6, 6, 9.4, 9.0, 8.6), [pillar(3.2, 8.4, 1.3), pillar(9.4, 5.4, 1.5)], cells=[(a, b, c) for c in (0, -1) for a in (0, 1) for b in (0, 1)], size=2)
piece("Hall2", [(2, 0, 0, 0), (0, 1, 0, 0), (2, 0, 1, 0), (0, 1, 1, 0)], line(z3([(-4, 0), (3, 2)]), 1.9, 3.6) + line(z3([(16, 0), (9, 2)]), 1.9, 3.6) + line(z3([(-4, 12), (3, 10)]), 1.9, 3.6) + line(z3([(16, 12), (9, 10)]), 1.9, 3.6) + rm(6, 6, 9.2, 9.3, 7.8), [pillar(6, 6, 2.0)], cells=[(a, b, c) for c in (0, -1) for a in (0, 1) for b in (0, 1)], size=2)

ROCK, FLOOR = np.array((.47, .39, .31)), np.array((.43, .345, .26))
class Rock:
    def __init__(s, p):
        s.p = p; L = 12. * p["size"] - 6; low = min(-c[2] for c in p["cells"]) * 0 - LV * max(c[2] for c in p["cells"]); top = 10. if p["size"] > 1 else 6.; s.lo, s.hi = np.array([-C, -C, low - 1]), np.array([L, L, top]); s.ax = [np.arange(a, b + ST / 2, ST) for a, b in zip(s.lo, s.hi)]; s.D = s.field(*np.meshgrid(*s.ax, indexing="ij"))
    def mouth(s, m):   # -> middle of the opening on the border, the way out
        side, i, j, k = m; d = DIR[side]; return np.array([12. * i + d[0] * C, 12. * j + d[1] * C, -LV * k]), np.array([*d, 0.])
    def field(s, X, Y, Z):
        X, Y, Z = [np.asarray(a, float) for a in (X, Y, Z)]; D = np.full(X.shape, 2.5); stub = np.zeros(X.shape, bool)
        for g in s.p["prims"]: D = np.minimum(D, seg(X, Y, Z, *g[1:]) if g[0] == "seg" else np.maximum(ramp(X, Y, Z, *g[1:]), np.maximum(np.abs(X), np.abs(Y)) - 5.3) if g[0] == "ramp" else room(X, Y, Z, *g[1:]) if g[0] == "room" else shaft(X, Y, Z, g[1], g[2], g[3], g[4], g[5]))
        for g in s.p["solid"]:
            if g[0] == "cyl": D = np.maximum(D, g[3] * (1 + .12 * np.sin(Z * 1.7 + g[1])) + .25 * np.clip(Z - 2.4, 0, 3) - np.hypot(X - g[1], Y - g[2]))
            else: a = np.abs((np.arctan2(Y, X) - g[1] + np.pi) % (2 * np.pi) - np.pi); r = np.hypot(X, Y); D = np.maximum(D, -np.maximum.reduce([(a - g[2]) * np.maximum(r, .5), g[3] - r, Z - g[5], g[4] - Z]))
        t = np.ones(X.shape)
        for m in s.p["mouths"]:
            b, d = s.mouth(m); u = (b[0] - X) * d[0] + (b[1] - Y) * d[1]; v = np.hypot((X - b[0]) * d[1], (Y - b[1]) * d[0]); D = np.minimum(D, seg(X, Y, Z, b - d * (.5 if any(g[0] == "ramp" for g in s.p["prims"]) else 2.4), b + d * 4, MW, MH)); near = (v < 4) & (np.abs(Z - b[2] - 1.5) < 4); t = np.where(near, np.minimum(t, np.clip((u - .6) / 1.8, 0, 1)), t)
        if s.p["name"] == "Cap": D = np.maximum(D, X + 5.35); t = np.where(X > -5.6, 1., t)
        r = s.p["calm"]; q = abs(hash_(s.p["name"])) % 997; n_ = (.30 * noise(X, Y, Z, 2.1, q) + .15 * noise(X, Y, Z, .9, q + 1)) * r * t; n_ = np.clip(n_, -.4, .36); s_ = np.zeros(X.shape)
        if X.ndim == 3 and X.shape[2] > 2: g = np.gradient(D, ST, axis=2) < -.6; s_ = g   # floors stay flat enough to walk on
        return D + np.where(s_, .22 * n_ + .03, n_)
    def at(s, P): return map_coordinates(s.D, ((np.asarray(P, float) - s.lo) / ST).T, order=1, mode="nearest")
    def mesh(s):
        v, t, _, _ = marching_cubes(s.D, 0, spacing=(ST,) * 3); v = v + s.lo; p = v[t]; k = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); l = np.linalg.norm(k, axis=1); k /= np.maximum(l, 1e-9)[:, None]; g = s.at(p.mean(1) + k * .25) > 0; t = t[:, ::-1] if g.mean() > .5 else t; k = -k if g.mean() > .5 else k
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        L = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(len(v),) * 2), directed=False)[1]; big = np.bincount(L[t[:, 0]]).argmax(); m = L[t[:, 0]] == big; t, k = t[m], k[m]; u, i = np.unique(t, return_inverse=True); v, t = v[u], i.reshape(-1, 3)
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); q, c = np.unique(e, axis=0, return_counts=True); rim = np.unique(q[c == 1]); assert (c <= 2).all(), s.p["name"]; out = []
        for m in s.p["mouths"]:   # every mouth: the same outline, in its own frame (across, up)
            b, d = s.mouth(m); o = v[rim] - b; f = np.abs(o @ d) < 1e-4; f &= (np.abs(o @ [-d[1], d[0], 0]) < 3) & (o[:, 2] > -1) & (o[:, 2] < 5); a = np.stack([o[f] @ [-d[1], d[0], 0], o[f][:, 2]], 1); out.append((a, rim[f]))
        assert sum(len(a) for a, _ in out) == len(rim), (s.p["name"], "open somewhere else", len(rim), [len(a) for a, _ in out]); s.v, s.t, s.k, s.rim, s.out = v, t, k, rim, [a for a, _ in out]; m = v[t].mean(1); fl = k[:, 2] > .7; far = np.min([np.linalg.norm(m - s.mouth(q)[0], axis=1) for q in s.p["mouths"]], 0); sh = .13 * np.sin(m[:, 2] * 2.2 + m[:, 0] * .3) * np.clip((far - 2.6) / 2, 0, 1); s.c = np.clip(np.where(fl[:, None], FLOOR, ROCK) * (1 + sh)[:, None], 0, 1); return s
def hash_(n): return sum(ord(c) * 31 ** i for i, c in enumerate(n))

# ---- places for things: against a wall, and with everything there at once the way from every mouth to every other stays 1.6 m wide ----
R_ = .85; F2 = .125
def places(s):
    from scipy.ndimage import label
    p = s.p; s.spots, s.lamps, s.hides = [], [], []; b = [s.mouth(m) for m in p["mouths"]]; L = 12 * p["size"] - 6
    g = np.arange(-C + .06, L, F2); X, Y = np.meshgrid(g, g, indexing="ij"); layer = lambda z: s.at(np.stack([X.ravel(), Y.ravel(), np.full(X.size, z)], 1)).reshape(X.shape); D = np.maximum.reduce([layer(z) for z in (.7, 1.2, 1.7)]) if p["flat"] else None
    def lamp_at(z):   # on the wall, 2.3 m up, away from the mouths
        E = layer(z + 2.3); c = np.argwhere((E < -.12) & (E > -.3)); 
        for i, j in c[::37]:
            q = np.array([g[i], g[j], z + 2.3]);
            if min(np.linalg.norm(q[:2] - o[:2]) for o, _ in b) > 2.6 and all(np.linalg.norm(q - np.array(a[:3])) > 5.5 for a in s.lamps): s.lamps.append((*q.tolist(),))
    if not p["flat"]: [lamp_at(z) for z in ((0., -LV) if max(c[2] for c in p["cells"]) else (0.,))]; return s
    lamp_at(0.); free = D < 0; gate = [np.unravel_index(np.argmin(np.hypot(X - (o - d * .5)[0], Y - (o - d * .5)[1])), X.shape) for o, d in b]
    def wide(block):   # the widest way that joins all mouths
        E = distance_transform_edt(free & ~block) * F2; from scipy.ndimage import label
        for r in np.arange(1.9, .29, -.05):
            l, _ = label(E >= r); k = {l[i] for i in gate}
            if len(k) == 1 and 0 not in k: l, _ = label(E >= min(r, .8)); return r, l == l[gate[0]]
        return 0, None
    def body(block): l, _ = label(distance_transform_edt(free & ~block) * F2 >= .72); return l == l[gate[0]] if l[gate[0]] else l > 0   # where a way 1.45 m wide leads
    base, _ = wide(np.zeros_like(free)); s.base = base; need = min(.9, base); block = np.zeros_like(free); T_ = distance_transform_edt(free) * F2; gx, gy = np.gradient(-T_, F2); cand = np.argwhere((T_ > R_ - .02) & (T_ < R_ + .12)); r = np.random.default_rng(hash_(p["name"])); r.shuffle(cand)
    for i, j in cand:
        q = np.array([X[i, j], Y[i, j]])
        if min(np.linalg.norm(q - o[:2]) for o, _ in b) < 3.4 or any(np.hypot(*(q - np.array(a[:2]))) < (1.9 if p["size"] == 1 else 3.) for a in s.spots): continue
        t = block | (np.hypot(X - q[0], Y - q[1]) < R_); w_, reach = wide(t)
        if w_ < need: continue
        near = reach[max(0, i - 15):i + 16, max(0, j - 15):j + 16]
        if not near.any(): continue
        l, _ = label(distance_transform_edt(free & ~t) * F2 >= .39); cut = np.bincount(l.ravel()); cut[[0, l[gate[0]]]] = 0
        if cut.max() > 14 or (body(block) & ~body(t) & (np.hypot(X - q[0], Y - q[1]) > R_ + .95)).sum() > 6: continue   # it would close off a corner somebody could jump into and not leave
        block = t; a = np.degrees(np.arctan2(-gy[i, j], -gx[i, j])); s.spots.append((*q.round(2).tolist(), round(float(a), 1)))   # yaw: away from the wall
    s.width = 2 * (wide(block)[0]); return s

if __name__ == "__main__":
    ref, out, tot = None, [], 0
    for name, p in PIECE.items():
        s = places(Rock(p).mesh()); 
        for a in s.out:
            a = a[np.lexsort(np.round(a, 4).T)]; ref = a if ref is None else ref; assert a.shape == ref.shape and np.abs(a - ref).max() < 1e-4, (name, "a mouth with another outline", a.shape, ref.shape)
        for m in s.p["mouths"]: pass
        np.savez_compressed(f"{W}/{name}.npz", v=s.v, t=s.t, c=s.c, rim=s.rim); tot += len(s.t); out.append(dict(name=name, mouths=p["mouths"], cells=p["cells"], size=p["size"], flat=p["flat"], tall=bool(s.v[:, 2].max() > 4.0), spots=s.spots, lamps=[[round(q, 2) for q in l] for l in s.lamps]))
        print("%-7s %5d tris, %d mouths, %2d places, %d lamps%s" % (name, len(s.t), len(p["mouths"]), len(s.spots), len(s.lamps), ", bare way %.1f m, with everything %.1f m" % (2 * s.base, s.width) if p["flat"] else ""))
    json.dump(out, open(W + "/pieces.json", "w")); np.save(W + "/mouth.npy", ref); print(len(out), "pieces,", tot, "triangles, every mouth", len(ref), "points alike")
