"""gen.py (27 Dec 2026): real mines from a seed. python gen.py [id ...]  -> work/gen/<id>.npz (rock shell) + <id>.json (pieces, lamps, hiding places)
Frame of a mine: Unreal's own (left-handed) axes in metres, x = into the hill, z up, the door's floor at 0,0,0; site -> world = yaw + the point p.
A layout that breaks a rule is thrown away and the next attempt of the same seed is tried, so a seed always gives the same mine. Rules (check()):
walk from the door to every hiding place and back with steps <= 45 cm, 2.1 m of air, 90 cm of width; jumps <= 4.2 m (the measured jump is 5.5 m)
from pads >= 1.5 m; passages are widened after the layout (widen()); under water never more than SWIM m from air; no other ground inside the mine; the rock shell open only at the door."""
import os, sys, json
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, breadth_first_order
from skimage.measure import marching_cubes
from kit import seg, shaft, room, noise, rot
import parts, porch
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/gen"; os.makedirs(W, exist_ok=True); ST = .5; SWIM = 20.
LO, HI = np.array([-8., -76, -47]), np.array([122., 76, 11])
#     id        site seed style       rock colours: wall, floor                       ore         lit = share of lanterns still burning
MINES = [dict(id="old", at=47, door="timber", site=11, seed=11, style="deep", rock=(.50, .40, .31), floor=(.47, .37, .26), ore="gold", lit=.45, name="big and deep, three levels"),
         dict(id="quick", at=17, door="boards", site=12, seed=21, style="quick", rock=(.56, .37, .27), floor=(.50, .33, .22), ore="iron", lit=.5, name="small and quick"),
         dict(id="wet", at=37, door="arch", site=1, seed=31, style="flooded", rock=(.45, .39, .31), floor=(.38, .34, .27), ore="copper", lit=.35, name="flooded lower level"),
         dict(id="ruin", at=0, door="fallen", site=45, seed=41, style="collapsed", rock=(.54, .47, .36), floor=(.50, .42, .30), ore="sulphur", lit=.15, name="collapsed, dark"),
         dict(id="cavern", at=23, door="brick", site=17, seed=51, style="cavern", rock=(.47, .38, .34), floor=(.41, .34, .28), ore="amethyst", lit=.45, name="one huge cavern"),
         dict(id="maze", at=1, door="steel", site=20, seed=61, style="maze", rock=(.38, .33, .27), floor=(.31, .27, .22), ore="coal", lit=.28, name="a maze of coal tunnels")]
ROOMS = ["bunks", "powder", "shop", "vein", "store", "office", "pump", "mushrooms", "grave"]
def site_frame(site):
    d = np.array(site["inward"]) / np.linalg.norm(site["inward"]); return np.array(site["p"]), np.array([[d[0], d[1], 0], [-d[1], d[0], 0], [0, 0, 1.]])
class Ground:
    """every ground surface of the level round a site: z values on a 1 m grid"""
    def __init__(s, T, own, site):
        p, R = site_frame(site); L = (T - p) @ R.T; lo, hi = L.min(1), L.max(1); m = (hi[:, 0] > -30) & (lo[:, 0] < 130) & (hi[:, 1] > -90) & (lo[:, 1] < 90); s.T, s.own = L[m], own[m]; s.x0, s.y0 = -30, -90; s.Z = np.full((161, 181, 8), np.nan); n = np.zeros((161, 181), int)
        for q in s.T:
            a, b = np.maximum(np.floor(q.min(0)[:2] - [s.x0, s.y0]).astype(int), 0), np.minimum(np.ceil(q.max(0)[:2] - [s.x0, s.y0]).astype(int), [160, 180])
            if (b < a).any(): continue
            X, Y = np.meshgrid(np.arange(a[0], b[0] + 1), np.arange(a[1], b[1] + 1), indexing="ij"); u, v = q[1] - q[0], q[2] - q[0]; D = u[0] * v[1] - u[1] * v[0]
            if abs(D) < 1e-6: continue
            x, y = X + s.x0 - q[0][0], Y + s.y0 - q[0][1]; f, g = (x * v[1] - y * v[0]) / D, (u[0] * y - u[1] * x) / D; i = (f >= -1e-6) & (g >= -1e-6) & (f + g <= 1 + 1e-6)
            for k, l, z in zip(X[i], Y[i], (q[0][2] + f * u[2] + g * v[2])[i]):
                if n[k, l] < 8: s.Z[k, l, n[k, l]] = z; n[k, l] += 1
    def blocked(s, x, y, z0, z1):
        i, j = np.round(np.asarray(x) - s.x0).astype(int), np.round(np.asarray(y) - s.y0).astype(int); bad = (i < 1) | (i > 159) | (j < 1) | (j > 179); i, j = np.clip(i, 1, 159), np.clip(j, 1, 179)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): q = s.Z[i + a, j + b]; bad |= ((q > np.asarray(z0)[..., None]) & (q < np.asarray(z1)[..., None])).any(-1)
        return bad
    def top(s, x, y):
        """the hill's own face near the door: the surface nearest to the plane there"""
        F = s.face; return F[0] + F[1] * x + F[2] * y
