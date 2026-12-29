"""29 Dec review, the shapes: bl.sh edit.py Car...  live kit fbx in (backup of the first run kept), kit/<KIT>/ out. Closed pieces only, >= 5 mm between seen faces."""
import sys, os, shutil, json
HERE = "D:/MTLiveMap/dc_work/cars_r29"; sys.path.insert(0, "D:/MTLiveMap/dc_work/cars_merc"); A = sys.argv[sys.argv.index("--") + 1:]; sys.argv = sys.argv[:1]
from mk import *
import kit28
TXB = json.load(open("D:/MTLiveMap/dc_work/cars_bmw/texels.json")); kit28.TX.update({c: v for c, v in TXB.items() if c not in kit28.TX})
kit28.TX.setdefault("CrimsonStrike", kit28.TX["ShaleCoupe"])          # the same pack palette
kit28.TX.setdefault("SableGTX", kit28.TX["ShaleCoupe"])
KIT = {"SableGTX": "LP_Veh_Sedan_01", "OnyxRacer": "LP_Veh_Sedan_11", "SunRoadster": "SK_Cabrio_01", "ShaleCoupe": "LP_Veh_Sedan_03", "CrimsonStrike": "LP_Veh_Sports_07", "HarborSport": "LP_Veh_Sedan_05", "ZenkiTourer": "FX_Chaser_01", "SherpaSix": "LP_Veh_Pickup_03", "SteelWedge": "FX_Pickup_Cybertruck_01"}
def op(C, part="Body"):
    f = f"D:/MTLiveMap/dc_work/factory/kit/{KIT[C]}/SM_{KIT[C]}_{part}.fbx"; b = f"{HERE}/live_before/{KIT[C]}/{os.path.basename(f)}"
    if not os.path.exists(b): os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(f, b)
    s = Kit(b); s.car = C; s.part = part; return s
BON = json.load(open(HERE + "/bonnets.json"))          # outl.py: these cars showed the road through the bonnet's seam (gaps.py)
def gutter(s):
    """a dark closed channel under the bonnet's edge, all the way round, 1.6 cm under the skins"""
    Tb, T = TB, surf(s); L = BON[s.car]["ring"]; P = []; mid = np.array(L).mean(0)
    for (x0, y0), (x1, y1) in zip(L, L[1:] + L[:1]): n = max(1, int(np.hypot(x1 - x0, y1 - y0) // 4)); P += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    C = np.array(P); R = []
    for i, p in enumerate(C):
        t = C[(i + 1) % len(C)] - C[i - 1]; m = np.array([-t[1], t[0]]) / np.linalg.norm(t); m *= np.sign(m @ (mid - p)) or 1; Q = [p + m * 4, p - m * (3 if s.car == "SableGTX" else 1.6)]; z = []
        for q in Q: h = [z_at(W, *(q + d)) for W in (Tb, T) for d in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))]; z.append([v for v in h if v and v > 60])
        zi = min(z[0]) - 1.6; zo = min(v for v in z[1] if v > max(z[1]) - 5) - (.6 if s.car == "SableGTX" else 1.6) if z[1] else zi; R.append([(*Q[0], zi), (*Q[1], zo), (*Q[1], zo - .8), (*Q[0], zi - .8)])
    body(s, R, "Trim", "black", ring=True); s.log.append(f"gutter {len(R)} sections")
def only(c): return lambda: out(op(c))
def out(s):
    if s.part == "Body" and s.car in BON: gutter(s)
    s.save(f"{HERE}/kit/{KIT[s.car]}/{s.name}.fbx")
