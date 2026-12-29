"""tun.py (27 Dec 2026): the drivable mountain tunnels, from ../sites2/network.json + work/tunnels/layout.json (tunnels.py, user-approved) to what ships.
    python tun.py [seed]   -> work/tun/net.npz + net.json, out_*.npz (metres, local to each section) and hill copies; then tun_pack.py
Editor metres everywhere. One hollow = the smallest of all pieces (bores by nearest centre-line sample, halls, cracks, shafts), meshed on ONE global
grid in sections, each triangle owned by the section of the piece it belongs to: neighbours meet edge for edge. The mouths are true booleans: the
rock ends exactly on the hillside, the hillside exactly on the rock, and the floor passes through the ground 35 cm in front of the hill."""
import os, sys, json; import numpy as np; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d; from skimage.measure import marching_cubes
from kit import Scene, seg, shaft, room, noise, rot; from find_mines import world, hits, xf
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/tun"; os.makedirs(W, exist_ok=True); ST = .75; LONG = 128.; BW, BH = 4.5, 6.
NET = json.load(open(H + "/../sites2/network.json")); LAY = json.load(open(H + "/../sites2/work/tunnels/layout.json")); T, OWN, _, LAB = world(); lo, hi = T.min(1), T.max(1)
def near(x0, x1, y0, y1): return np.where((lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 1] < y1) & (hi[:, 1] > y0))[0]
def column(x, y, idx=None):
    m = near(x, x, y, y) if idx is None else idx; return 900 - hits(T[m], np.array([x, y, 900.]), np.array([0, 0, -1.]), 1100)[0]
class Tops:
    """the hill's outer surface on a 2 m grid (max of every surface), for "is this under the hill" """
    def __init__(s, x0, x1, y0, y1, st=2.):
        s.o, s.st = np.array([x0, y0]), st; nx, ny = int((x1 - x0) / st) + 2, int((y1 - y0) / st) + 2; s.Z = np.full((nx, ny), -99.)
        for i in near(x0, x1, y0, y1):
            q = T[i]; a = np.maximum(np.ceil((q.min(0)[:2] - s.o) / st).astype(int), 0); b = np.minimum(np.floor((q.max(0)[:2] - s.o) / st).astype(int), [nx - 1, ny - 1])
            if (b < a).any(): continue
            X, Y = np.meshgrid(np.arange(a[0], b[0] + 1), np.arange(a[1], b[1] + 1), indexing="ij"); u, v = q[1] - q[0], q[2] - q[0]; D = u[0] * v[1] - u[1] * v[0]
            if abs(D) < 1e-9: continue
            x, y = X * st + s.o[0] - q[0][0], Y * st + s.o[1] - q[0][1]; f, g = (x * v[1] - y * v[0]) / D, (u[0] * y - u[1] * x) / D; k = (f >= -1e-6) & (g >= -1e-6) & (f + g <= 1 + 1e-6); np.maximum.at(s.Z, (X[k], Y[k]), (q[0][2] + f * u[2] + g * v[2])[k])
    def __call__(s, x, y): i = np.clip(((np.stack([x, y], -1) - s.o) / s.st).round().astype(int), 0, np.array(s.Z.shape) - 1); return s.Z[i[..., 0], i[..., 1]]
