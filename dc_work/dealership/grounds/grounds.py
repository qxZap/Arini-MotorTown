"""29 Dec 2026: the ground round the three buildings that stand on old car parks (both dealers, the police station): grass over the rest
of the lot, the drives left as drives, and the police helipad with its footway. One closed solid per site.
    .venv315/Scripts/python.exe dc_work/dealership/grounds/grounds.py      -> grounds.npz, plan.json (rows), plan_<site>.png
Frame per site = its building's (x, d, z) m, z 0 = the lot's asphalt."""
import json, math, os, random, sys
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, polygonize
HERE = os.path.dirname(os.path.abspath(__file__)); DC = os.path.dirname(os.path.dirname(HERE)); MET = DC + "/metropolis"; sys.path[:0] = [MET, HERE]
import design
from lots import OFF
L = json.load(open(MET + "/layout.json")); CZ, GZ, G = 5.06, 312.0, .001
TOP, IN, EDGE, BOT = .085, .8, -.02, -.10             # grass 5 mm under the pavement; it falls to its neighbour over IN; where that is bare asphalt it dips under
COL = dict(grass=(.24, .40, .16), asph=(.075, .075, .08), pave=(.50, .49, .46), white=(.85, .85, .82), kerb=(.42, .41, .39))
X2 = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
def frame(site):
    if site == "Police":
        S = json.load(open(DC + "/police/police.json"))["site"]; Q = math.radians(S["yaw"]); c, s = math.cos(Q), math.sin(Q); a0, b0 = S["building_at"]
        return 11, S["level"], (lambda x, d: (S["corner_uv"][0] + (a0 - x) * c - (b0 - d) * s, S["corner_uv"][1] + (a0 - x) * s + (b0 - d) * c)), design.YAW + S["yaw"] + 180
    S = json.load(open(DC + f"/dealership/dealership_bays{'_eu' if site == 'EU' else ''}.json", encoding="utf8"))["site"]; Q = math.radians(S["yaw"]); c, s = math.cos(Q), math.sin(Q); a0, b0 = S["offset"]
    return S["lot"], S["level"], (lambda x, d: (S["corner_uv"][0] + (a0 + x) * c - (b0 + d) * s, S["corner_uv"][1] + (a0 + x) * s + (b0 + d) * c)), design.YAW + S["yaw"]
def tops(T, x, d):
    """highest surface under 15 cm at (x, d); -9 = nothing"""
    s = T[(T[..., 0].min(1) <= x) & (T[..., 0].max(1) >= x) & (T[..., 1].min(1) <= d) & (T[..., 1].max(1) >= d)]
    if not len(s): return -9.
    a, b, c = s[:, 0], s[:, 1], s[:, 2]; ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); g = abs(ar) > 1e-9; ar = np.where(g, ar, 1)
    w = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (d - a[:, 1]) * (c[:, 0] - a[:, 0])) / ar; v = ((b[:, 0] - a[:, 0]) * (d - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / ar
    h = np.where(g & (w >= -1e-6) & (v >= -1e-6) & (w + v <= 1 + 1e-6), a[:, 2] + w * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]), -9.); h = h[h < .15]; return h.max() if len(h) else -9.