class Bad(Exception): pass
class Mine:
    def __init__(s, spec, ground, attempt):
        s.sp, s.g = spec, ground; s.r = np.random.default_rng([spec["seed"], attempt]); s.P, s.Rm, s.Sh, s.N, s.E = [], [], [], [], []; s.pl, s.lamps, s.hide, s.jump, s.solid = [], [], [], [], []; s.steps = []; s.water = None; s.kinds = list(s.r.permutation(ROOMS))
    # ---- free space ----
    def clear(s, pts, h, w, near=()):
        """pts = floor points every metre; near = [(x, y, z, radius)] where touching is meant"""
        pts = np.atleast_2d(np.asarray(pts, float)); far = np.ones(len(pts), bool)
        for q in near: far &= np.linalg.norm(pts - np.array(q[:3]), axis=1) > q[3]
        if ((pts[:, 0] > 112) | (np.abs(pts[:, 1]) > 68) | (pts[:, 2] < -43)).any(): return False
        d = pts[pts[:, 0] > 9]
        if (pts[far][:, 0] < 10).any() or (len(d) and s.g.blocked(d[:, 0], d[:, 1], d[:, 2] - 2.5, d[:, 2] + h + 3).any()): return False
        O = s.occ()
        for q in near: O = O[np.linalg.norm(O[:, :3] - np.array(q[:3]), axis=1) > q[3]]
        if not len(O) or not far.any(): return True
        q = pts[far]; dh = np.hypot(q[:, None, 0] - O[None, :, 0], q[:, None, 1] - O[None, :, 1]) - O[None, :, 4] - w; ov = (q[:, None, 2] - 1.6 < O[None, :, 2] + O[None, :, 3]) & (O[None, :, 2] - 1.6 < q[:, None, 2] + h); return not ((dh < 2.2) & ov).any()
    def occ(s):
        o = [np.array([[*p, q[3], q[2]] for p in line(q[0], q[1])]) for q in s.P] + [np.array([[*c, h, max(a, b)]]) for c, a, b, h in s.Rm] + [np.array([[x, y, z, 1., r] for z in np.arange(a, b, 1.)]) for x, y, a, b, r in s.Sh]; return np.concatenate(o) if o else np.zeros((0, 5))
    # ---- growing ----
    def node(s, p, lv): s.N.append(dict(p=np.array(p, float), lv=lv, dirs=[], room=None)); return len(s.N) - 1
    def link(s, a, b, w=1.3, h=2.7, style="set"):
        A, B = s.N[a], s.N[b]; d = B["p"] - A["p"]; an = np.arctan2(d[1], d[0]); A["dirs"].append(an); B["dirs"].append(an + np.pi); s.P.append((tuple(A["p"]), tuple(B["p"]), w, h)); s.E.append((a, b, style))
    def ok_dir(s, a, an, lim=.95): return all(abs((an - q + np.pi) % (2 * np.pi) - np.pi) > lim for q in s.N[a]["dirs"])
    def grow(s, lv, n, lmin=9, lmax=15, follow=.55, dz=.5, crack=0.):
        """n more passages on this level, each from an old node into free rock"""
        got = 0
        for _ in range(n * 60):
            if got == n: return
            c = [i for i, q in enumerate(s.N) if q["lv"] == lv and len(q["dirs"]) < 4 and q["room"] is None]; a = c[-1] if s.r.uniform() < follow else c[s.r.integers(len(c))]; an = s.r.uniform(-np.pi, np.pi); l = s.r.uniform(lmin, lmax); w, h, st = (1.3, 2.7, "set") if s.r.uniform() >= crack else (.82, 2.45, "crack")
            if not s.ok_dir(a, an): continue
            p0 = s.N[a]["p"]; p = p0 + [l * np.cos(an), l * np.sin(an), s.r.uniform(-dz, dz)]
            if s.clear(line(p0, p), h, w, [(*p0, 4.6)]): s.link(a, s.node(p, lv), w, h, st); got += 1
        raise Bad("no room to grow")
    def loops(s, lv, n):
        I = [i for i, q in enumerate(s.N) if q["lv"] == lv and q["room"] is None]; C = [(i, j) for i in I for j in I if i < j and 8 < np.linalg.norm(s.N[i]["p"] - s.N[j]["p"]) < 19 and (i, j) not in {(e[0], e[1]) for e in s.E}]
        for k in s.r.permutation(len(C)):
            if not n: return
            i, j = C[k]; a, b = s.N[i]["p"], s.N[j]["p"]; an = np.arctan2(*(b - a)[1::-1])
            if s.ok_dir(i, an) and s.ok_dir(j, an + np.pi) and s.clear(line(a, b), 2.7, 1.3, [(*a, 4.6), (*b, 4.6)]): s.link(i, j); n -= 1
    def down(s, lv, dz, new=None):
        """a sloping drift from level lv to a new node dz lower (new = its level) or to a node that is there"""
        for _ in range(500):
            c = [i for i, q in enumerate(s.N) if q["lv"] == lv and q["room"] is None and len(q["dirs"]) < 4]; a = c[s.r.integers(len(c))]; p0 = s.N[a]["p"]
            if new is not None: run = dz / np.tan(np.radians(s.r.uniform(21, 25))); an = s.r.uniform(-np.pi, np.pi); p = p0 + [run * np.cos(an), run * np.sin(an), -dz]; near = [(*p0, 4.8)]
            else:
                t = [i for i, q in enumerate(s.N) if q["lv"] == lv + 1 and q["room"] is None]; b = t[s.r.integers(len(t))]; p = s.N[b]["p"]; d = p - p0; run = np.hypot(d[0], d[1]); an = np.arctan2(d[1], d[0]); near = [(*p0, 4.8), (*p, 4.8)]
                if not 18 < np.degrees(np.arctan2(-d[2], run)) * 1.0 + 0 < 26 and not (run > 20 and -d[2] / run < .487): continue
                if not s.ok_dir(b, an + np.pi): continue
            if s.ok_dir(a, an) and s.clear(line(p0, p), 2.8, 1.35, near):
                if new is not None: b = s.node(p, new)
                s.link(a, b, 1.35, 2.8, "slope"); return b
        raise Bad("no way down")
    def drop(s, lv, dz):
        """a lift shaft from a node of level lv; the node under it starts the next level"""
        for i in s.r.permutation([i for i, q in enumerate(s.N) if q["lv"] == lv and q["p"][0] > 18 and q["room"] is None]):
            x, y, z = s.N[i]["p"]
            if s.clear([(x, y, z - k) for k in range(3, int(dz) + 1)], 1, 2.3, [(x, y, z, 2.5)]) and all(np.hypot(*(np.array(r[0])[:2] - [x, y])) > 6 for r in s.Rm): b = s.node((x, y, z - dz), lv + 1); s.Sh.append((x, y, z - dz, z + 2.6, 2.15)); s.shaft = (i, b); return b
        raise Bad("no shaft")
    def rooms(s, lv, n, big=1.):
        """rooms where passages end, and at the end of new short ones, until there are n of them"""
        r = s.r; size = lambda: (r.uniform(3.6, 5.4) * big, r.uniform(3.4, 4.8) * big, r.uniform(3.2, 4.4)); got = 0
        def fits(p, an, z, near):
            R = max(z[:2]); c = p + [np.cos(an) * R * .8, np.sin(an) * R * .8, 0]; return c if s.clear([c + [np.cos(a) * R * k, np.sin(a) * R * k, 0] for a in np.arange(0, 6.2, .5) for k in (0, .6, 1)], z[2], .3, near) else None
        def add(i, c, z, d): s.N[i]["room"] = len(s.Rm); s.Rm.append((tuple(c), *z)); s.room_in.append(d); s.room_lv.append(lv)
        for i in r.permutation([i for i, q in enumerate(s.N) if q["lv"] == lv and len(q["dirs"]) == 1 and i and q["room"] is None and i not in getattr(s, "shaft", ())]):
            if got == n: return
            q = s.N[i]; z = size(); d = q["dirs"][0]; c = fits(q["p"], d + np.pi, z, [(*q["p"], max(z[:2]) * 1.9)])
            if c is not None: add(i, c, z, d); got += 1
        for _ in range(250):
            if got == n: return
            I = [i for i, q in enumerate(s.N) if q["lv"] == lv and i and q["room"] is None and len(q["dirs"]) < 4]; a = I[r.integers(len(I))]; an = r.uniform(-np.pi, np.pi); l = r.uniform(5.5, 8); p0 = s.N[a]["p"]; p = p0 + [l * np.cos(an), l * np.sin(an), 0]; z = size()
            if not s.ok_dir(a, an) or not s.clear(line(p0, p), 2.7, 1.3, [(*p0, 4.6)]): continue
            c = fits(p, an, z, [(*p0, 3)])
            if c is not None: b = s.node(p, lv); s.link(a, b, 1.3, 2.7); add(b, c, z, an + np.pi); got += 1
        if got < n: raise Bad("too few rooms")
    # ---- the six kinds ----
    def layout(s):
        s.room_in, s.room_lv = [], []; st = s.sp["style"]; a = s.node((-6, 0, 0), 0); m = s.node((s.XE + 1.4, 0, 0), 0); b = s.node((s.XE + 11 + s.r.uniform(0, 4), 0, -1.9), 0); s.link(a, m, 1.95, 3.7, "main"); s.link(m, b, 1.5, 3.0, "main"); s.N[a]["dirs"] += [1.6, -1.6, 3.1]; s.N[m]["dirs"] += [1.6, -1.6]; G = s.grow
        if st == "quick": G(0, 6, 8, 12); s.rooms(0, 4)
        elif st == "deep": G(0, 8, crack=.15); s.drop(0, 11.5); G(1, 8, crack=.2); s.down(0, 11.5); s.loops(1, 1); s.down(1, 11.5, 2); G(2, 6); s.loops(2, 1); s.rooms(0, 3); s.rooms(1, 3); s.rooms(2, 2)
        elif st == "flooded":
            G(0, 7); s.rooms(0, 3); s.down(0, 9.5, 1); G(1, 6, 8, 12); s.loops(1, 1); s.up(1, 5.6); G(2, 2, 8, 11); s.rooms(1, 1, .9); s.rooms(2, 1); s.water = s.N[[i for i, q in enumerate(s.N) if q["lv"] == 1][0]]["p"][2] + 4.9
        elif st == "collapsed": G(0, 10, crack=.25); s.loops(0, 2); s.down(0, 8.5, 1); G(1, 9, crack=.25); s.loops(1, 1); s.rooms(0, 3); s.rooms(1, 4)
        elif st == "cavern": G(0, 6); s.down(0, 9, 1); G(1, 3); s.cavern(1); s.rooms(0, 3); s.rooms(1, 1)
        elif st == "maze": G(0, 22, 9, 12, .25, .3); s.loops(0, 9); s.down(0, 8.5, 1); G(1, 9, 9, 12, .3, .3); s.loops(1, 3); s.rooms(0, 3, .85); s.rooms(1, 2, .85)
        for i, k in enumerate(s.kinds * 2):
            if i < len(s.Rm): s.dress(i, k)
        s.trim()
    def up(s, lv, dz):
        """out of the water again on the far side of the flooded level: the new node is level lv + 1 (dry)"""
        c = [i for i, q in enumerate(s.N) if q["lv"] == lv and q["room"] is None and len(q["dirs"]) < 4][2:]
        for _ in range(400):
            a = c[s.r.integers(len(c))]; run = dz / np.tan(np.radians(s.r.uniform(22, 25))); an = s.r.uniform(-np.pi, np.pi); p0 = s.N[a]["p"]; p = p0 + [run * np.cos(an), run * np.sin(an), dz]
            if s.ok_dir(a, an) and s.clear(line(p0, p), 2.8, 1.35, [(*p0, 4.8)]): b = s.node(p, lv + 1); s.link(a, b, 1.35, 2.8, "slope"); return
        raise Bad("no way up")
    def cavern(s, lv):
        """a hall 7 m deeper than its door: a broken trestle over it to a store on the far side, a slope from its floor back up"""
        D = 7.0
        for i in s.r.permutation([i for i, q in enumerate(s.N) if q["lv"] == lv and len(q["dirs"]) == 1]):
            q = s.N[i]; an = q["dirs"][0] + np.pi; u = np.array([np.cos(an), np.sin(an), 0]); v = np.array([-u[1], u[0], 0]); L = 15.; c = q["p"] + u * (L - 1.0) - [0, 0, D]
            if not s.clear([c + u * a * np.cos(t) + v * a * np.sin(t) for t in np.arange(0, 6.2, .3) for a in (0, 5, 10, L)], 17, .3, [(*q["p"], 5)]): continue
            e0 = c + u * (L - 1.5) + [0, 0, D]; e1 = e0 + u * 8
            if not s.clear(line(e0, e1), 3.5, 3, [(*e0, 3)]): continue
            for sd in (1, -1):   # from the floor beside the trestle back up to a node of this level
                for j in [j for j, w in enumerate(s.N) if w["lv"] in (lv, lv - 1) and w["room"] is None and j != i]:
                    f = c + v * sd * (L * .93 + 1.6) - u * 3; t = s.N[j]["p"]; run = np.hypot(*(t - f)[:2]); ba = np.arctan2(*(f - t)[1::-1])
                    if (t[2] - f[2]) / run < .47 and run < 48 and (t - f) @ v * sd > 1 and s.ok_dir(j, ba, .8) and s.clear(line(f, t), 2.8, 1.35, [(*t, 4.8), (*f, 4)]):
                        s.Rm.append((tuple(c), L, L * .93, 17.)); s.room_in.append(q["dirs"][0]); s.room_lv.append(lv); q["room"] = len(s.Rm) - 1; s.P += [(tuple(e0), tuple(e1), 1.4, 2.8), (tuple(f - v * sd * 5), tuple(f), 1.5, 2.9), (tuple(f), tuple(t), 1.35, 2.8)]; s.N[j]["dirs"].append(ba); s.E += [(None, None, "bare")] * 3
                        e = q["p"] + u * 1.4; far = e0 + u * .3; span = np.linalg.norm(far - e); n = 6; pads = [e + u * span * k / n + v * s.r.uniform(-1.0, 1.0) * (0 < k < n) for k in range(n + 1)]; yaw = np.degrees(an)
                        for k, p in enumerate(pads): s.put("Trestle", p, yaw + s.r.uniform(-6, 6))
                        s.jump += [(pads[k], pads[k + 1]) for k in range(n)]; s.pads = pads; s.hide.append((e1 - u * .6 + v * .5, "past the broken trestle")); s.put("Chest", e1 - u * .3 - v * .6, yaw + 180); s.put("Crate", e1 - u * 1.6 + v * .95, yaw + 9); s.lamp(e1 - u * 1.5 - v * 1.1 + [0, 0, 1.6])
                        for k in range(5): a = s.r.uniform(0, 6.3); s.put("Heap" if k < 2 else "Boulder", c + (u * np.cos(a) + v * np.sin(a) * .8) * s.r.uniform(8.5, 11), s.r.uniform(0, 360))
                        s.put("Cart", c + u * 2 - v * 5 * sd, s.r.uniform(0, 360), roll=84, z=.45); s.hide.append((c - u * 6.5 - v * sd * 5.5, "on the cavern's floor")); [s.put("Stalactite", c + u * a + v * b + [0, 0, 15.2], 0) for a, b in s.r.uniform(-5, 5, (6, 2))]
                        for a, b, z in ((-8, 5, 9.5), (8, -5, 9.5), (0, 0, 4)): s.lamps.append((*(c + u * a + v * b + [0, 0, z]), 1.6, 0))
                        s.cav = len(s.Rm) - 1; return
        raise Bad("no cavern")
    def widen(s):
        """28 Dec 2026 (user: "hard to fit a person into"): the layouts stay, every passage behind the door grows to 3.5 x 3.4 m of rock, about 2.4 x 2.6 m between
        the timbers; cracks 2.8 x 3.0 (the collapsed mine's stay a squeeze, but one you fit through). A body is 0.78 x 1.72 m, and the camera follows behind it."""
        ruin = s.sp["style"] == "collapsed"; s.P = [q if i == 0 else (q[0], q[1], 1.4, 3.0) if e[2] == "crack" else (q[0], q[1], max(q[2], 1.75), max(q[3], 3.4)) for i, (q, e) in enumerate(zip(s.P, s.E))]
        for i, (a, b, w, h) in enumerate(s.P):   # a slope starts where the level passage's round end stops: before, that end cut 0.6 m of step into its foot
            a, b = np.array(a, float), np.array(b, float); d = b - a; run = np.hypot(*d[:2])
            if i and abs(d[2]) > .3 * run: u = np.append(d[:2] / run, 0) * w; s.P[i] = (tuple(a + u), tuple(b), w, h) if d[2] > 0 else (tuple(a), tuple(b - u), w, h)
    def ledges(s, c, r, z0, z1, keep, top, turn=None):
        """a way up a wall for anybody: stages 1.15 m apart at most, a quarter turn from one to the next. c, r = the shaft; keep = directions (rad) of the ways in at
        the bottom, which stay clear; top = direction of the way out at the top. -> the points from floor to floor"""
        n = int(np.ceil((z1 - z0) / 1.15)) - 1; h = (z1 - z0) / (n + 1); d = lambda a, b: abs((a - b + np.pi) % (2 * np.pi) - np.pi); best = None; c = np.array(c, float)
        for a0 in np.radians(np.arange(0, 360, 15)):
            for sg, t1 in ((1, 1), (-1, 1), (1, 2)):   # (two ways in, opposite each other: the first two ledges face each other between them)
                A = [a0 + sg * np.pi / 2 * (k + (t1 - 1) * (k > 0)) for k in range(n)]; bad = sum(max(0, 1.15 - d(a, q)) for k, a in enumerate(A) if h * (k + 1) < 3.1 for q in keep) * 9 + max(0, d(A[-1], top) - 1.75) * 9 + .1 * d(A[-1], top)
                if best is None or bad < best[0]: best = (bad, A)
        if best[0] > 1: raise Bad("no room for the ledges")
        P = [np.array([*(c[:2] + (r - .7) * np.array([np.cos(a), np.sin(a)])), z0 + h * (k + 1)]) for k, a in enumerate(best[1])]
        for a, p in zip(best[1], P): s.put("Stage", [*(c[:2] + r * np.array([np.cos(a), np.sin(a)])), p[2]], np.degrees(a))
        s.steps.append([[*c[:2], z0], *P, [*(c[:2] + (r + .9) * np.array([np.cos(top), np.sin(top)])), z1]])
    # ---- what stands in it ----
    def put(s, n, p, yaw=0, pitch=0, roll=0, sc=(1, 1, 1), z=0.): p = np.array(p, float) + [0, 0, z]; s.pl.append((n, *[round(float(q), 3) for q in (*p, yaw, pitch, roll, *sc)]))
    def lamp(s, p, power=1., sure=False):
        lit = s.r.uniform() < s.sp["lit"] or sure; s.put("Lantern" if lit else "LanternDead", p, s.r.uniform(0, 360))
        if lit: s.lamps.append((*np.array(p, float), power, 1))
    def dress(s, i, kind):
        c, sx, sy, h = s.Rm[i]; c = np.array(c)
        if i == getattr(s, "cav", None): return
        e = s.room_in[i]; A = e + np.pi + np.array([0, .75, -.75, 1.45, -1.45, 2.05, -2.05]); w = lambda k, m=1.0: c + [(sx - m) * np.cos(A[k]), (sy - m) * np.sin(A[k]), 0]; y = lambda k: np.degrees(A[k]); put, r = s.put, s.r; wet = s.water is not None and c[2] < s.water; spot = 0
        if wet: kind = "sunk"
        if kind == "bunks": put("Bunk", w(1, 1.15), y(1) + 90); put("Bunk", w(2, 1.15), y(2) + 90); put("Table", c, r.uniform(0, 180)); put("Stool", c + [.2, 1.15, 0]); put("Stool", c + [-.5, -1.1, 0]); put("Barrel", w(3)); put("Tools", w(4, .8), y(4))
        elif kind == "powder": [put("Barrel", w(k, 1.0) + [*r.uniform(-.1, .1, 2), 0], r.uniform(0, 90)) for k in (1, 2, 3, 4)]; put("Barrel", w(1, 1.75)); put("Crate", w(5, 1.), y(5)); put("Crate", w(2, 1.8), y(2) + 20); put("Grate", c - [np.cos(A[0]) * (sx - .3) - .45 * np.sin(e), np.sin(A[0]) * (sy - .3) + .45 * np.cos(e), 0], np.degrees(e))
        elif kind == "shop": put("Table", w(1, 1.2), y(1) + 90); put("Shelf", w(2, .9), y(2) + 90); put("Cart", w(3, 1.5), y(3) + 80); put("Tools", w(0, .8), y(0)); put("Rope", w(4)); put("Barrel", w(5))
        elif kind == "vein": [put("Ore_" + s.sp["ore"], w(k, .55), r.uniform(0, 360), sc=(1.3,) * 3) for k in (0, 1, 2, 3, 4)]; put("Tools", w(5, .9), y(5)); put("HeapLow", w(6, 1.2), r.uniform(0, 360)); put("Stalactite", c + [0, 0, h - .5])
        elif kind == "store": [put("Crate", w(k, 1.) + [*r.uniform(-.1, .1, 2), 0], y(k) + r.uniform(-15, 15)) for k in (1, 2, 3)]; put("Crate", w(1, 1.0) + [.05, .04, .715], y(1) + 33); put("CrateOpen", w(4), y(4)); put("Shelf", w(5, .9), y(5) + 90); put("Barrel", w(6))
        elif kind == "office": put("Table", w(1, 1.5), y(1) + 90); put("Stool", w(1, 2.4)); put("Safe", w(2, .9), y(2) + 180); put("Shelf", w(3, .9), y(3) + 90); put("Chest", w(4), y(4) + 90)
        elif kind == "pump": put("Pump", w(1, 1.3), y(1)); put("Pump", w(2, 1.3), y(2)); put("Barrel", w(3)); put("Rope", w(4)); put("HeapLow", w(5, 1.2))
        elif kind == "mushrooms": [put("Mushrooms", w(k, 1.) , r.uniform(0, 360), sc=(q,) * 3) for k, q in ((1, 1.3), (2, 1.), (3, 1.5), (5, .8), (6, 1.1))]; [put("Stalactite", c + [*r.uniform(-1.5, 1.5, 2), h - .45]) for _ in range(2)]; s.lamps.append((*(c + [0, 0, .9]), .8, 2))
        elif kind == "grave": put("Skeleton", w(0, 1.0), y(0) + 180); put("LanternDead", w(0, 1.2) + [.6, .5, .22]); put("Chest", w(1), y(1) + 90); put("Fallen", w(3, 1.4), y(3)); put("HeapLow", w(4, 1.2))
        elif kind == "sunk": put("Chest", w(1), y(1) + 90); put("Barrel", w(2), roll=84, z=.33); put("Fallen", w(4, 1.3), y(4)); put("Skeleton", w(3), y(3) + 180)
        if not wet and kind != "mushrooms": s.lamp(w(6, .45) + [0, 0, 1.75], 1.1)
        name = dict(bunks="beside the bunks", powder="behind the barrels", shop="in the workshop", vein="at the ore vein", store="behind the crates", office="in the foreman's office", pump="by the pumps", mushrooms="among the mushrooms", grave="with the dead miner", sunk="in a drowned room")[kind]; s.hide.append((w(0, 1.9), name))
    def trim(s):
        """timber, rails, lanterns, fallen rock along the passages"""
        n0 = len(s.pl); s.clutter = set(); s.widen(); ruin = s.sp["style"] == "collapsed"; sets = ["Set", "SetOld", "SetBroken"]; pw = dict(collapsed=(.05, .55, .4), quick=(.8, .2, 0), maze=(.3, .6, .1)).get(s.sp["style"], (.5, .4, .1))
        for (a, b, w, h), (i, j, st) in zip(s.P, s.E):
            a, b = np.array(a), np.array(b); l = np.linalg.norm(b - a); d = (b - a) / l; q = np.array([-d[1], d[0], 0]) / np.hypot(*d[:2]); yaw, pit = np.degrees(np.arctan2(d[1], d[0])), np.degrees(np.arcsin(d[2])); inroom = lambda p: any(np.hypot((p[0] - r[0][0]) / r[1], (p[1] - r[0][1]) / r[2]) < 1.05 and abs(p[2] - r[0][2]) < 8 for r in s.Rm) or any(np.hypot(p[0] - x, p[1] - y) < r + .5 and z0 - 1 < p[2] < z1 for x, y, z0, z1, r in s.Sh); dry = lambda p: s.water is None or p[2] > s.water
            if i == 0: continue   # the porch has its own timber and its own lantern
            t0 = 1.2 if i == 1 else 2.0
            if st in ("set", "main", "slope"):
                for t in np.arange(t0, l - 1.6, 2.6 if st != "slope" else 3.2):
                    p = a + d * t
                    if inroom(p) or inroom(p + d * 2): continue
                    s.put(sets[s.r.choice(3, p=pw)], p, yaw, pit, sc=(1, (w - .02) / 1.3, h / 2.7 * .98), z=0)
                if (st == "main" or s.r.uniform() < (.45 if not ruin else .15)) and st != "slope":
                    [s.put("Rail", a + d * t, yaw, pit) for t in np.arange(max(t0 - 3, 1.5), l - 3.2, 2.4) if not inroom(a + d * t) and not inroom(a + d * (t + 2.4))]
                    if s.r.uniform() < .6 and l > 11 and w >= 1.3: p = a + d * min(l * .6, l - 5) - q * .62; p, k0 = p - q * .45, round((min(l * .6, l - 5) - t0) / 2.6 - .5); p = p + d * (t0 + 2.6 * (k0 + .5) - min(l * .6, l - 5)); s.put("CartOre" if s.r.uniform() < .5 else "Cart", p, yaw + s.r.uniform(-6, 6), pit); s.narrow = True
                p = a + d * l * (.5 if i else .72) + q * (w - .3) + [0, 0, 1.75]
                if dry(p) and not inroom(p) and (st != "set" or s.r.uniform() < .6): s.lamp(p, sure=i == 1)   # the first one inside always burns: something to walk towards
            elif st == "crack" and s.r.uniform() < .5: s.put("Stalactite", a + d * l * .5 + q * .3 + [0, 0, h - .1])
        for i, n in enumerate(s.N):   # dead ends without a room: the roof came down, or bare ore
            if len(n["dirs"]) == 1 and n["room"] is None and i not in getattr(s, "shaft", ()):
                u = -np.array([np.cos(n["dirs"][0]), np.sin(n["dirs"][0]), 0]); wet = not (s.water is None or n["p"][2] > s.water)
                if s.r.uniform() < .55 or ruin: s.put("Heap", n["p"] + u * .9, s.r.uniform(0, 360)); s.put("Fallen", n["p"] - u * 1.3 + np.array([-u[1], u[0], 0]) * 1.25, np.degrees(np.arctan2(u[1], u[0])) - 32 + s.r.uniform(0, 360) * .02) if s.r.uniform() < .5 else None; s.hide.append((n["p"] - u * 1.9, "at a rock fall"))
                else: s.put("Ore_" + s.sp["ore"], n["p"] + u * .7, s.r.uniform(0, 360), sc=(1.2,) * 3); s.put("Tools", n["p"] - np.array([-u[1], u[0], 0]) * .8, s.r.uniform(0, 360)); s.hide.append((n["p"] - u * .8, "at a dead end"))
            elif len(n["dirs"]) >= 3 and i > 1 and s.r.uniform() < .45: s.put(["Barrel", "Crate", "Rope", "Boulder"][s.r.integers(4)], n["p"] + corner(n["dirs"]) + [*(s.r.uniform(-.5, .5, 2) * .2), 0], s.r.uniform(0, 360), sc=(.8,) * 3); s.clutter.add(s.pl[-1])   # save() / pool.build() leave these out (they narrowed the junction); still drawn here, so no layout re-rolls
        if hasattr(s, "shaft"):
            p, q = s.N[s.shaft[0]]["p"], s.N[s.shaft[1]]["p"]; yw = np.degrees(s.N[s.shaft[0]]["dirs"][0]) + 90; s.put("Winder", p, yw); s.put("Cage", (p + q) / 2 + [.3, .2, 0], yw + 20, 8, 6)
            for k in range(int((p[2] - q[2]) // 3.1)): s.put("Ladder", q + [0, 0, 3.1 * k], yw + 90) if False else None
        s.lamps.append((s.XF - .75, 1.5, 2.45, .4, 1)); s.put("Lantern", (s.XF - .75, 1.5, 2.45), 0)   # one lantern always burns at the front
        def post(q):   # a post of this frame stands in the mouth of another passage
            c, y = np.array(q[1:4]), np.radians(q[4]); v = np.array([-np.sin(y), np.cos(y), 0]) * 1.3 * q[8]
            for a, e, w, _ in s.P[1:]:
                a, e = np.array(a, float), np.array(e, float); u = (e - a) / np.linalg.norm(e - a)
                if abs(u[0] * np.sin(y) - u[1] * np.cos(y)) < .25: continue   # its own passage, or one straight on
                for k in (c + v, c - v):
                    t = np.clip((k - a) @ u, 0, np.linalg.norm(e - a)); g = k - a - u * t
                    if np.hypot(*g[:2]) < 1. and abs(g[2]) < 1.5: return True
            return False
        s.pl[n0:] = [q for q in s.pl[n0:] if not (q[0].startswith("Set") and post(q))]
    # ---- rock ----
    def field(s):
        ax = [np.arange(a, b + ST / 2, ST, dtype=np.float32) for a, b in zip(LO, HI)]; D = np.full([len(a) for a in ax], 2.5, np.float32)
        def put(f, lo, hi):
            i = [slice(max(0, int((l - o) / ST) - 5), max(1, int((h - o) / ST) + 7)) for l, h, o in zip(lo, hi, LO)]; X, Y, Z = np.meshgrid(*[a[k] for a, k in zip(ax, i)], indexing="ij"); D[tuple(i)] = np.minimum(D[tuple(i)], f(X, Y, Z))
        for a, b, w, h in s.P: put(lambda X, Y, Z: seg(X, Y, Z, a, b, w, h), np.minimum(a, b) - [w, w, 0], np.maximum(a, b) + [w, w, h])
        for c, x, y, h in s.Rm: put(lambda X, Y, Z: room(X, Y, Z, c, x, y, h), np.array(c) - [x, y, 0], np.array(c) + [x, y, h])
        for x, y, z0, z1, r in s.Sh: put(lambda X, Y, Z: shaft(X, Y, Z, x, y, z0, z1, r), (x - r, y - r, z0), (x + r, y + r, z1))
        X, Y, Z = np.meshgrid(*ax, indexing="ij", sparse=True); X, Y, Z = np.broadcast_arrays(X, Y, Z); near = np.abs(D) < 2.4; q = [a[near] for a in (X, Y, Z)]; D = D.copy(); up = np.gradient(D, ST, axis=2)[near] < -.6
        # the floor stays flat enough to walk on: rough rock on walls and roof only
        n = .26 * noise(*q, 2.1, s.sp["seed"]) + .14 * noise(*q, .9, s.sp["seed"] + 1); n *= np.clip((q[0] - s.XE) / 3, .25, 1); D[near] += np.where(up, .10 * n, np.clip(n, -.45, .38)) + np.where(up, 0, .03); s.D = D; return D
    def at(s, p, order=1): return map_coordinates(s.D, ((np.asarray(p, float) - LO) / ST).T, order=order, mode="nearest")
    def shell(s):
        ax = [np.arange(a, b + ST / 2, ST, dtype=np.float32) for a, b in zip(LO, HI)]; k0 = int(round((s.SH - LO[0]) / ST)); s.SH = float(ax[0][k0])   # open at a plane of the grid: a clean edge
        v, t, _, _ = marching_cubes(s.D[k0:], 0, spacing=(ST,) * 3); v = v + LO + [k0 * ST, 0, 0]; p = v[t]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; f = s.at(p.mean(1) + n * .3) > 0; t = t[:, ::-1] if f.mean() > .5 else t
        from scipy.sparse.csgraph import connected_components
        g = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(len(v),) * 2); _, L = connected_components(g, directed=False); big = np.bincount(L[t[:, 0]]).argmax(); t = t[L[t[:, 0]] == big]; u, i = np.unique(t, return_inverse=True); v, t = v[u], i.reshape(-1, 3)
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); k, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); rim = k[c == 1]; assert (c <= 2).all() and len(rim) > 8 and v[rim.ravel()][:, 0].max() < s.SH + .1, ("the shell must be open only at the door", len(rim), v[rim.ravel()].max(0) if len(rim) else 0)
        nx = {}; [nx.setdefault(a, []).append(b) or nx.setdefault(b, []).append(a) for a, b in rim.tolist()]; assert all(len(q) == 2 for q in nx.values()), "the door's rim forks"; loop = [rim[0][0], nx[rim[0][0]][0]]
        while True:
            a = [q for q in nx[loop[-1]] if q != loop[-2]][0]
            if a == loop[0]: break
            loop.append(a)
        if len(loop) != len(nx): raise Bad("a passage comes back out beside the door")
        s.v, s.t, s.rim = v, t, v[loop]; s.rim_i = np.array(loop)
    # ---- the rules ----
    def check(s):
        D, L = s.D, s.water if s.water is not None else -1e9; air = D < 0; nx, ny, nz = D.shape; z = LO[2] + ST * np.arange(nz)
        st = air[:, :, 1:] & ~air[:, :, :-1]; I, J, K = np.where(st); K = K + 1; d1, d0 = D[I, J, K], D[I, J, K - 1]; zf = z[K] - ST * d1 / (d1 - d0); en = ~air; en[:, :, -1] = True; top = np.full(len(I), 0.); ce = np.zeros(len(I), int)
        nxt = np.full((nx, ny), nz - 1); col = {}
        for k in range(nz - 1, -1, -1): m = K == k; ce[m] = nxt[I[m], J[m]]; b = ~air[:, :, k]; nxt[b] = k
        d1, d0 = D[I, J, np.maximum(ce - 1, 0)], D[I, J, ce]; top = z[ce] - ST * d0 / (d0 - d1 + 1e-9); x, y = LO[0] + ST * I, LO[1] + ST * J; sub = zf + .9 < L; h = top - zf; wide = s.at(np.stack([x, y, zf + 1.0], 1)) < -.36; ok = (h > 2.05) & wide; ok |= sub & (h > 1.2) & (s.at(np.stack([x, y, zf + .7], 1)) < -.3)
        for n, px, py, pz, yw, pt, rl, sx, sy, sz in s.pl:   # solid pieces in the way
            if parts.FLAGS[n] == 3 or n in ("Set", "SetOld", "SetBroken", "Rail", "Trestle", "Portal", "Winder", "Cage", "Stage"): continue
            V = SIZE[n]; R = rot(yw, 0, 0); loc = np.stack([x - px, y - py, 0 * x], 1) @ R; ok &= ~((np.abs(loc[:, 0] - V[0]) < V[2] * sx + .38) & (np.abs(loc[:, 1] - V[1]) < V[3] * sy + .38) & (np.abs(zf - pz) < 1.2))
        idx = -np.ones((nx, ny, 6), int); cnt = np.zeros((nx, ny), int); g = np.where(ok)[0]
        for q in g:
            c = cnt[I[q], J[q]]
            if c < 6: idx[I[q], J[q], c] = q; cnt[I[q], J[q]] += 1
        A, B, Wt = [], [], []
        for di, dj in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            i, j = I[g] + di, J[g] + dj; m = (i >= 0) & (i < nx) & (j >= 0) & (j < ny); q, i, j = g[m], i[m], j[m]; dd = ST * np.hypot(di, dj)
            for c in range(6):
                r = idx[i, j, c]; e = r >= 0; a, b = q[e], r[e]; body = (zf[b] < zf[a] + 1.0) & (top[b] > zf[a] + 1.9); walk = body & (zf[b] - zf[a] < .46 * max(1, dd / ST)) & ~sub[a]; swim = (sub[a] | sub[b]) & (np.minimum(top[a], top[b]) - np.maximum(zf[a], zf[b]) > 1.0) & ((zf[b] < L + .3) | (zf[b] - zf[a] < .5)); m2 = walk | swim; A.append(a[m2]); B.append(b[m2]); Wt.append(np.full(m2.sum(), dd))
        n = len(I); pos = np.stack([x, y, zf], 1); extra = []
        if s.jump:   # the trestle's pads: nodes of their own, joined by jumps and to the floors at both ends; falling off is allowed
            pads = np.array(s.pads); m = len(pads); pos = np.concatenate([pos, pads]); gap = [np.linalg.norm(b - a) - 1.8 for a, b in s.jump]
            if max(gap) > 4.2 or min(gap) < 1.2 or max(abs(b[2] - a[2]) for a, b in s.jump) > 1.2: raise Bad("jump gaps %s" % np.round(gap, 1))
            s.gaps = gap; A.append(n + np.arange(m - 1)); B.append(n + np.arange(1, m)); A.append(n + np.arange(1, m)); B.append(n + np.arange(m - 1)); Wt += [np.full(m - 1, 3.)] * 2
            for k in range(m): q = g[(np.hypot(*(pos[g] - pads[k]).T[:2]) < 1.7) & (np.abs(zf[g] - pads[k][2]) < .5)]; A += [q, np.full(len(q), n + k)]; B += [np.full(len(q), n + k), q]; Wt += [np.ones(len(q))] * 2
            n += m
        for p0, p1, l in getattr(s, "rope", ()):   # pool.py: where only a winch rope gets you up, down or across (both ways)
            q0, q1 = [g[(np.hypot(*(pos[g] - np.array(p)).T[:2]) < 2.2) & (np.abs(zf[g] - p[2]) < .7)][:12] for p in (p0, p1)]
            if not len(q0) or not len(q1): raise Bad("a rope's end has no floor")
            i, j = [q.ravel() for q in np.meshgrid(q0, q1)]; A += [i, j]; B += [j, i]; Wt += [np.full(len(i), 3. * l)] * 2
        s.graph = [np.concatenate(q) for q in (A, B, Wt)] + [n]
        G = coo_matrix((np.concatenate(Wt), (np.concatenate(A), np.concatenate(B))), shape=(n, n)).tocsr(); start = g[np.argmin(np.linalg.norm(pos[g] - [3, 0, 0], axis=1))]; go = np.zeros(n, bool); go[breadth_first_order(G, start, return_predecessors=False)] = True; back = np.zeros(n, bool); back[breadth_first_order(G.T.tocsr(), start, return_predecessors=False)] = True; good = go & back; keep = []
        for p, name in s.hide:
            m = np.where(good & (np.hypot(*(pos - p).T[:2]) < 2.2) & (np.abs(pos[:, 2] - p[2]) < 1.0))[0]
            if len(m): q = m[np.argmin(np.linalg.norm(pos[m] - p, axis=1))]; keep.append((np.array([*pos[q][:2], pos[q][2]]), name, q))
        if len(keep) < max(5, len(s.hide) - 2): raise Bad("cannot reach " + ", ".join(sorted({n_ for p, n_ in s.hide} - {q[1] for q in keep})))
        for r in s.Rm:
            if not good[np.hypot(*(pos - np.array(r[0])).T[:2]) < 2.5].any(): raise Bad("a room is cut off")
        s.hide = [(p, n_) for p, n_, _ in keep]; dist, pre = dijkstra(G, indices=start, return_predecessors=True); s.walk = [float(dist[q]) for _, _, q in keep]; s.path = set()
        for _, _, q in keep:
            while q >= 0 and q != start: s.path.add(int(q)); q = pre[q]
        s.path = np.array([[*pos[q], float(q < len(sub) and sub[q])] for q in s.path if q < len(sub)])   # the ways in, without the trestle's pads
        if s.water is not None:   # metres of swimming to the nearest air
            w = np.zeros(n, bool); w[:len(sub)] = zf + 1.9 < L; w &= ~(np.r_[top, np.zeros(n - len(top))] > L + .4); dry = np.where(good & ~w)[0]; src = dijkstra(G, indices=dry, min_only=True) if len(dry) else np.full(n, 1e9); worst = src[good & w].max() if (good & w).any() else 0; s.swim = float(worst); hw = max(float(src[q]) for _, _, q in keep)
            if hw > SWIM or not (good & w).sum() > 60: raise Bad("a dive of %.0f m" % hw)
            s.deep = hw
        # no other ground of the level inside the hollow (the door's own face excepted)
        Z = s.g.Z; i, j, k = np.where(~np.isnan(Z)); p = np.stack([i + s.g.x0, j + s.g.y0, Z[i, j, k]], 1).astype(float); m = ((p > LO) & (p < HI)).all(1) & (p[:, 0] > 9); bad = s.at(p[m]) < 1.0
        if bad.any(): raise Bad("ground in the mine at %s" % p[m][bad][0].round())
        s.good, s.pos, s.start = good, pos, start