# ---- centre lines, one sample a metre ----
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def resample(P, st=1.):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; u = np.arange(0, s[-1] + st / 2, st); return np.stack([np.interp(u, s, P[:, i]) for i in range(3)], 1), u
class Line:
    def __init__(s, P, mouths, end_open=False):
        """P = floor points; mouths: 1 = this end opens in a hillside, 2 = in the old tunnel's wall, 0 = joins another line (start, end)"""
        d0, d1 = P[0] - P[3], P[-1] - P[-4]; ext = lambda p, d, n: p + (d * [1, 1, 0] / np.hypot(*d[:2]))[None] * np.arange(1, n + 1)[:, None]
        if mouths[0]: P = np.r_[ext(P[0], d0, 9)[::-1], P]
        if mouths[1]: P = np.r_[P, ext(P[-1], d1, 12)]
        s.P, s.u = resample(P); s.mouths = mouths; t = np.gradient(s.P, axis=0); t[:, :2] = gaussian_filter1d(t[:, :2], 1.5, axis=0, mode="nearest"); s.t = t[:, :2] / np.hypot(*t[:, :2].T)[:, None]; s.n = np.stack([-s.t[:, 1], s.t[:, 0]], 1); s.g = np.gradient(s.P[:, 2]); s.w = np.full((len(s.P), 2), BW); s.h = np.full(len(s.P), BH); s.dip = np.zeros(len(s.P)); s.mouth = []; s.join = None; s.tree = cKDTree(s.P + [0, 0, 1.5]); s.sec = np.zeros(len(s.P), int)
    def frame(s, Q):
        i = s.tree.query(Q)[1]; r = Q - s.P[i]; a = np.einsum("ij,ij->i", r[:, :2], s.t[i]); l = np.einsum("ij,ij->i", r[:, :2], s.n[i]); u = np.clip(s.u[i] + a, 0, s.u[-1]); return i, a, l, u, np.interp(u, s.u, s.P[:, 2])
    def __call__(s, Q):
        i, a, l, u, F = s.frame(Q); F = F - np.interp(u, s.u, s.dip)
        for m in s.mouth: F = m.floor(u, l, F)
        if s.join: k = smooth((u - s.u[-1] + 15) / 8); F = F * (1 - k) + s.join.frame(Q)[4] * k   # its last metres lie on the other tunnel's floor
        k = lambda A: np.interp(u, s.u, A); w = np.where(l > 0, k(s.w[:, 1]), k(s.w[:, 0])); h = k(s.h) + k(s.dip); z = Q[:, 2] - F; wall = np.hypot(l / w, np.maximum(z - h * .45, 0) / (h * .55)) * w - w; end = np.where(i == 0, -a, np.where(i == len(s.P) - 1, a, -9)); wall = np.maximum(wall, end); return np.maximum(-z, wall), -z >= wall, i, u
class Mouth:
    """where a line comes out: s0 = its u at the hill's foot, sign +1 = the line runs inward from it"""
    def __init__(s, line, u0, sign, wall=None):
        s.l, s.u0, s.sg = line, u0, sign; j = int(round(u0)); s.p = line.P[j].copy(); s.d = np.append(line.t[j] * sign, 0); s.q = np.array([-s.d[1], s.d[0], 0]); s.idx = near(s.p[0] - 40, s.p[0] + 40, s.p[1] - 40, s.p[1] + 40); s.idx = s.idx[(hi[s.idx, 2] > s.p[2] - 15) & (lo[s.idx, 2] < s.p[2] + 85)]; s.x = np.arange(-9, 20.1, .5); s.y = np.arange(-7, 7.1, 1.); s.wall = wall
        s.G = np.array([[s.ground(x, y) for y in s.y] for x in s.x]); X, Y = np.meshgrid(s.x, s.y, indexing="ij"); M = np.stack([X, Y, X * 0 + 1], -1); u = (X < -4.5) & (np.abs(Y) < 1.5) & (np.abs(s.G - np.median(s.G[:6, 6:9])) < .8)
        for _ in range(8): f = np.linalg.lstsq(M[u], s.G[u], rcond=None)[0]; u = (X < 0) & (np.abs(s.G - M @ f) < .3) & (np.abs(Y) < 5)   # the ground's own plane; what stands over it is the hill
        pl = M @ f; hill = s.G > pl + .35; first = [s.x[np.argmax(hill[:, j])] if hill[:, j].any() else 9. for j in range(len(s.y))]; s.x0 = float(np.clip(min(first[3:12]), -6, 1)); s.cross = s.x0 - .6; ok = np.minimum.accumulate(~hill, 0)
        s.F = np.where(ok & (np.abs(s.G - pl) < .5), s.G, (M * [0, 1, 1] + [1, 0, 0] * np.minimum(X, s.x0 + 1)[..., None]) @ f + .1) + np.interp(s.x - s.x0, [-7, -2.4, 0], [-.25, -.15, .05])[:, None]
        print("mouth at", s.p.round(1), "hill starts at x %.1f..%.1f, ground slopes %.0f%% across, %.0f%% along" % (min(first[3:12]), max(first[3:12]), 100 * f[1], 100 * f[0]), flush=True)
    def ground(s, x, y):
        """what you drive on out there (old tunnel: its floor plate, the lowest surface near our own floor)"""
        p = s.p + s.d * x + s.q * y; z = column(p[0], p[1], s.idx); z = z[np.abs(z - s.p[2]) < (1.2 if s.wall else 40)]; return (z.max() if len(z) else s.p[2]) if not s.wall else (z[np.abs(z - s.p[2] - .4).argmin()] if len(z) else s.p[2] + .3)
    def local(s, Q): r = Q - s.p; return r @ s.d, r @ s.q
    def floor(s, u, l, F):
        x = (u - s.u0) * s.sg; m = (x > -10) & (x < 23)
        if not m.any(): return F
        from scipy.ndimage import map_coordinates
        G = map_coordinates(s.F, [np.clip((x[m] + 9) / .5, 0, len(s.x) - 1), np.clip(l[m] * s.sg + 7, 0, 14)], order=1); k = smooth((x[m] - 2) / 20); F = F.copy(); F[m] = G * (1 - k) + F[m] * k; return F
    def outside(s, Q):
        """> 0 = this point of our rock is still under the hill (kept)"""
        x, y = s.local(Q); f = np.full(len(Q), 9.); m = (x > -14) & (x < 26) & (np.abs(y) < 9.5) & (np.abs(Q[:, 2] - s.p[2]) < 16)
        for i in np.where(m)[0]:
            if s.wall: a = hits(T[s.idx], s.p + s.d * 6 + s.q * y[i] + [0, 0, Q[i, 2] - s.p[2]], -s.d, 40)[0]; a = [6 - q for q in a if s.wall_ok(6 - q)]; f[i] = x[i] - (a[0] if a else -3)
            else: z = column(Q[i, 0], Q[i, 1], s.idx); z = z[np.abs(z - s.p[2]) < 90]; f[i] = z.max() - Q[i, 2] if len(z) else 9
        return f
    def wall_ok(s, x): return -6 < x < 1.5