def backing(s, T, ax, sg, us, vs, reach, deep=2.0, th=.8, what="", ok=lambda *a: True):
    """a dark wall `deep` cm behind the skin over a grid: whatever crack or gap lies over it shows black plastic, not the road. ax 'x'/'y'/'z' = seen along it from side sg; us, vs = the two other axes in order; reach = (from, how far in)"""
    I = {"x": 0, "y": 1, "z": 2}[ax]; J = [i for i in range(3) if i != I]; H = np.full((len(us), len(vs)), np.nan); d = [0, 0, 0]; d[I] = -sg
    for a, u in enumerate(us):
        for b, v in enumerate(vs):
            o = [0, 0, 0]; o[I] = reach[0]; o[J[0]], o[J[1]] = u, v; h = ray(T, o, d, 3)
            if h and (h[I] - reach[1]) * sg > 0: H[a, b] = h[I]
    bad = np.isnan(H); assert not bad.all(), what
    for _ in range(200):          # over the gaps: the neighbours' mean
        if not np.isnan(H).any(): break
        P = np.pad(H, 1, constant_values=np.nan); N = np.nanmean(np.stack([P[2:, 1:-1], P[:-2, 1:-1], P[1:-1, 2:], P[1:-1, :-2]]), 0) if True else 0; H = np.where(np.isnan(H), N, H)
    P = np.pad(H, 1, mode="edge") * sg; H = np.min(np.stack([P[1 + i:P.shape[0] - 1 + i, 1 + j:P.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)]), 0) * sg - sg * deep          # never in front of its neighbourhood
    n, m = H.shape
    def p(a, b, e): q = [0, 0, 0]; q[I] = H[a, b] - sg * e; q[J[0]], q[J[1]] = us[a], vs[b]; return U(q)
    V = [p(a, b, 0) for a in range(n) for b in range(m)] + [p(a, b, th) for a in range(n) for b in range(m)]; k = n * m; g = lambda a, b: a * m + b
    F = [[g(a, b), g(a + 1, b), g(a + 1, b + 1), g(a, b + 1)] for a in range(n - 1) for b in range(m - 1)]; F += [[k + i for i in reversed(f)] for f in F]
    R = [g(a, 0) for a in range(n)] + [g(n - 1, b) for b in range(1, m)] + [g(a, m - 1) for a in range(n - 2, -1, -1)] + [g(0, b) for b in range(m - 2, 0, -1)]; F += [[R[i], R[(i + 1) % len(R)], k + R[(i + 1) % len(R)], k + R[i]] for i in range(len(R))]
    s.solid(V, F, "Trim", tex(s, "black")); s.log.append(f"{what}: {n}x{m}, {int(bad.sum())} of them over gaps")
def harbor():
    s = op("HarborSport"); T = surf(s)
    for sg in (1, -1): backing(s, T, "x", -1, [sg * y for y in np.arange(17, 72, 3.0)], list(np.arange(74, 101, 2.4)), (-300, -215), 3.0, what="behind the tail lamp")
    out(s)
def zenki():
    s = op("ZenkiTourer"); n = 0
    for fs, lo, hi in s.islands():
        y = [abs(lo[1]), abs(hi[1])]
        if len(fs) == 28 and s.sl(fs[0]) == "Trim" and -1.69 < lo[0] < -1.67 and min(y) > .57 and hi[2] < .97:          # the parcel shelf's corners came through the boot lid
            for v in {v for f in fs for v in f.verts}: v.co.z -= .06; n += 1
    s.log.append(f"shelf corners down: {n} points"); assert n
    off(s, "dark patch on the left wing", (10, -165, -144, 75, 80)); T = surf(s)
    for sg in (1, -1): backing(s, T, "y", sg, list(np.arange(-218, -196, 2.4)), list(np.arange(26, 92, 3.0)), (sg * 130, sg * 60), 2.0, what="behind the bumper joint"); backing(s, T, "z", 1, list(np.arange(-206, -166, 3.0)), [sg * y for y in np.arange(52, 83, 3.0)], (140, 80), 2.0, what="under the boot joint")
    out(s)
def sherpa():
    s = op("SherpaSix")
    body(s, [[(x, y, z) for x, z in ((-249.0, 90), (-249.0, 104.2), (-236.2, 104.2), (-236.2, 90))] for y in (-71, 71)], "Trim", "dark")          # the sill between the lamps: open on top, the road showed
    for sg in (1, -1):
        body(s, [[(x, sg * y, z) for y, z in ((47.75, 103.95), (47.75, 122.4), (56, 123.9), (71.0, 123.9), (71.0, 103.95))] for x in (-238.2, -236.4)], "Body_0")          # the wheel box's end
        body(s, [[(x, sg * y, z) for x, z in ((-237.6, 104), (-237.6, 158.4), (-235.2, 158.4), (-235.2, 104))] for y in (69.6, 84)], "Trim", "dark")          # between the bed's side and the post
    s.log.append("back of the bed closed"); out(s)
    g = op("SherpaSix", "Tailgate"); bmesh.ops.delete(g.bm, geom=list(g.bm.verts), context="VERTS"); w = 70.6; X, Z = -250.0, 104.9
    F = body(g, [[(X, y, Z), (X, y, 150.3), (-242.4, y, 160.3), (-236.4, y, 160.7), (-236.4, y, 158.6), (-244.4, y, 151.5), (-244.4, y, Z)] for y in (-w, w)], "Body_0")
    for f in F:
        if f.normal.x > .5: g.paint(f, "Trim", tex(g, "dark"))
    f = Fr((X, 0, 0), (-1, 0, 0)); [ext(g, f, box_(-60, 60, a, b, .8), -.6, .9, "Body_0", g=.01) for a, b in ((110.5, 127.5), )]          # pressed panel
    ext(g, f, box_(-60, 60, 145.6, 148.4, .5), -.5, .7, "Body_0", g=.01); ext(g, f, box_(-7, 7, 132.5, 142.5, 1.4), -.6, .8, "Trim", "dark"); ext(g, f, box_(-5.4, 5.4, 134.2, 138.6, .8), -.5, 1.5, "Trim", "black", g=.05)
    b = Fr((-244.4, 0, 0), (1, 0, 0)); ext(g, b, box_(-66, 66, 108, 148, 1), -.5, .6, "Trim", "dark"); [ext(g, b, box_(y - 1.6, y + 1.6, 110, 146, .5), .1, 1.2, "Trim", "black", g=.04) for y in range(-56, 57, 16)]
    if g.uv2:          # the decal map: each painted face laid flat on its own
        for q in g.bm.faces:
            n = q.normal; i = max(range(3), key=lambda k: abs(n[k])); a = [k for k in range(3) if k != i]
            for l in q.loops: l[g.uv2[0]].uv = ((l.vert.co[a[0]] + (1 if i != 2 else 0)) / 3 % 1 if False else (l.vert.co[a[0]] + 3) / 6, (l.vert.co[a[1]] + 1 if i != 2 else l.vert.co[a[1]]) / 6 + i / 3 * .3)
    keep = ["Body_0", "Trim", "Windows"]; n = {k: g.slots.index(k) for k in keep}          # the slots the live gate has
    for q in g.bm.faces: q.material_index = keep.index(g.slots[q.material_index])
    g.slots = keep
    out(g)
