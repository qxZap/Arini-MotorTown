"""tun_pack.py (28 Dec 2026): after tun.py. Every mesh of the mountain tunnels as work/tun/gen/out_<asset>.npz, the level's hills with the bore cut out,
what stands in the tunnels, and mt_loader/plugins/explore_tunnels.inc.   python tun_pack.py
Checks: a lorry's box (3.8 x 4.4 m) drives every metre; no step on the wheels' lines; the holes lie on the bore; posts and hiding places stand on the floor."""
import os, sys, json, glob; import numpy as np; sys.argv = sys.argv[:1]
import tun; from tun import *; import parts
G = W + "/gen"; os.makedirs(G, exist_ok=True); REPO = os.path.abspath(H + "/../../.."); OFF = np.array([-5120.03, 1231.48, -221.80]); [os.remove(p) for p in glob.glob(G + "/out_*.npz")]
NZ = np.load(W + "/net.npz"); N = json.load(open(W + "/net.json")); NS = len(SEC); assert len(N["sec"]) == NS and len(N["side"]) == len(SIDE); V = [NZ[f"v{k}"] for k in range(NS)]; F = [NZ[f"t{k}"] for k in range(NS)]; ORG = [np.round((v.min(0) + v.max(0)) / 2) for v in V]; NOCOL = set(); rng = np.random.default_rng(77)
ROCK, FLOOR, SNOW, MUDC, SAND, STEEL = np.array((.40, .36, .33)), np.array((.30, .26, .22)), (.86, .89, .93), (.17, .115, .07), (.42, .33, .20), (.36, .37, .39)
def out(name, v, t, slots, nocol=False, **k): np.savez_compressed(f"{G}/out_{name}.npz", v=v, t=t, slots=np.array(slots), **k); NOCOL.add(name) if nocol else 0
def normal(v, t): p = v[t]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], p.mean(1)
P3 = [v[f] for v, f in zip(V, F)]; BT = np.concatenate(P3); bl, bh = BT.min(1), BT.max(1)
def ground(p, k, up=2.5, down=5., soft=False):
    m = np.where((bl[:, 0] <= p[0]) & (bh[:, 0] >= p[0]) & (bl[:, 1] <= p[1]) & (bh[:, 1] >= p[1]))[0]; d = hits(BT[m], np.array([p[0], p[1], p[2] + up]), np.array([0, 0, -1.]), up + down)[0]
    if len(d): return float(p[2] + up - d[0])
    if soft: return None
    raise AssertionError(("no floor", p, k))
# ---- the rock ----
for k in range(NS):
    n, c = normal(V[k], F[k]); col = np.where((n[:, 2] > .8)[:, None], FLOOR, ROCK) * (1 + .12 * np.sin(c[:, 2:] * 1.3 + c[:, :1] * .15) + .10 * noise(*c.T, 6, 3)[:, None]) * rng.uniform(.93, 1.06, (len(c), 1)); vein = (noise(*c.T, 9, 21) > 1.5) & (n[:, 2] < .6); col[vein] *= (1.2, .92, .72); out(f"SM_EX_Tun_{k:02d}", V[k] - ORG[k], F[k], ["Rock"], c=np.clip(col, 0, 1))
print(NS, "rock meshes", sum(map(len, F)), "triangles", flush=True)
# ---- the level's hills ----
MD = json.load(open(H + "/work/tun_meshes.json")); names = {k.split("/")[-1] for k in MD}; rows = [r for r in map(json.loads, open(REPO + "/static_meshes_parts/sm_00000.jsonl")) if r["asset_path"].split(".")[0] in MD]; RING = np.array([np.array(h["p"]) + rot(h["yaw"]) @ np.array([h["sx"] * np.cos(a) * q, h["sy"] * np.sin(a) * q, 0.]) for h in HALL for a in np.arange(0, 6.2, .3) for q in (.3, .6, .9)]); SMP = np.concatenate([L.P for L in LINES] + [RING, RING + [0, 0, 12]] + [np.array([p for q in SIDE for s_ in q["pieces"] for p in ([s_[1], s_[2]] if s_[0] == "seg" else [s_[1]])])]); SMT = cKDTree(SMP + [0, 0, 3])
def keepf(Q):
    f = hollow(Q)[0]
    for m in MOUTHS: x, y = m.local(Q); near_ = (x < m.cross) & (x > -30) & (np.abs(y) < 12) & (np.abs(Q[:, 2] - m.p[2]) < 16); f = np.where(near_, np.maximum(f, m.cross - x), f)
    return f