# ---- the net ----
P0 = np.c_[np.array(LAY["xy"], float), LAY["z"]]; P0[:, :2] = np.stack([np.interp(np.arange(len(P0)) * 2., np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(NET[0]["pts"])[:, :2], axis=0).T))], np.array(NET[0]["pts"])[:, i]) for i in (0, 1)], 1)
P0[:31, 2] = np.linspace(P0[0, 2], P0[30, 2], 31)   # no hump right behind the mouth (it climbed 19 %)
MAIN = Line(P0, (1, 2)); OFFU = 9.; LINES = [MAIN]; [b.update(u=b["u"]) for b in LAY["bogs"]]
MO = json.load(open(W + "/mouths.json")); BOX = [-5700, -3400, -2800, -800]; TOP = Tops(*BOX)
def under(Q, up): return (TOP(Q[:, 0], Q[:, 1]) > Q[:, 2] + up).all()
def route(mo, k):
    """a side way in: from the mouth to the main line, bends over 26 m, 16 % at most, under the hill all the way, clear of every other bore"""
    r = np.random.default_rng(k); p, d = np.array(mo["p"]), np.array(mo["d"]); best = None; why = {}; no = lambda w: why.__setitem__(w, why.get(w, 0) + 1); MU = np.arange(60, MAIN.u[-1] - 60, 6).astype(int); MU = MU[np.hypot(*(MAIN.P[MU, :2] - p[:2]).T) < 700]; MU = [j for j in MU if min([abs(j - c - OFFU) for c in LAY["caverns"]]) > 70 and min(abs(j - b["u"] - OFFU) for b in LAY["bogs"]) > 45 and min([abs(j - q) for q in USED] + [999]) > 60 and MAIN.g[j - 12:j + 12].std() < .05]
    for _ in range(60000):
        j = MU[r.integers(len(MU))]; e = MAIN.P[j]; L = np.hypot(*(e - p)[:2]); sg = r.choice([-1, 1]); a = np.arctan2(*(MAIN.n[j] * sg)[::-1]) + r.uniform(-.7, .7); n = np.array([np.cos(a), np.sin(a)]); h0, h1 = r.uniform(.25, 1.5, 2) * L; B = np.stack([p[:2], p[:2] + d * h0, e[:2] + n * h1, e[:2]]); t = np.linspace(0, 1, 120)[:, None]; C = (1 - t) ** 3 * B[0] + 3 * t * (1 - t) ** 2 * B[1] + 3 * t * t * (1 - t) * B[2] + t ** 3 * B[3]; C, s = resample(np.c_[C, 0 * t], 4.); C = C[:, :2]; l = s[-1]
        if l > 820 or abs(e[2] - p[2]) / (l - 26) > .12: no('grade'); continue
        v = np.diff(C, axis=0); w = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
        if np.abs(np.diff(w)).max() > 4 / 26: no('bend'); continue
        z = p[2] + (e[2] - p[2]) * smooth((s - 12) / (l - 24)) if False else np.interp(s, [0, 12, l - 14, l], [p[2], p[2], e[2] - 0, e[2]]); z = gaussian_filter1d(z, 2.5, mode="nearest"); Q = np.c_[C, z]; q = np.stack([-np.gradient(C[:, 1]), np.gradient(C[:, 0])], 1) / 4; far = s > 22
        if not all(under(Q[far] + np.r_[0, 0, BH] + np.c_[q[far] * o, 0 * z[far]], np.interp(s[far], [22, 40], [2, 5])) for o in (-4.5, 0, 4.5)): no('cover'); continue
        m = s < l - 22
        if any((X(Q[m] + [0, 0, 3])[0] < 11).any() for X in LINES[:1]) or any((X(Q + [0, 0, 3])[0] < 14).any() for X in LINES[1:]): no('bore'); continue
        c = l + 900 * np.abs(np.gradient(z, s)).max()
        if best is None or c < best[0]: best = (c, np.r_[Q[:-1], [e]], j, l, np.abs(np.gradient(z, s)).max())
    print('   route', k, len(MU), why, flush=True); return best