PAD = (-34.0, 30.0)
def site(name, Z, out, plan, rnd):
    i, level, uv, yaw = frame(name); o = np.array(uv(0, 0)); M = np.array([np.array(uv(1, 0)) - o, np.array(uv(0, 1)) - o]); I = np.linalg.inv(M); assert abs(np.linalg.det(M) - 1) < 1e-6
    lot = Polygon((np.array(L["parking"][i]["poly"]) - o) @ I); lo, hi = np.array(lot.bounds[:2]) - 4, np.array(lot.bounds[2:]) + 4; T = []; hu = np.array(L["parking"][i]["poly"]); u0, u1 = hu.min(0) - 5, hu.max(0) + 5
    for k in Z.files:
        if k[0] == "V":
            t = Z[k][Z["T" + k[1:]]].astype(float); m = (t[..., 0].max(1) > u0[0]) & (t[..., 0].min(1) < u1[0]) & (t[..., 1].max(1) > u0[1]) & (t[..., 1].min(1) < u1[1]) & (t[..., 2].min(1) > 4.9)
            if m.any(): t = t[m]; xy = (t[..., :2] - o) @ I; T.append(np.concatenate([xy, t[..., 2:] - CZ], -1))
    street = np.concatenate(T); mine = np.load(HERE + "/lot_police.npz" if name == "Police" else DC + f"/dealership/out/lot_{name}_new.npz")["P"]
    low = mine[(mine[..., 2].max(1) < .3)]; ar = X2(low[:, 1] - low[:, 0], low[:, 2] - low[:, 0]); slab = unary_union([Polygon(t[:, :2]).buffer(.002) for t in low[abs(ar) > 1e-5]]).buffer(.3, join_style=2).buffer(-.3, join_style=2)
    slab = unary_union([Polygon(g.exterior) for g in shapely.get_parts(slab) if g.area > 1]); hard = {}
    if name == "EU": keep = box(60, 11.6, 120, 21.9)                                                          # the drive on the right
    elif name == "US": keep = unary_union([box(-40, 22.6, 0, 31.2), box(-17.4, -19, 0, 31.2)]).buffer(-1.5).buffer(1.5)   # the drive on the left and the way out along the forecourt
    else:
        keep = box(-12.5, 53.0, -4.6, 90)      # the way in goes on to the old entrance on the back street: a drive through, both kerb openings used
        c = Point(*PAD); r = lambda q: c.buffer(q, quad_segs=24); H = unary_union([box(PAD[0] - 4, PAD[1] - 5.5, PAD[0] - 2.6, PAD[1] + 5.5), box(PAD[0] + 2.6, PAD[1] - 5.5, PAD[0] + 4, PAD[1] + 5.5), box(PAD[0] - 2.6, PAD[1] - .7, PAD[0] + 2.6, PAD[1] + .7)])
        way = unary_union([LineString([(-25.5, 39.5), (-20, 48), (-10, 48)]).buffer(1.25, join_style=2, cap_style=2), box(-13.8, -30, -11, 49.25)])         # pad -> crossing to the yard gate; and along the way in to the avenue
        white = unary_union([r(13).difference(r(12.2)), H]); hard = {"white": white, "asph": r(14).difference(white), "kerb": r(14.35).difference(r(14)), "pave": way.difference(r(14.35))}
    reg = lot.difference(slab).difference(keep); reg = unary_union([g.buffer(-.4, join_style=2).buffer(.4, join_style=2) for g in shapely.get_parts(reg)]); reg = unary_union([Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area > 1]) for g in shapely.get_parts(reg) if g.area > 12])
    reg = shapely.set_precision(reg.buffer(.03, join_style=2).simplify(.01), G); lines = [shapely.segmentize(reg.boundary, 1.0), shapely.segmentize(reg.buffer(-IN, join_style=2).boundary, 2.0)] + [g.intersection(reg).boundary for g in hard.values()]
    net = shapely.node(shapely.set_precision(shapely.union_all([shapely.set_precision(q, G) for q in lines], grid_size=G), G)); faces = [f for f in polygonize(net) if reg.contains(f.representative_point())]; assert abs(sum(f.area for f in faces) - reg.area) < .5, (name, sum(f.area for f in faces), reg.area)
    V, K, Ts, Cs = [], {}, [], []; bd = reg.boundary; tb = np.concatenate([street, mine]); lowest = []
    def vid(x, y):
        k = (round(x / G), round(y / G))
        if k not in K:
            z = TOP
            if bd.distance(Point(x, y)) < .004:
                h = max([tops(tb, x + .13 * math.cos(a), y + .13 * math.sin(a)) for a in np.arange(8) * math.pi / 4 if not reg.contains(Point(x + .13 * math.cos(a), y + .13 * math.sin(a)))] or [0]); z = min(TOP, h - .006) if h > .012 else EDGE; lowest.append(z)
            K[k] = len(V); V.append((x, y, z))
        return K[k]
    for f in faces:
        p = f.representative_point(); kind = next((k for k, g in hard.items() if g.contains(p)), "grass")
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(f)):
            q = [vid(*a[:2]) for a in list(shapely.geometry.polygon.orient(t, 1.0).exterior.coords)[:3]]
            if len(set(q)) == 3: Ts.append(q); Cs.append(COL[kind])
    n = len(V); nt = len(Ts); E = {(a, b) for t in Ts for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}; assert len(E) == 3 * nt, "an edge used twice the same way"
    V += [(x, y, BOT) for x, y, _ in V]
    for t in Ts[:nt]: Ts.append([t[2] + n, t[1] + n, t[0] + n]); Cs.append(COL["grass"])
    for a, b in E:
        if (b, a) not in E: Ts += [[b, a, a + n], [b, a + n, b + n]]; Cs += [COL["grass"]] * 2
    if name == "Police":                                                                                   # the painted crossing over the way in, thin closed bars on it
        for x in np.arange(-11.3, -4.0, 1.0):
            k = len(V); V += [(x + a, 46.75 + b, z) for z in (.02, .052) for a, b in ((0, 0), (.5, 0), (.5, 2.5), (0, 2.5))]; q = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)] + [t for j in range(4) for t in ((j, (j + 1) % 4, (j + 1) % 4 + 4), (j, (j + 1) % 4 + 4, j + 4))]
            Ts += [[k + c_ for c_ in t] for t in q]; Cs += [COL["white"]] * 12
        for x0, x1, d0, d1 in ((-12.35, -4.6, -16.2, -18.2), (-11.8, -4.6, 53.4, 55.4)):                      # both ends of the way in: a 2 m wedge instead of its 4 cm edge
            k = len(V); V += [(x, d, z) for z in (0, 1) for x, d in ((x0, d0), (x1, d0), (x1, d1), (x0, d1))]; V[k:] = [(x, d, BOT if not z else (.04 if d == d0 else -.01)) for x, d, z in V[k:]]
            q = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)] + [t for j in range(4) for t in ((j, (j + 1) % 4, (j + 1) % 4 + 4), (j, (j + 1) % 4 + 4, j + 4))]
            if d1 < d0: q = [t[::-1] for t in q]
            Ts += [[k + c_ for c_ in t] for t in q]; Cs += [COL["asph"]] * 12
    V, Ts = np.array(V), np.array(Ts); from collections import Counter
    c2 = Counter((int(a), int(b)) for t in Ts for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); assert all(v == 1 and c2[(b, a)] == 1 for (a, b), v in c2.items()), "not closed"
    up = V[Ts]; nz = X2(up[:, 1] - up[:, 0], up[:, 2] - up[:, 0]); assert (nz[(up[..., 2].min(1) > -.03) & (abs(up[..., 2] - .02).max(1) > 1e-6)] > -1e-9).all(), "a top facing down"
    vol = np.einsum("ij,ij->i", V[Ts[:, 0]], np.cross(V[Ts[:, 1]], V[Ts[:, 2]])).sum() / 6; assert vol > 0
    # nothing of the street comes through: every raised street face inside the region stays under the grass
    rs = [Polygon(t[:, :2]) for t in street if t[:, 2].max() > .06 and abs(X2(t[1] - t[0], t[2] - t[0])) > 1e-5]; inner = reg.buffer(-.08); bad = sum(p.intersection(inner).area for p in rs if p.intersects(inner)); assert bad < .05, (name, "raised street under the grass", bad)
    out[f"V_{name}"], out[f"T_{name}"], out[f"C_{name}"] = V.astype(np.float32), Ts.astype(np.int32), np.array(Cs, np.float32)
    # ---- rows
    def ed(x, d): w = design.to_world(*[k / 1000 for k in uv(x, d)]); return [round(float(k) * 100 - q, 1) for k, q in zip(w, OFF)]
    lab = f"Mangalia_{'PoliceGround' if name == 'Police' else name + 'DealerGround'}"
    def row(path, label, x, d, z, y, s=1.0): X, Y = ed(x, d); n_ = path.rsplit("/", 1)[1]; return dict(asset_path=f"{path}.{n_}", asset_key=n_, actor_label=label, X=X, Y=Y, Z=round(GZ + z * 100, 1), Pitch=0.0, Roll=0.0, Yaw=round((y + yaw + 180) % 360 - 180, 3), ScaleX=s, ScaleY=s, ScaleZ=s, folder="Mangalia/Grounds")
    add = [row(f"/Game/DC/Metropolis/Grounds/SM_GRD_{name}", lab, 0, 0, 0, 0)]; grass = reg.difference(unary_union(list(hard.values()))) if hard else reg; pts = []
    have = [((np.array([r["u"], r["v"]]) - o) @ I) for r in json.load(open(HERE + "/lots.json")) if r["lot"] == i and r["key"] not in ("ParkingSmall", "EVCharger") and abs(r["Z"] - GZ) < 60]
    def scatter(n_, room, gap, ok):
        g = grass.buffer(-room); b = g.bounds; k = 0
        for _ in range(9000):
            if k == n_ or g.is_empty: break
            p = (rnd.uniform(b[0], b[2]), rnd.uniform(b[1], b[3]))
            if g.contains(Point(p)) and ok(p) and all(math.dist(p, q) > max(gap, w) for q, w in pts) and all(math.dist(p, q) > 1.5 for q in have): pts.append((p, gap)); k += 1; yield p
    pad = (lambda p, r_: math.dist(p, PAD) > r_) if name == "Police" else (lambda p, r_: True); back = {"EU": lambda p: p[1] > 36, "US": lambda p: p[1] > 48, "Police": lambda p: True}[name]
    for j, p in enumerate(scatter({"EU": 14, "US": 9, "Police": 20}[name], 2.6, 7.5, lambda p: back(p) and pad(p, 24))): add.append(row("/Game/DC/Meshes/NatureGreen/" + rnd.choice(("SM_tree_01", "SM_tree_03", "SM_tree_04", "SM_Tree_07")), f"{lab}_Tree_{j:02d}", *p, TOP - .06, rnd.uniform(0, 360), round(rnd.uniform(.75, 1.15), 3)))
    for j, p in enumerate(scatter({"EU": 26, "US": 24, "Police": 34}[name], 1.1, 1.6, lambda p: pad(p, 17.5))): add.append(row("/Game/DC/Meshes/NatureGreen/SM_bush_01", f"{lab}_Bush_{j:02d}", *p, TOP - .04, rnd.uniform(0, 360), round(rnd.uniform(.6, 1.0), 3)))
    if name == "Police":
        for j, a in enumerate((60, 240)): x, d = PAD[0] + 20 * math.cos(math.radians(a)), PAD[1] + 20 * math.sin(math.radians(a)); add.append(row("/Game/DC/Actors/LampStreet", f"{lab}_Lamp_{j}", x, d, TOP - .02, a + 90))
    e = plan["levels"].setdefault(level, {"move": [], "add": [], "remove": []}); e["add"] += add
    rm = [r for r in json.load(open(HERE + "/lots.json")) if r["lot"] == i and r["inside"] > 0 and r["key"] in ("ParkingSmall", "EVCharger") and r["file"].startswith("smmang_" + level)]
    for r in rm:
        for k, l in enumerate(open(f"D:/MTLiveMap/static_meshes_parts/{r['file']}", encoding="utf8")):
            if k == r["line"]: q = json.loads(l); assert q["actor_label"] == r["label"]; e["remove"].append(q); break
    print(f"{name:7s} lot {i} {level}: grass {grass.area:.0f} m2 of the lot's {lot.area:.0f}, {len(Ts)} triangles, edge z {min(lowest):.3f}..{max(lowest):.3f}, add {len(add)}, remove {len(rm)}")
    return lot, slab, keep, reg, hard, pts, have, street, mine