def corner(dirs, r=1.25):
    a = np.sort(np.mod(dirs, 2 * np.pi)); g = np.diff(np.r_[a, a[0] + 2 * np.pi]); m = a[g.argmax()] + g.max() / 2; return np.array([r * np.cos(m), r * np.sin(m), 0])
def line(a, b): a, b = np.asarray(a, float), np.asarray(b, float); n = max(1, int(np.linalg.norm(b - a))); return a + (b - a) * np.linspace(0, 1, n + 1)[:, None]
SIZE = {}
for _n, _S in parts.PARTS.items(): _V = np.concatenate(_S.v); SIZE[_n] = (*((_V.max(0) + _V.min(0)) / 2)[:2], *((_V.max(0) - _V.min(0)) / 2)[:2])
SIZE["Heap"] = (0, 0, 1.9, 1.9)
def colours(m):
    v, t = m.v, m.t; p = v[t]; c = p.mean(1); n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; col = np.where((n[:, 2] > .7)[:, None], m.sp["floor"], m.sp["rock"]) * (1 + .13 * np.sin(c[:, 2:] * 2.2 + c[:, :1] * .3) + .10 * noise(*c.T, 5, 3)[:, None])
    vein = (noise(*c.T, 3.4, m.sp["seed"] + 7) > 1.35) & (n[:, 2] < .7); col[vein] = .55 * col[vein] + .45 * np.array(parts.ORES[m.sp["ore"]]) * .8; return np.clip(col * np.random.default_rng(5).uniform(.92, 1.06, (len(t), 1)), 0, 1)