USED = []
for k, mo in enumerate(MO[1:]):
    f = W + f"/route{k}.npy"; b = (0, *np.load(f, allow_pickle=True)) if os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(W + '/mouths.json') else route(mo, k + 1); np.save(f, np.array(b[1:], object), allow_pickle=True) if b else 0; assert b, ("no way in from mouth", k + 1); _, P, j, l, g = b; P = resample(np.stack([gaussian_filter1d(np.interp(np.arange(0, l, 1.), np.linspace(0, l, len(P)), P[:, i]), 2, mode="nearest") for i in range(3)], 1))[0]; P[-1] = MAIN.P[j]; USED.append(j); LINES.append(Line(P, (1, 0))); LINES[-1].join = MAIN; print("way in %d: %d m to the main line at %d m, steepest %.0f%%" % (k + 2, l, j, 100 * g), flush=True)
JU = USED
MOUTHS = []
for k, L in enumerate(LINES): m = Mouth(L, 9., 1); L.mouth.append(m); MOUTHS.append(m)
m = Mouth(MAIN, MAIN.u[-1] - 12 + 1.0, -1, wall=True); MAIN.mouth.append(m); MOUTHS.append(m)
r = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else LAY["seed"]); CAV = [c + OFFU for c in LAY["caverns"]]
for b in LAY["bogs"]: b["u"] += OFFU; MAIN.dip = np.maximum(MAIN.dip, b["deep"] * smooth((b["long"] / 2 - np.abs(MAIN.u - b["u"])) / 3.2))
for i, b in enumerate(LAY["bays"]): MAIN.w[:, i % 2] = np.maximum(MAIN.w[:, i % 2], BW + 3.6 * smooth((9 - np.abs(MAIN.u - b - OFFU)) / 4))
# sections: equal stretches between the halls, never cut inside a hall or a bog
SEC = []   # (line, u0, u1)
def cuts(L, stay):
    n = max(1, round(L.u[-1] / LONG)); c = [L.u[-1] * i / n for i in range(1, n)]
    for i in range(len(c)):
        for _ in range(9):
            for a, b in stay:
                if a < c[i] < b: c[i] = a if c[i] - a < b - c[i] else b
    return [0.] + sorted(set(round(q, 1) for q in c)) + [float(L.u[-1])]