def steel():
    s = op("SteelWedge"); I = s.islands(); box = lambda lo, hi: (lo[0] * 100, -hi[1] * 100, lo[2] * 100, hi[0] * 100, -lo[1] * 100, hi[2] * 100)
    def gone(what, n, *b):
        G = []; k = 0
        for fs, lo, hi in I:
            q = box(lo, hi); q = q if q[1] + q[4] > -1 else (q[0], -q[4], q[2], q[3], -q[1], q[5])
            if any(q[0] >= a[0] and q[1] >= a[1] and q[2] >= a[2] and q[3] <= a[3] and q[4] <= a[4] and q[5] <= a[5] for a in b): G += fs; k += 1
        assert k == n, (what, k); bmesh.ops.delete(s.bm, geom=G, context="FACES"); s.log.append(f"{what}: {k} pieces")
    gone("old mirrors", 6, (101, 89, 127, 124, 126, 146)); gone("moulded room mirror", 2, (54, -13, 156, 112, 13, 176)); gone("bar end piece through the skin", 2, (-283, 92, 120.5, -267.5, 93.6, 131.5))
    S = lambda x, z: float(np.interp(z, [66.4, 70, 100, 119, 128], [88.2, 88.7, 91.8, 93.3, 93.9])) + (x + 270) * .045          # the steel side at the tail
    for sg in (1, -1):
        J = lambda z: 87.8 + (z - 67.6) * .0738; xr = lambda z: -272.6 - (z - 67.6) * 8 / 54.2 + .5
        body(s, [[(x, sg * y, z) for x, y in ((xr(z), J(z) - .8), (-262, J(z) - .8), (-262, S(-262, z) - .7), (xr(z), S(xr(z), z) - .7))] for z in (67.0, 80, 100, 110, 121.4)], "Trim", "dark")          # jamb to steel: that slit showed the road
        body(s, [[(x, sg * y, z) for x, y in ((-282.2, S(-282.2, z) - 1.9), (-268, S(-268, z) - 1.9), (-268, S(-268, z) - 1.0), (-282.2, S(-282.2, z) - 1.0))] for z in (121, 126, 129.3)], "Trim", "dark")
        # mirrors cut like the car: flat faces, sharp edges, the roof line's fall over the top, a blade in front
        m = Fr((106.4, 111.5, 136.5), (-.9445, -.328, .014)); m.sg = sg; O = [(-12.4, -6.9), (10.4, -7.5), (13.6, -3.0), (11.4, 7.3), (-9.9, 7.5), (-12.6, 3.0)]
        q = lambda k, dx, b0, b1, h, e=0: [m((a * k + dx), b0 + (b + 7.5) / 15 * (b1 - b0), h) for a, b in O]
        body(s, [q(.42, -3.5, -6.6, -3.2, -20), q(1, 0, -7.5, 7.5, -4), q(1, 0, -7.5, 7.5, 0), q(.94, 0, -7.0, 7.0, .1), q(.93, 0, -6.95, 6.95, -1.4)], "Trim", "black"); ext(s, m, [(a * .92, b * .92) for a, b in O], -1.8, -.9, "DashGlass", "black")
        body(s, [[(x, sg * y, z) for x, z in P] for y, P in ((88.5, ((97, 128.6), (124, 128.6), (124, 131.0), (97, 131.0))), (104, ((103.5, 129.9), (112.5, 129.9), (112.5, 131.9), (103.5, 131.9))))], "Trim", "black")          # a flat arm, wide at the door
    bx(s, (64.2, 0, 170.8), (3, 3, 3.6), "Trim", "black"); out(s)          # the live mirror's foot on the glass
    X = lambda z: -274.2 - (z - 67) * 8.6 / 54.9; W = lambda z: float(np.interp(z, [66.8, 80.5, 94.2, 108, 121.7], [87.4, 89.4, 90.7, 91.8, 92.8])) - .7
    g = op("SteelWedge", "Tailgate"); K = [f for fs, lo, hi in g.islands() if any("Light" in g.sl(f) for f in fs) and len(fs) < 40 and lo[0] < -2 or hi[2] > 1.2885 and len(fs) < 14 and lo[2] > 1.21 for f in fs]; K = set(K)
    bmesh.ops.delete(g.bm, geom=[f for f in g.bm.faces if f not in K], context="FACES"); bmesh.ops.delete(g.bm, geom=[v for v in g.bm.verts if not v.link_faces], context="VERTS"); g.log.append(f"kept {len(K)} faces of the light bar")
    zs = (67.0, 80.5, 94.2, 108, 121.9); body(g, [[(X(z), -W(z), z), (X(z), W(z), z), (X(z) + 1.2, W(z), z), (X(z) + 1.2, -W(z), z)] for z in zs], "BodySteel", "alu" if False else "dark")
    body(g, [[(X(z) + .6, -w, z), (X(z) + .6, w, z), (X(z) + 4.2, w, z), (X(z) + 4.2, -w, z)] for z, w in ((68.4, 77.0), (121.0, 77.0))], "Trim", "dark"); [body(g, [[(X(z) + 3.8, y - 2, z), (X(z) + 3.8, y + 2, z), (X(z) + 5.0, y + 1.6, z), (X(z) + 5.0, y - 1.6, z)] for z in (72, 117)], "Trim", "black") for y in range(-60, 61, 20)]
    if g.uv2:
        for f in g.bm.faces:
            if g.sl(f) == "BodySteel":
                for l in f.loops: c = l.vert.co; l[g.uv2[0]].uv = ((c.y + 1) / 2, (c.z - .6) / 2 + (.4 if f.normal.x > 0 else 0))
    out(g)