def build(spec, T, own, sites):
    site = dict(sites[spec["site"]]); d = np.append(np.array(site["inward"]) / np.linalg.norm(site["inward"]), 0); g = Ground(T, own, site)   # (find_doors.py: the hillside is one plane there)
    q = np.array([(x, y, min((z for z in g.Z[int(x - g.x0), int(y - g.y0)] if z == z), key=lambda z: abs(z - x * np.tan(np.radians(site["slope"]))))) for x in range(-6, 10) for y in range(-4, 5)]); M = np.c_[np.ones(len(q)), q[:, :2]]; f = np.linalg.lstsq(M, q[:, 2], rcond=None)[0]; assert np.abs(M @ f - q[:, 2]).max() < .1 and abs(f[0]) < .1 and abs(f[2]) < .03, (spec["id"], "the hillside is not one plane", f)
    g.face = f; spec["p"], spec["yaw"], spec["hill"], spec["mesh"] = site["p"], float(np.degrees(np.arctan2(d[1], d[0]))), site["hill"], site["mesh"]; why = {}
    for k in range(spec.get("at", 0), 400):   # at = the attempt whose layout ships since 27 Dec
        m = Mine(spec, g, k); m.XF, m.XE, m.SH = porch.dims(f[1])
        try: m.layout(); m.field(); m.check(); m.shell()
        except Bad as e: w = str(e).split(" at ")[0].lstrip("only 0123456789"); why[w] = why.get(w, 0) + 1; continue
        break
    else: raise SystemExit("%s: no layout in 400 attempts %s" % (spec["id"], why))
    print("%s: attempt %d, %d passages, %d rooms, %d m of passage, %d pieces, %d hiding places (%.0f-%.0f m walk), %d lamps, shell %d tris%s%s; thrown away %s" % (spec["id"], k, len(m.P), len(m.Rm), sum(np.linalg.norm(np.subtract(q[1], q[0])) for q in m.P), len(m.pl), len(m.hide), min(m.walk), max(m.walk), len(m.lamps), len(m.t), ", longest dive %.0f m" % m.deep if m.water is not None else "", ", jumps %.1f-%.1f m" % (min(m.gaps), max(m.gaps)) if m.jump else "", why), flush=True); return m