for k, L in enumerate(LINES):
    c = cuts(L, [(q - 48, q + 48) for q in CAV] + [(b["u"] - 20, b["u"] + 20) for b in LAY["bogs"]] if k == 0 else [])
    for a, b in zip(c[:-1], c[1:]): L.sec[(L.u >= a) & (L.u <= b)] = len(SEC); SEC.append((k, a, b))
# halls and side passages: pieces of their own, each belonging to a section
PRIM = []   # dict(f, lo, hi, sec, rough)
def prim(f, a, b, sec, rough): PRIM.append(dict(f=f, lo=np.array(a) - 1, hi=np.array(b) + 1, sec=sec, rough=rough))
def bore(Q):
    """distance to every hollow there is"""
    d = np.full(len(Q), 60.)
    for L in LINES: d = np.minimum(d, L(Q)[0])
    for h in HALL: q = (Q - h["p"]) @ rot(h["yaw"]); d = np.where((q[:, 2] < h["h"] + 4) & (q[:, 2] > -5), np.minimum(d, (np.hypot(q[:, 0] / h["sx"], q[:, 1] / h["sy"]) - 1) * min(h["sx"], h["sy"])), d)   # (the hall's own field is squeezed: far too small outside)
    for p in PRIM[len(HALL):]: d = np.minimum(d, p["f"](*Q.T))
    return d
HALL = []
for c, (rad, high) in zip(CAV, LAY["cavern_size"]):
    i = int(round(c)); p = MAIN.P[i]; sx, sy = rad * r.uniform(.72, .86), rad * r.uniform(.55, .7); yaw = np.degrees(np.arctan2(*MAIN.t[i][::-1])); R = rot(yaw)
    while True:   # small enough to stay under the hill and off the other bores
        a = np.arange(0, 6.28, .2); ok = True
        for k, z in ((1, .3), (.8, .72), (.5, .9), (0, 1)): e = np.stack([sx * k * np.cos(a), sy * k * np.sin(a), 0 * a + high * z], 1) @ R.T + p; far = np.abs(MAIN.u[MAIN.tree.query(e)[1]] - c) > 60; ok &= under(e, 5) and not (far & (MAIN(e)[0] < 9)).any() and min(L(e)[0].min() for L in LINES[1:]) > 9
        if ok: break
        sx *= .94; sy *= .94; high *= .95; assert sx > 13 and high > 7.5, ("no hall at", c, sx, high)
    way = MAIN.P[i - int(sx) - 14:i + int(sx) + 15]; wx = ((way - p) @ R)[:, 0]; o = np.argsort(wx); wx, wz = wx[o], way[o, 2] - p[2]
    def f(X, Y, Z, p=p, R=R, sx=sx, sy=sy, h=high, wx=wx, wz=wz): q = (np.stack([X, Y, Z], -1) - p) @ R; return room(q[:, 0], q[:, 1], q[:, 2] - np.interp(q[:, 0], wx, wz), (0, 0, 0), sx, sy, h)   # its floor follows the road through it
    e = max(sx, sy); prim(f, p - [e, e, 4], p + [e, e, high + 4], MAIN.sec[i], 1.); HALL.append(dict(u=c, p=p.tolist(), sx=sx, sy=sy, h=high, yaw=yaw, sec=int(MAIN.sec[i])))