def strike():
    s = op("CrimsonStrike"); G = [f for fs, lo, hi in s.islands() if len(fs) in (6, 12) and abs(lo[0] + 2.02) < .004 and abs(hi[0] + 2.01) < .004 for f in fs]; assert len(G) in (12, 24), len(G)
    bmesh.ops.delete(s.bm, geom=G, context="FACES"); s.log.append("two flat black plates out of the wings"); T = surf(s)          # they closed the lamps from behind, their corners stood out through wing and boot
    for sg in (1, -1): backing(s, T, "x", -1, [sg * y for y in np.arange(40, 77, 2.4)], list(np.arange(77, 91.5, 2.4)), (-300, -185), 3.0, what="behind the tail lamp")
    n = 0; ref = {}
    for f in s.bm.faces:
        if s.sl(f) == "Body_1" and f.calc_center_median().x < 0:          # the accent stripe over the boot: a dark strip cut off straight at both ends
            for l in f.loops: l[s.uv].uv = next(q[s.uv].uv.copy() for g in s.bm.faces if s.sl(g) == "Body_0" for q in g.loops) if not ref else ref["uv"]; ref["uv"] = l[s.uv].uv.copy()
            f.material_index = s.slots.index("Body_0"); n += 1
    s.log.append(f"stripe over the boot in the body colour: {n} faces"); assert n; out(s)
def shale():
    s = op("ShaleCoupe"); n = 0
    for fs, lo, hi in s.islands():
        if len(fs) in (6, 12) and abs(lo[0] - 1.562) < .003 and abs(hi[2] - .764) < .003:          # a box in the engine bay came through the bonnet
            for v in {v for f in fs for v in f.verts}:
                if v.co.z > .76: v.co.z -= .02; n += 1
    assert n, "box"; s.log.append(f"box under the bonnet down: {n} points")
    out(s)
if __name__ == "__main__":
    F = {"HarborSport": harbor, "ZenkiTourer": zenki, "SherpaSix": sherpa, "SteelWedge": steel, "CrimsonStrike": strike, "ShaleCoupe": shale, **{c: only(c) for c in ("SableGTX", "OnyxRacer", "SunRoadster")}}
    for c in A: TB = surf(Kit(BON[c]["fbx"])) if c in BON else None; F[c]()          # the bonnet first: opening a kit empties the scene