HILLS, PAIR = [], []; other = 0
known = {(r["asset_path"].split(".")[0]) for r in rows}
for r in rows:
    q = MD[r["asset_path"].split(".")[0]]["secs"][0]; lv, n, uv = [np.array(q[a], float) for a in ("v", "n", "uv")]; t = np.array(q["t"]).reshape(-1, 3); w = xf(r, lv); a, b = w.min(0) - 5, w.max(0) + 5
    if not ((SMP > a - [0, 0, 8]) & (SMP < b)).all(1).any(): continue
    sc = np.array([r["ScaleX"], r["ScaleY"], r["ScaleZ"]]); n = n / sc; n /= np.linalg.norm(n, axis=1)[:, None]; A = np.c_[w, lv * sc / 100, n, uv]; T0 = A[t]; done = []
    for _ in range(14):   # split what is close to the hollow until it is fine enough to follow its edge
        p = T0[:, :, :3]; c = p.mean(1); R = np.linalg.norm(p - c[:, None], axis=2).max(1); d = SMT.query(c)[0]; nearby = d < R + 34; done.append(T0[~nearby]); T0 = T0[nearby]
        if not len(T0): break
        p = T0[:, :, :3]; c = p.mean(1); R = np.linalg.norm(p - c[:, None], axis=2).max(1); big = R > .62; D = hollow(c)[0]; big &= (D < R * 1.8 + 1.5) | (R > 4); done.append(T0[~big]); T0 = T0[big]
        if not len(T0): break
        e = [np.linalg.norm(T0[:, i, :3] - T0[:, (i + 1) % 3, :3], axis=1) for i in range(3)]; i = np.argmax(e, 0); I = np.arange(len(T0)); a_, b_, c_ = T0[I, i], T0[I, (i + 1) % 3], T0[I, (i + 2) % 3]; m = (a_ + b_) / 2; T0 = np.concatenate([np.stack([a_, m, c_], 1), np.stack([m, b_, c_], 1)])
    else:
        for _ in range(8):
            p = T0[:, :, :3]; c = p.mean(1); R = np.linalg.norm(p - c[:, None], axis=2).max(1); D = hollow(c)[0]; big = (R > .62) & (D < R * 1.8 + 1.5); done.append(T0[~big]); T0 = T0[big]
            if not len(T0): break
            e = [np.linalg.norm(T0[:, i, :3] - T0[:, (i + 1) % 3, :3], axis=1) for i in range(3)]; i = np.argmax(e, 0); I = np.arange(len(T0)); a_, b_, c_ = T0[I, i], T0[I, (i + 1) % 3], T0[I, (i + 2) % 3]; m = (a_ + b_) / 2; T0 = np.concatenate([np.stack([a_, m, c_], 1), np.stack([m, b_, c_], 1)])
        done.append(T0)
    X = np.concatenate(done).reshape(-1, 11); tt = np.arange(len(X)).reshape(-1, 3); f = np.concatenate([keepf(q) for q in np.array_split(X[:, :3], max(1, len(X) // 200000))])
    if not (f < -.02).any(): continue
    secs = sorted(set(hollow(X[f < 0, :3])[1].tolist()) - {-1}); K, kt = clip(X, tt, f); _, i, j = np.unique(np.round(K, 4), axis=0, return_index=True, return_inverse=True); K, kt = K[i], j.ravel()[kt]; ok = (kt[:, 0] != kt[:, 1]) & (kt[:, 1] != kt[:, 2]) & (kt[:, 0] != kt[:, 2]); kt = kt[ok]
    nn = normal(K[:, 3:6], kt)[0]; same = np.einsum("ij,ij->i", nn, K[:, 6:9][kt].mean(1)) > 0; kt = kt if same.mean() > .5 else kt[:, ::-1]; h = len(HILLS); name = "SM_EX_TunHill_%02d" % h; nl = K[:, 6:9] / np.linalg.norm(K[:, 6:9], axis=1)[:, None]; out(name, K[:, 3:6], kt, ["Hill"], n=nl, uv=K[:, 9:11]); HILLS.append((r, name)); PAIR += [(s, h) for s in secs]; print("  hill", r["actor_label"], len(t), "->", len(kt), "tris, sections", secs, flush=True)
# every surface in the bore belongs to a mesh we have
G0 = {}; bad = set()
for i in np.where((lo[:, 0] < SMP[:, 0].max()) & (hi[:, 0] > SMP[:, 0].min()) & (lo[:, 1] < SMP[:, 1].max()) & (hi[:, 1] > SMP[:, 1].min()))[0]:
    nm = LAB[OWN[i]]
    if nm[0] in names: continue
    c = T[i].mean(0); R = np.linalg.norm(T[i] - c, axis=1).max()
    if SMT.query(c)[0] < R + 8:
        g = np.random.default_rng(1).dirichlet((1, 1, 1), 400) @ T[i]
        if (keepf(g) < -.1).any(): bad.add(nm)
print(len(HILLS), "hills cut;", "NOT CUT:", bad); assert not bad
# ---- what stands in it ----
S = [Scene(500 + k) for k in range(NS)]; PL = [[] for _ in range(NS)]; LA = [[] for _ in range(NS)]; HI = [[] for _ in range(NS)]
def put(k, n, p, yaw=0, sc=1., roll=0): PL[k].append((n, *(np.array(p, float) - ORG[k]), yaw, 0, roll, sc, sc, sc))
def light(k, p, power, kind=0): LA[k].append((*(np.array(p, float) - ORG[k]), power, kind))
def spot(L, u, l): i = int(np.clip(round(u), 0, len(L.P) - 1)); p = L.P[i] + np.append(L.n[i] * l, 0); return p, int(L.sec[i])
openings = [(q["u"], np.sign((np.array(q["start"]) - MAIN.P[int(round(q["u"]))])[:2] @ MAIN.n[int(round(q["u"]))])) for q in SIDE]; inhall = lambda L, u: L is MAIN and any(abs(u - h["u"]) < h["sx"] - 3 for h in HALL); BU = [(b["u"], b["long"] / 2) for b in N["bogs"]]
free = lambda L, u, sg: all(np.linalg.norm(L.P[int(np.clip(round(u), 0, len(L.P) - 1)), :2] - m.p[:2]) > 13 for m in MOUTHS) and not (L is MAIN and (any(abs(u - b) < h + 3 for b, h in BU) or any(abs(u - o) < 5 and s == sg for o, s in openings) or min(abs(u - j) for j in JU) < 12)) and not (L is not MAIN and u > L.u[-1] - 13)
for L in LINES:
    for u in np.arange(6, L.u[-1] - 4, 2.1):
        sg = rng.choice([-1, 1]); w = L.w[int(round(u)), int(sg > 0)]
        if inhall(L, u) or not free(L, u, sg): continue
        rr = rng.uniform(.25, .75); p, k = spot(L, u, sg * (w - rng.uniform(-.1, .5) * rr)); z = next((z for q in (rr, .8, 1.2, 1.6) for z in [ground([*(p[:2] - L.n[int(round(u))] * sg * q), p[2]], k, soft=True)] if z is not None), p[2]); S[k].rock((p[0], p[1], z + rr * .2), rr, ROCK * rng.uniform(.85, 1.1), 11)
# lanterns on crates: in every other bay and just inside each mouth
def crate(L, u, l): p, k = spot(L, u, l); z = ground(p, k); y = rng.uniform(0, 90); put(k, "Crate", (*p[:2], z - .02), y); put(k, "Lantern", (*p[:2], z + .93), y); light(k, (*p[:2], z + 1.5), 1.3, 1)
for i, b in enumerate(LAY["bays"]): crate(MAIN, b + OFFU, (1 if i % 2 else -1) * (BW + 2.6))
for m in MOUTHS: crate(m.l, m.u0 + m.sg * 17, 3.75)
for u in np.arange(60, MAIN.u[-1] - 40, 62):
    if not inhall(MAIN, u) and all(free(MAIN, u, s) for s in (-1, 1)) and min(abs(u - b - OFFU) for b in LAY["bays"]) > 25: crate(MAIN, u, 3.8 * rng.choice([-1, 1]))
for L in LINES[1:]: [crate(L, u, 3.8 * rng.choice([-1, 1])) for u in np.arange(60, L.u[-1] - 25, 62)]
# the halls: fallen blocks, columns, hanging stone, light from mushrooms
for h in HALL:
    k, R, c, sx, sy = h["sec"], rot(h["yaw"]), np.array(h["p"]), h["sx"], h["sy"]; o = [(R.T @ (np.array(q["start"]) - c))[:2] for q in SIDE if abs(q["u"] - h["u"]) < 1]; way = (MAIN.P[int(h["u"] - sx - 9):int(h["u"] + sx + 9)] - c) @ R; used = []; roof = lambda x, y: h["h"] * (.3 + .7 * np.sqrt(max(0, 1 - (x / sx) ** 2 - (y / sy) ** 2)))
    def place(r0, r1, gap):
        for _ in range(400):
            a, q = rng.uniform(0, 6.28), rng.uniform(r0, r1); x, y = sx * q * np.cos(a), sy * q * np.sin(a)
            if np.hypot(way[:, 0] - x, way[:, 1] - y).min() > 5.2 + gap and all(np.hypot(*(np.array(p) - [x, y])) > 5.5 + gap for p in o) and all(np.hypot(p[0] - x, p[1] - y) > gap + p[2] for p in used): used.append((x, y, gap)); return x, y
        return None
    for i in range(3):
        q = place(.45, .72, 2.6)
        if q: x, y = q; z0, z1 = -1., roof(x, y) + 1.5; rr = rng.uniform(1.2, 2.1); S[k].tube([c + R @ np.array([x + dx, y + dy, z0 + (z1 - z0) * f]) for f, dx, dy in ((0, 0, 0), (.2, .2, 0), (.5, -.1, .2), (.8, .15, .1), (1, 0, 0))], [rr * 1.6, rr * .9, rr * .62, rr * .95, rr * 1.7], ROCK, 11)
    for i in range(22):
        rr = rng.uniform(.6, 2.6); q = place(.4, .93, rr)
        if q: p = c + R @ np.array([*q, 0]); S[k].rock((p[0], p[1], ground(p, k, 1.5, 3) + rr * .3), rr, ROCK * rng.uniform(.85, 1.1), 15)
    for i in range(16): a, q = rng.uniform(0, 6.28), rng.uniform(.1, .8); x, y = sx * q * np.cos(a), sy * q * np.sin(a); z = roof(x, y) + .6; l = min(rng.uniform(1.5, 5.), z - 6.6); p = c + R @ np.array([x, y, z]); rr = rng.uniform(.25, .6); S[k].tube([p + [0, 0, .5], p - [0, 0, l * .5], p - [0, 0, l]], [rr, rr * .5, .03], ROCK, 8) if l > .8 else 0
    for i in range(7):
        q = place(.5, .95, .8)
        if q: p = c + R @ np.array([*q, 0]); z = ground(p, k, 1.5, 3); put(k, "Mushrooms", (*p[:2], z), rng.uniform(0, 360), rng.uniform(1.5, 2.6)); light(k, (*p[:2], z + 1.6), 1.5, 2)
    for a, b in ((-.45, 0), (.45, 0), (0, .55), (0, -.55)): light(k, c + R @ np.array([a * sx, b * sy, min(9., h["h"] * .6)]), 6., 0)
# side rooms; a 12 m shaft DOWN keeps ledges a body can jump (gen.py's): whoever drops in without a hook gets out again. Up to a side room: hooks only (29 Dec, user: far too many ladders)
import gen; from types import SimpleNamespace; STEPS = []
for q in SIDE:
    for i_, s_ in enumerate(q["pieces"]):
        if s_[0] != "shaft": continue
        c = np.array(s_[1]); aw = lambda w: (lambda e: np.arctan2(e[1], e[0]))((np.array(w[2]) if np.linalg.norm(np.array(w[2])[:2] - c[:2]) > .5 else np.array(w[1])) - c); back, on = aw(q["pieces"][i_ - 1]), aw(q["pieces"][i_ + 1]); up = s_[3] >= 0; z0, z1 = (c[2], c[2] + 6) if up else (c[2] - 12, c[2]); o = SimpleNamespace(put=lambda n, p, yaw, k=q["sec"]: put(k, n, p, yaw), steps=[]); up or gen.Mine.ledges(o, c, s_[2], z0, z1, [back if up else on], on if up else back); STEPS += o.steps
json.dump([[list(map(float, p)) for p in s_] for s_ in STEPS], open(W + "/steps.json", "w")); print("ledges in the shafts:", [len(s_) - 2 for s_ in STEPS])
for i, q in enumerate(SIDE):
    k, c, rs, an = q["sec"], np.array(q["room"][:3]), q["room"][3], np.radians(q["back"]); u = np.array([np.cos(an), np.sin(an), 0]); v = np.array([-u[1], u[0], 0]); at = lambda a, b: (lambda p: np.array([p[0], p[1], ground(p, k, 1.6, 3)]))(c + u * a * rs + v * b * rs); wet = q["kind"].startswith("flooded")
    if q["hide"]: HI[k].append((at(.12, 0) - ORG[k]).tolist()); put(k, "Lantern", at(.42, .42) + [0, 0, .95]); put(k, "Barrel", at(.42, .42)); light(k, at(.3, .3) + [0, 0, 1.6], 1.1, 1); put(k, ["Skeleton", "Chest", "CrateOpen", "HeapLow"][i % 4], at(.45, -.4) - [0, 0, .03 * (i % 4 == 0)], q["back"] + 150)
    else: put(k, "Mushrooms", at(.3, .1), 40 * i, 1.4); light(k, at(.2, 0) + [0, 0, 1.4], 1., 2); put(k, "Boulder", at(.45, -.35), 70 * i, .8)
    for s_ in q["pieces"]:   # a rope lamp where you have to climb
        if s_[0] == "shaft": light(k, np.array(s_[1]) + [0, 0, 2.2], .8, 0); light(k, np.array(s_[1]) + [0, 0, (s_[3] if s_[3] < 0 else s_[4]) * .8], .8, 0)
# bogs: the surface, and a steel post beside each end
BOG = []
P_ = Scene(9); P_.tube([(0, 0, -.7), (0, 0, 1.15)], .17, STEEL, 14); P_.tube([(0, 0, 1.16), (0, 0, 1.24)], .24, STEEL, 14); P_.tube([(0, 0, .72), (0, 0, .92)], .21, (.80, .58, .08), 14); P_.tube([(0, 0, -.2), (0, 0, .03)], .5, (.42, .40, .37), 12); out("SM_EX_WinchPost", np.concatenate(P_.v), np.concatenate(P_.t), ["Steel"], c=np.concatenate(P_.c))
for b in N["bogs"]:
    i = int(round(b["u"])); k = int(MAIN.sec[i]); a = np.arange(-b["long"] / 2 - 1.2, b["long"] / 2 + 1.3, .8); y = np.linspace(-5.4, 5.4, 13); A, Y = np.meshgrid(a, y, indexing="ij"); pt = np.stack([np.interp(b["u"] + A, MAIN.u, MAIN.P[:, q]) + np.interp(b["u"] + A, MAIN.u, MAIN.n[:, q]) * Y for q in (0, 1)] + [np.interp(b["u"] + A, MAIN.u, MAIN.P[:, 2]) - .10 + .035 * noise(A, Y, 0 * A, 1.7, 5)], -1).reshape(-1, 3); m = len(y); t = np.array([q for r_ in range(len(a) - 1) for s_ in range(m - 1) for q in ((r_ * m + s_, (r_ + 1) * m + s_, (r_ + 1) * m + s_ + 1), (r_ * m + s_, (r_ + 1) * m + s_ + 1, r_ * m + s_ + 1))]); t = t if normal(pt, t)[0][:, 2].mean() > 0 else t[:, ::-1]
    out("SM_EX_Bog_%d" % len(BOG), pt - ORG[k], t, ["Mud"], nocol=True, c=np.array(MUDC if b["kind"] == "mud" else SAND) * rng.uniform(.85, 1.12, (len(t), 1))); BOG.append(dict(sec=k, p=(MAIN.P[i] + OFF).tolist(), d=MAIN.t[i].tolist(), half=b["long"] / 2, deep=b["deep"], sand=int(b["kind"] != "mud"), mesh="SM_EX_Bog_%d" % len(BOG)))
    for s_, l in ((-1, 3.55), (1, -3.55)): p, kk = spot(MAIN, b["u"] + s_ * (b["long"] / 2 + 6), l); put(kk, "WinchPost", (*p[:2], ground(p, kk)), 0)
# pools
POOLS = {}
for q in POOL:
    k = q["sec"]; s = np.array([[*a[:3]] for a in q["segs"]] + [[*a[3:6]] for a in q["segs"]]); a, b = np.floor(s.min(0) - 4), np.ceil(s.max(0) + 4); X, Y = np.meshgrid(np.arange(a[0], b[0], .5), np.arange(a[1], b[1], .5), indexing="ij"); Z = np.full(X.shape, q["level"]); f = np.min([seg(X, Y, Z, z[:3], z[3:6], z[6], z[7]) for z in q["segs"]], 0); m = f < .45; assert m.any(); v, t = [], []
    for x, y in zip(X[m], Y[m]): n = len(v); v += [(x - .25, y - .25, q["level"]), (x + .25, y - .25, q["level"]), (x + .25, y + .25, q["level"]), (x - .25, y + .25, q["level"])]; t += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    v, j = np.unique(np.array(v), axis=0, return_inverse=True); out("SM_EX_TunPool_%02d" % k, v - ORG[k], j.ravel()[np.array(t)], ["Water"], nocol=True); POOLS[k] = (np.r_[a[0], b[0], a[1], b[1], s[:, 2].min() - 1, q["level"] + 2.5] - np.repeat(ORG[k], 2)[[0, 2, 1, 3, 4, 5]] if False else (a[0] - ORG[k][0], b[0] - ORG[k][0], a[1] - ORG[k][1], b[1] - ORG[k][1], s[:, 2].min() - 1 - ORG[k][2], q["level"] + 2.5 - ORG[k][2]), q["level"] - ORG[k][2])
# the mouths' rocks: they show where the way in is, and cover the seam
for i, m in enumerate(MOUTHS):
    M = Scene(900 + i); inlane = lambda v: ((np.hypot(m.local(v)[1] / 3.5, np.maximum(v[:, 2] - m.p[2] - 2.6, 0) / 2.7) < 1) & (v[:, 2] - m.p[2] > .7)).any(); k = int(m.l.sec[int(round(m.u0))]); lane = []
    for a in np.linspace(-.05, np.pi + .05, 21 if not m.wall else 25):
        y, z = 4.5 * np.cos(a), 6.0 * max(np.sin(a), 0); xs = np.arange(-9, 24, .3); q = m.p + m.d * xs[:, None] + m.q * y; q[:, 2] = m.p[2] + z + .3; ins = m.outside(q) > 0
        x = xs[np.argmax(ins)] if ins.any() else 0; r_ = rng.uniform(1.0, 1.6) if not m.wall else rng.uniform(.7, 1.0); e = np.array([np.cos(a), max(np.sin(a), 0)]); 
        for o in np.arange(-.3, 1.6, .15):   # as deep into the hole as the lane allows
            M.rock(m.p + m.d * (x + .2) + m.q * (y + e[0] * (r_ + o)) + [0, 0, z + e[1] * (r_ + o)], r_, ROCK, 17)
            if not inlane(M.v[-1]): break
            [q_.pop() for q_ in (M.v, M.t, M.c, M.k)]; M.n = sum(map(len, M.v))
    for s_ in (-1, 1):
        for d_ in (6.6, 8.6): x = m.x0 + rng.uniform(-1.5, .5); q = m.p + m.d * x + m.q * s_ * d_; z = column(q[0], q[1], m.idx); z = z[np.abs(z - m.p[2]) < 5]; r_ = rng.uniform(.9, 1.8) * (.6 if m.wall else 1); M.rock((q[0], q[1], (z.max() if len(z) else m.p[2]) + r_ * .25), r_, ROCK, 17)
    v, t, c = np.concatenate(M.v), np.concatenate(M.t), np.concatenate(M.c); n = normal(v, t)[0]; c = np.where((n[:, 2] > .62)[:, None] & (not m.wall), np.array(SNOW), c); x, y = m.local(v); z = v[:, 2] - m.p[2]; hit = np.hypot(y / 3.5, np.maximum(z - 2.6, 0) / 2.7) < 1; hit &= z > .7; print("mouth", i, "rocks", len(M.v), "points in the lane", hit.sum()); assert not hit.any(); out("SM_EX_Mouth_%d" % i, v - ORG[k], t, ["Stone" if not m.wall else "Rock"], c=c); PL[k].insert(0, ("Mouth_%d" % i, 0, 0, 0, 0, 0, 0, 1, 1, 1))
# ---- checks: the lorry, the wheels ----
allt = []
for k in range(NS):
    if S[k].v: v, t = np.concatenate(S[k].v), np.concatenate(S[k].t); out(f"SM_EX_TunD_{k:02d}", v - ORG[k], t, ["Rock"], c=np.concatenate(S[k].c)); allt.append(v[t])
AT = np.concatenate(allt); al, ah = AT.min(1), AT.max(1); tight, step, lack = [], [], 0
for L in LINES:
    prev = {}
    for i in range(9, len(L.P) - 12, 2):
        p, n, t_ = L.P[i], np.append(L.n[i], 0), np.append(L.t[i], 0); f = p[2]
        for m in L.mouth: f = m.floor(np.array([L.u[i]]), np.zeros(1), np.array([f]))[0]
        for T_, a, b in ((AT, al, ah), (BT, bl, bh)):   # rays across and up from the lane's middle
            j = np.where((a[:, 0] < p[0] + 9) & (b[:, 0] > p[0] - 9) & (a[:, 1] < p[1] + 9) & (b[:, 1] > p[1] - 9) & (a[:, 2] < f + 9) & (b[:, 2] > f - 3))[0]; Q = T_[j]
            for z in (.9, 2.2, 3.6):
                for s_ in (-1, 1):
                    d = hits(Q, np.array([p[0], p[1], f + z]), n * s_, 12)[0]
                    if len(d) and d[0] < (2.9 if z < 3 else 2.5): tight.append((LINES.index(L), int(L.u[i]), z, s_, round(float(d[0]), 1)))
            for y in (-1.9, 0, 1.9):
                d = hits(Q, np.array([*(p + n * y)[:2], f + 1.2]), np.array([0, 0, 1.]), 12)[0]
                if len(d) and d[0] < 3.5: tight.append((LINES.index(L), int(L.u[i]), "roof", y, round(float(d[0] + 1.2), 1)))
            if T_ is BT:
                for y in (-1.2, 1.2):
                    d = hits(Q, np.array([*(p + n * y)[:2], f + 1.2]), np.array([0, 0, -1.]), 6)[0]
                    if not len(d): lack += 1; continue
                    z = f + 1.2 - d[0]
                    if y in prev and abs(z - prev[y]) > .30 * 2 and not any(abs(L.u[i] - b) < h + 2 for b, h in BU): step.append((LINES.index(L), int(L.u[i]), y, round(z - prev[y], 2)))
                    prev[y] = z
print("lorry: tight", len(tight), tight[:12], "| steep", len(step), step[:12], "| no floor", lack)
json.dump(dict(tight=tight, step=step), open(W + "/check.json", "w")); assert not tight and lack < 12 and len(step) < 6
# ---- the plugin's list ----
fl = lambda v: (lambda s: s + ("" if "." in s else ".") + "f")(("%.2f" % v).rstrip("0").rstrip(".") if "." in "%.2f" % v else "%.2f" % v)
meshes = sorted(os.path.basename(p)[4:-4] for p in glob.glob(G + "/out_*.npz")); kit = sorted({"SM_EX_K_" + q[0] for p in PL for q in p if not q[0].startswith(("Mouth", "Winch"))}); path = {**{n: "Tunnels" for n in meshes}, **{n: "Sites" for n in kit}}; names_ = meshes + kit; ix = {n: i for i, n in enumerate(names_)}; KN = set(json.load(open(H + "/work/gen/nocol.json"))); P, L_, H_, ST_, g0 = [], [], [], [], 0; tot = sum(map(len, HI)); C0 = (np.array(MOUTHS[0].p) + OFF) * 100
for k in range(NS):
    a = len(P); body = [f"SM_EX_Tun_{k:02d}"] + ([f"SM_EX_TunD_{k:02d}"] if S[k].v else []) + [b["mesh"] for b in BOG if b["sec"] == k] + ([f"SM_EX_TunPool_{k:02d}"] if k in POOLS else [])
    for n in body: P.append("{%d, 0,0,0, 0,0,0, 1,1,1, %d}" % (ix[n], 3 if n in NOCOL else 0))
    for q in PL[k]: n = ("SM_EX_" if q[0].startswith(("Mouth", "Winch")) else "SM_EX_K_") + q[0]; P.append("{%d, %s, %d}" % (ix[n], ", ".join(fl(x) for x in (q[1] * 100, q[2] * 100, q[3] * 100, q[5], q[4], q[6], *q[7:10])), 3 if n in KN else 0))
    b, c = len(L_), len(H_); L_ += ["{%s}" % ", ".join(fl(x) for x in (q[0] * 100, q[1] * 100, q[2] * 100, q[3], q[4])) for q in LA[k]]; H_ += ["{%s}" % ", ".join(fl(x * 100) for x in q) for q in HI[k]]; o = (ORG[k] + OFF) * 100; bx, lv_ = POOLS.get(k, ((0,) * 6, 0)); ST_.append('{"tunnels_%02d", %.1f, %.1f, %.1f, 0, -1, %d, %d, %d, %d, %d, %d, {%s}, %s, %.0f, %.0f}' % (k, *o, a, len(P), b, len(L_), c, len(H_), ", ".join(fl(x * 100) for x in bx), fl(lv_ * 100), C0[0], C0[1]))
PT = []   # the way through, every 5 m: section, place, half width, metres from the nearest daylight
JD = [(j, L.u[-1] - 9) for j, L in zip(JU, LINES[1:])]; dm = lambda u: min([u - 9, MOUTHS[-1].u0 - u] + [abs(u - j) + d for j, d in JD])
for li, L in enumerate(LINES):
    for i in range(0, len(L.P), 5): d = dm(L.u[i]) if li == 0 else min(L.u[i] - 9, L.u[-1] - L.u[i] + dm(JU[li - 1])); h = next((h for h in HALL if li == 0 and abs(L.u[i] - h["u"]) < h["sx"]), None); PT.append("{%d, %.0f, %.0f, %.0f, %.0f, %.0f}" % (L.sec[i], *((L.P[i] + OFF) * 100), 900 if not h else max(h["sx"], h["sy"]) * 105, max(-20, min(d, 200)) * 100))
for q in SIDE:
    for s_ in q["pieces"]:
        for p in ([s_[1], s_[2]] if s_[0] == "seg" else [np.array(s_[1]) + [0, 0, z] for z in np.arange(min(s_[3], 0), s_[4], 4)] if s_[0] == "shaft" else [s_[1]]): PT.append("{%d, %.0f, %.0f, %.0f, %.0f, 20000}" % (q["sec"], *((np.array(p) + OFF) * 100), 700))
rt = lambda r: (np.array([r["X"], r["Y"], r["Z"]]) + OFF * 100)
inc = ["// GENERATED by dc_work/explore/sites/tun_pack.py -- edit the generators, not this", "#pragma once", "namespace tunnels {", "static const wchar_t* kMesh[] = {%s};" % ", ".join('L"/Game/DC/Explore/%s/%s.%s"' % (path[n], n, n) for n in names_), "static const SPiece kPiece[] = {\n%s};" % ",\n".join(P), "static const SLamp kLamp[] = {%s};" % ", ".join(L_), "static const SHide kHide[] = {%s};" % ", ".join(H_), "static const SSite kSite[] = {\n%s};" % ",\n".join(ST_),
       "static const SHill kHill[] = {%s};" % ", ".join('{"%s", %d, %.1f, %.1f, %.1f, %.3f}' % (r["asset_key"], ix[n], *rt(r), r["Yaw"]) for r, n in HILLS), "static const int kPair[][2] = {%s};   // section, hill" % ", ".join("{%d,%d}" % q for q in PAIR), "struct Pt { int sec; double x, y, z; float r, deep; };   // world cm; deep = way to the nearest daylight", "static const Pt kPt[] = {%s};" % ", ".join(PT), "static const int kNMain = %d;   // the first of them: the main line, in order" % len(range(0, len(MAIN.P), 5)),
       "struct Bog { int sec; double x, y, z, dx, dy; float half, deep; int sand; };", "static const Bog kBog[] = {%s};" % ", ".join("{%d, %.0f, %.0f, %.0f, %.4f, %.4f, %.0f, %.0f, %d}" % (b["sec"], *(np.array(b["p"]) * 100), *b["d"], b["half"] * 100, b["deep"] * 100, b["sand"]) for b in BOG), "struct Mouth { double x, y, z, dx, dy; int wall; };   // dx, dy = inwards", "static const Mouth kMouth[] = {%s};" % ", ".join("{%.0f, %.0f, %.0f, %.4f, %.4f, %d}" % (*((m.p + OFF) * 100), m.d[0], m.d[1], bool(m.wall)) for m in MOUTHS), "}"]
open(REPO + "/mt_loader/plugins/explore_tunnels.inc", "w").write("\n".join(inc) + "\n"); json.dump(sorted(NOCOL), open(G + "/nocol.json", "w")); print(len(meshes), "meshes,", len(P), "pieces,", len(L_), "lamps,", tot, "hiding places,", len(BOG), "bogs; most lamps in a section", max(map(len, LA)))