print("halls", [(round(q["sx"] * 2), round(q["sy"] * 2), round(q["h"])) for q in HALL])
SIDE = []; POOL = []
def passage(s0, kind, long, sec, d, p):
    """floor points from the wall outward; returns pieces and the room, or None when it does not fit"""
    out = []; at = p.copy(); an = np.arctan2(d[1], d[0]); mv = lambda n, dz=0., turn=.45: at + [n * np.cos(an), n * np.sin(an), dz]
    def go(n, dz=0., w=1.25, h=2.8):
        nonlocal at, an
        b = mv(n, dz); out.append(("seg", at.copy(), b, w, h)); at = b; an += r.uniform(-.55, .55)
    go(9 if not HALL or True else 0); water = None
    if kind == "crack": [go(q, r.uniform(-.6, .9), 1.1 + r.uniform(0, .3), 2.6) for q in [long / max(2, round(long / 11))] * max(2, round(long / 11))]
    elif kind.startswith("climb"): out.append(("shaft", at.copy(), 1.7, 0., 6 + 3.)); at = at + [0, 0, 6.]; go(max(8, long / 3)); go(8)
    elif kind.startswith("winch"): out.append(("shaft", at.copy(), 1.9, -12., 3.2)); at = at - [0, 0, 12.]; go(9); go(max(7, long / 5))
    else: go(12, -5.0, 1.5, 3.); water = at[2] + 4.1; go(7, 0, 1.6, 3.); go(13, 5.4, 1.5, 3.); go(8)
    rs = r.uniform(3.6, 5.2); c = at + [rs * .75 * np.cos(an), rs * .75 * np.sin(an), 0]; out.append(("room", c, rs, rs * r.uniform(.8, 1), r.uniform(3.2, 4.4))); return out, c, rs, water, an
def pts(q):
    if q[0] == "seg": return q[1] + (q[2] - q[1]) * np.linspace(0, 1, 13)[:, None], q[4], q[3]
    if q[0] == "shaft": return q[1] + np.array([0, 0, 1]) * np.linspace(q[3], q[4] - 2, 9)[:, None], 2, q[2]
    a = np.arange(0, 6.3, .4); return np.concatenate([q[1] + np.stack([q[2] * k * np.cos(a), q[3] * k * np.sin(a), 0 * a], 1) for k in (.4, 1)]), q[4], 1.
wetsec = set()
WISH = LAY["side"] + [dict(u=LAY["caverns"][c], side=1, long=30., kind="flooded passage", extra=True) for c in (1, 3, 4, 2, 0, 5)]   # (the plan had two; the hill has no room beside every hall)
for i, sd in enumerate(WISH):
    if sd.get("extra") and len(POOL) >= 2: break
    u = sd["u"] + OFFU; j = int(round(u)); hall = next((h for h in HALL if abs(h["u"] - u) < 1), None); done = False
    for t in range(500 if sd.get('extra') else 3000):
        sg = sd["side"] if t % 3 else -sd["side"]; kind = sd["kind"] if t < 2000 or sd.get("extra") else "crack"; long = sd["long"] * (1 if t < 900 else .5); a0 = np.arctan2(*(MAIN.n[j] * sg)[::-1]) + (r.uniform(-1.4, 1.4) if hall else r.uniform(-.35, .35)); d = np.array([np.cos(a0), np.sin(a0), 0]); sec = int(MAIN.sec[j])
        if kind == "flooded passage" and sec in wetsec: continue
        if hall: c, s_ = np.cos(np.radians(hall["yaw"]) - a0), np.sin(np.radians(hall["yaw"]) - a0); e = 1 / np.hypot(c / hall["sx"], s_ / hall["sy"])
        else: e = MAIN.w[j, int(sg > 0)]
        start = MAIN.P[j] + d * (e - 2.2); out, c, rs, water, an = passage(None, kind, long, sec, d, start); ok = True
        for n, q in enumerate(out):
            Q, h, w = pts(q); m = np.hypot(*(Q - start)[:, :2].T) > 7; B = np.concatenate([Q[m] + [0, 0, k] for k in (0, h)])
            if not len(B): continue
            if bore(B).min() < w + 3.5 or not under(B, 6): ok = False; break
        # its own turns must not run into each other
        A = [pts(q)[0] for q in out]; ok = ok and all(np.linalg.norm(A[a][:, None] - A[b][None], axis=2).min() > 5.5 for a in range(len(A)) for b in range(a + 2, len(A)) if not (out[a + 1][0] == "shaft" and b == a + 2))
        if not ok: continue
        out = [(*q[:3], max(q[3], 1.6), max(q[4], 3.2)) if q[0] == "seg" else (*q[:2], 2.25, *q[3:]) if q[0] == "shaft" else q for q in out]   # 28 Dec: room for a person and the camera, and for ledges in the shafts
        for q in out:
            if q[0] == "seg": prim(lambda X, Y, Z, q=q: seg(X, Y, Z, *q[1:]), np.minimum(q[1], q[2]) - [q[3], q[3], 0], np.maximum(q[1], q[2]) + [q[3], q[3], q[4]], sec, .4)
            elif q[0] == "shaft": prim(lambda X, Y, Z, q=q: shaft(X, Y, Z, q[1][0], q[1][1], q[1][2] + q[3], q[1][2] + q[4], q[2]), q[1] + [-q[2], -q[2], q[3]], q[1] + [q[2], q[2], q[4]], sec, .4)
            else: prim(lambda X, Y, Z, q=q: room(X, Y, Z, *q[1:]), q[1] - [q[2], q[3], 0], q[1] + [q[2], q[3], q[4]], sec, .6)
        if water: wetsec.add(sec); POOL.append(dict(sec=sec, level=float(water), segs=[[*map(float, q[1]), *map(float, q[2]), q[3], q[4]] for q in out if q[0] == "seg"]))
        SIDE.append(dict(u=u, kind=kind, sec=sec, room=[*map(float, c), float(rs)], back=float(np.degrees(an)), hide=i in LAY["hide"] or kind == "flooded passage", start=[*map(float, start)], pieces=[(q[0], *[v.tolist() if isinstance(v, np.ndarray) else float(v) for v in q[1:]]) for q in out])); done = True; break
    if not done: print("no room for the side passage", i, sd["kind"], round(u))