if __name__ == "__main__":
    Z = np.load(MET + "/surface_mesh.npz"); out, plan, rnd = {}, {"levels": {}, "conflicts": [], "inputs": {"generator": "dc_work/dealership/grounds/grounds.py"}}, random.Random(29)
    D = {n: site(n, Z, out, plan, rnd) for n in ("EU", "US", "Police")}
    np.savez_compressed(HERE + "/grounds.npz", **out); json.dump(plan, open(MET + "/level_merge/level_merge_grounds29.json", "w"), indent=1)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(27, 10))
    def P(a, g, c, **k):
        for q in shapely.get_parts(g):
            if q.geom_type == "Polygon": a.add_patch(plt.Polygon(np.array(q.exterior.coords), fc=c, ec="k", lw=.4, **k)); [a.add_patch(plt.Polygon(np.array(h.coords), fc="w", ec="k", lw=.4)) for h in q.interiors]
    for a, (n, (lot, slab, keep, reg, hard, pts, have, st, mi)) in zip(ax, D.items()):
        P(a, lot, "#555"); P(a, reg, "#6a9a4a"); P(a, slab, "#bbb"); [P(a, g.intersection(reg), dict(white="w", asph="#333", pave="#d8cfae", kerb="#999")[k]) for k, g in hard.items()]
        [a.plot(*p, "o", c="#1d4d12", ms=13 if w > 5 else 4) for p, w in pts]; a.plot(*np.array(have).T, ".", c="r", ms=2); a.set_aspect("equal"); a.invert_yaxis(); a.set_title(n); a.autoscale_view()
    plt.tight_layout(); plt.savefig(HERE + "/plan.png", dpi=60)