def assemble(pl):
    """the solid pieces where they stand, one triangle soup"""
    V, T, n = [], [], 0
    for q in pl:
        if parts.FLAGS[q[0]] == 3: continue
        S = parts.PARTS[q[0]]; v = np.concatenate(S.v) * q[7:10] @ rot(*q[4:7]).T + q[1:4]; V.append(v); T.append(np.concatenate(S.t) + n); n += len(v)
    return np.concatenate(V), np.concatenate(T)
def save(m):
    m.pl = [q for q in m.pl if q not in m.clutter and q[0] != "Fallen"]   # (28 Dec, user: no log across the way, anywhere)
    pv, pt = assemble(m.pl); b = parts.coplanar(pv, pt, .002, .02); assert len(b) < 3, ("pieces in one plane", b[:6])
    pv, pt = assemble([q for q in m.pl if not q[0].startswith(("Set", "Rail", "Winder"))]); s = m.sp; np.savez_compressed(f"{W}/{s['id']}.npz", v=m.v, t=m.t, c=colours(m), rim=m.rim, rim_i=m.rim_i, path=m.path, pv=pv, pt=pt); json.dump(dict(spec=s, face=list(m.g.face), P=m.P, Rm=m.Rm, Sh=m.Sh, water=m.water, pl=m.pl, steps=[[[float(x) for x in p] for p in q] for q in m.steps], lamps=[[float(q) for q in l] for l in m.lamps], hide=[[*map(float, p), n] for p, n in m.hide], walk=m.walk), open(f"{W}/{s['id']}.json", "w"), default=float)
if __name__ == "__main__":
    from find_mines import world
    T, own, _, lab = world(); sites = json.load(open(H + "/doors.json"))
    for sp in MINES:
        if len(sys.argv) < 2 or sp["id"] in sys.argv[1:]: save(build(sp, T, own, sites))