for q in SIDE:   # ten of them hide something
    if sum(k["hide"] for k in SIDE) < 10: q["hide"] = True
assert sum(k["hide"] for k in SIDE) >= 10 and len(SIDE) >= 13
print("side passages", [(round(q["u"]), q["kind"]) for q in SIDE], flush=True)
# ---- the hollow, with rough walls ----
def quiet(Q):   # 0 at a mouth .. 1: no lumps in the floor where it meets the ground
    k = np.ones(len(Q))
    for m in MOUTHS: k = np.minimum(k, smooth((np.linalg.norm(Q[:, :2] - m.p[:2], axis=1) - 5) / 8))
    return k
def hollow(Q, raw=False):
    """-> distance (rough), the section of the nearest piece"""
    D = np.full(len(Q), 5.); S = np.full(len(Q), -1); fl = np.zeros(len(Q), bool); ro = np.ones(len(Q)); a, b = Q.min(0) - 6, Q.max(0) + 6
    for L in LINES:
        if not ((L.P > a - [0, 0, 8]) & (L.P < b)).all(1).any(): continue
        m = L.tree.query(Q, distance_upper_bound=16)[0] < 16; d, f, i, u = L(Q[m]); k = np.where(m)[0]; j = d < D[k]; k = k[j]; D[k], S[k], fl[k], ro[k] = d[j], L.sec[i[j]], f[j], 1
    for p in PRIM:
        if (p["lo"] > b).any() or (p["hi"] < a).any(): continue
        k = np.where(((Q > p["lo"] - 5) & (Q < p["hi"] + 5)).all(1))[0]
        if not len(k): continue
        d = p["f"](*Q[k].T); up = p["f"](*(Q[k] + [0, 0, .05]).T) - d < -.04; j = d < D[k]; k = k[j]; D[k], S[k], fl[k], ro[k] = d[j], p["sec"], up[j], p["rough"]
    if raw: return D, S
    n = np.clip(.30 * noise(*Q.T, 2.4, 3) + .42 * noise(*Q.T, 6.5, 5), -.8, .55) * ro; q = quiet(Q); D = D + np.where(fl, .05 * noise(*Q.T, 3.1, 9) * q, n * (.35 + .65 * q)); return D, S
def mesh(k):
    """section k's rock: vertices, triangles facing the hollow"""
    li, u0, u1 = SEC[k]; L = LINES[li]; I = np.where(L.sec == k)[0]; a, b = [L.P[I].min(0) - [9, 9, 3]], [L.P[I].max(0) + [9, 9, 8]]
    for p in PRIM:
        if p["sec"] == k: a.append(p["lo"] - 2); b.append(p["hi"] + 2)
    a, b = np.floor(np.min(a, 0) / ST).astype(int) - 2, np.ceil(np.max(b, 0) / ST).astype(int) + 2; ax = [np.arange(p, q + 1) * ST for p, q in zip(a, b)]; X = np.stack(np.meshgrid(*ax, indexing="ij"), -1); sh = X.shape[:3]; X = X.reshape(-1, 3); D = np.concatenate([hollow(q)[0] for q in np.array_split(X, max(1, len(X) // 400000))]).reshape(sh)
    v, t, _, _ = marching_cubes(D, 0); v = (v + a) * ST; c = v[t].mean(1); own = hollow(c)[1] == k; t = t[own]; c = c[own]; n = np.cross(v[t][:, 1] - v[t][:, 0], v[t][:, 2] - v[t][:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; t = t[:, ::-1] if (hollow(c + n * .3)[0] > 0).mean() > .5 else t; return pack(v, t)
def pack(v, t): u, i = np.unique(t, return_inverse=True); return v[u], i.reshape(-1, 3)
def clip(A, t, f):
    """keep the part of a triangle mesh where f (one number a vertex) > 0; A = vertices with any attributes"""
    f = np.where(np.abs(f) < 1e-6, 1e-6, f); s = f[t] > 0; n = s.sum(1); keep = [t[n == 3]]; new, key, base = [], {}, len(A)
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key: i, j = k; w = f[i] / (f[i] - f[j]); key[k] = base + len(new); new.append(A[i] + (A[j] - A[i]) * w)
        return key[k]
    for q, m in zip(t[(n == 1) | (n == 2)], n[(n == 1) | (n == 2)]):
        o = int(np.argmax((f[q] > 0) == (m == 1))); i, j, k = q[o], q[(o + 1) % 3], q[(o + 2) % 3]; a, b = cut(i, j), cut(i, k); keep.append(np.array([[i, a, b]] if m == 1 else [[a, j, k], [a, k, b]]))
    return pack(np.concatenate([A, np.array(new).reshape(-1, A.shape[1])]), np.concatenate(keep))
if __name__ == "__main__":
    out = {}; tot = 0; import time; t0 = time.time()
    for k in range(len(SEC)):
        v, t = mesh(k)
        for m in MOUTHS:
            if m.l is LINES[SEC[k][0]] and m.l.sec[int(round(m.u0))] == k: v, t = clip(v, t, m.outside(v))
        deep = [m for m in MOUTHS if np.linalg.norm(m.p[:2] - v[:, :2], axis=1).min() < 34]; far = np.ones(len(v), bool)
        for m in deep: far &= np.linalg.norm(v[:, :2] - m.p[:2], axis=1) > 32
        bare = TOP(v[far][:, 0], v[far][:, 1]) - v[far][:, 2]; assert bare.min() > 1.5, ("the rock comes out of the hill", k, bare.min(), v[far][bare.argmin()]); out[f"v{k}"], out[f"t{k}"] = v, t; tot += len(t)
    print(len(SEC), "sections,", tot, "triangles, biggest", max(len(out[f"t{k}"]) for k in range(len(SEC))), "%.0f s" % (time.time() - t0)); np.savez_compressed(W + "/net.npz", **out)
    A = np.concatenate([out[f"v{k}"][out[f"t{k}"]] for k in range(len(SEC))]); e = np.round(np.concatenate([A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 0]]]) * 200).astype(np.int64); e = np.where((e[:, 0] < e[:, 1]).any(1)[:, None, None] & (np.array([tuple(q[0]) < tuple(q[1]) for q in e]))[:, None, None], e, e[:, ::-1]).reshape(-1, 6); q, n = np.unique(e, axis=0, return_counts=True); rim = q[n == 1].reshape(-1, 2, 3).mean(1) / 200; d = np.min([np.linalg.norm(rim[:, :2] - m.p[:2], axis=1) for m in MOUTHS], 0); print("open edges", len(rim), "of which away from the mouths", (d > 26).sum(), rim[d > 26][:5].round(1).tolist())
    json.dump(dict(sec=SEC, hall=HALL, side=SIDE, pool=POOL, bogs=LAY["bogs"], mouths=[dict(p=m.p.tolist(), d=m.d.tolist(), wall=bool(m.wall)) for m in MOUTHS]), open(W + "/net.json", "w"), default=float)
