"""pool_pack.py (28 Dec 2026): after pool.py, `export_sites.py -- pool shells` and pool_doors.py: the doors (porch, the first metres of rock, the hills
with every door cut in), the insides, their water -> work/pool/gen/out_*.npz, and mt_loader/plugins/explore_pool.inc.   python pool_pack.py"""
import os, sys, json, glob
import numpy as np
import shapely as sh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from skimage.measure import marching_cubes
import parts, gen, porch, pool
from kit import rot, seg, room, shaft, noise
from find_mines import xf
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/pool"; G = W + "/gen"; REPO = os.path.abspath(H + "/../../.."); OFF = np.array([-5120.03, 1231.48, -221.80]); X0, ST = pool.X0, gen.ST
[os.remove(p) for p in glob.glob(G + "/out_*.npz")]; NOCOL = set(); NEW = ("Cavein", "Boarded", "Beam", "Stage")   # kit pieces the mines' own import does not have yet
def out(name, v, t, slots, **k): np.savez_compressed(f"{G}/out_{name}.npz", v=v, t=t, slots=np.array(slots), **k)
def soup(S): return [np.concatenate(q) for q in (S.v, S.t, S.c, S.k)]
for n in NEW: v, t, c, _ = soup(parts.PARTS[n]); out("SM_EX_K_" + n, v, t, ["Kit"], c=c)
IN = [json.load(open(p)) for p in sorted(glob.glob(W + "/p??.json"))]; DOOR = json.load(open(W + "/doors.json"))
# ---- the insides ----
def sheet(name, m, z):
    X, Y = np.meshgrid(np.arange(X0 + .25, gen.HI[0], .5), np.arange(gen.LO[1], gen.HI[1], .5), indexing="ij"); Z = np.full(X.shape, z); f = np.minimum.reduce([seg(X, Y, Z, *q) for q in m["P"]] + [room(X, Y, Z, *q) for q in m["Rm"]] + [shaft(X, Y, Z, *q) for q in m["Sh"]]); c = np.stack([X[f < .45], Y[f < .45]], 1); v, t = [], []; assert len(c)
    for y in np.unique(c[:, 1]):
        x = np.sort(c[c[:, 1] == y][:, 0]); cut = np.where(np.diff(x) > .505)[0]
        for a, b in zip(np.r_[0, cut + 1], np.r_[cut, len(x) - 1]): n = len(v); v += [(x[a] - .25, y - .25, z), (x[b] + .25, y - .25, z), (x[b] + .25, y + .25, z), (x[a] - .25, y + .25, z)]; t += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    out(name, np.array(v, float), np.array(t), ["Water"]); NOCOL.add(name)
for m in IN:
    i = m["spec"]["id"]; D = np.load(f"{G}/low_{i}.npz"); assert abs(D["rim"][:, 0] - X0).max() < .06, i; out("SM_EX_In_" + i, D["v"], D["t"], ["Rock"], c=D["c"]); m["levels"] = []
    if m["water"] is not None: m["levels"] = [m["water"], m["water"] - 3.3]; [sheet(f"SM_EX_InPool_{i}_{k}", m, z) for k, z in enumerate(m["levels"])]   # high, knee-deep; the third variant is dry
# ---- the doors ----
class Front(gen.Mine):
    def __init__(s, XE, SH): s.sp = dict(id="front", seed=0); s.P = [((-6, 0, 0), (X0 + 2.2, 0, 0), 1.95, 3.7)]; s.Rm, s.Sh, s.XE, s.SH = [], [], pool.X0 + .4, SH
def front(t):
    """the rock from the porch's last wall to X0 and half a metre into the inside, where a timber set hides the seam"""
    _, XE, SH = porch.dims(t); f = Front(XE, SH); D = f.field(); a, b = int(round((SH - gen.LO[0]) / ST)), int(round((X0 + .5 - gen.LO[0]) / ST)); v, t, _, _ = marching_cubes(D[a:b + 1], 0, spacing=(ST,) * 3); v = v + gen.LO + [a * ST, 0, 0]
    p = v[t]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; g = f.at(p.mean(1) + n * .3) > 0; t = t[:, ::-1] if g.mean() > .5 else t; c = p.mean(1); up = n[:, 2] * (-1 if g.mean() > .5 else 1) > .7
    return v, t, np.clip(np.where(up[:, None], (.46, .37, .27), (.48, .39, .30)) * (1 + .13 * np.sin(c[:, 2:] * 2.2 + c[:, :1] * .3)), 0, 1)
STY = ["timber", "boards", "arch", "fallen", "brick", "steel"]; keep = {m["site"]: m["door"] for m in gen.MINES}; r = np.random.default_rng(12)
rest = [k for k in range(len(DOOR)) if DOOR[k]["spot"] not in keep]; mix = [STY[i % 6] for i in range(len(rest))]; r.shuffle(mix); style = {k: keep.get(DOOR[k]["spot"]) for k in range(len(DOOR))}; style.update(dict(zip(rest, mix)))
for k, d in enumerate(DOOR):
    v, t, c, _ = soup(porch.porch(d["face"][1], 300 + k, style[k])); out(f"SM_EX_Door_{k:02d}", v, t, ["Porch"], c=c); v, t, c = front(d["face"][1]); out(f"SM_EX_Front_{k:02d}", v, t, ["Rock"], c=c); d["yaw"] = float(np.degrees(np.arctan2(d["inward"][1], d["inward"][0])))
# ---- the hills ----
HM = json.load(open(H + "/work/hills.json")); rows = {}; HILLS = []
for l in open(REPO + "/static_meshes_parts/sm_00000.jsonl"):
    if "SM_DirtLowHillA_Dirt" in l or "SM_DirtMoundD" in l: q = json.loads(l); rows[q["actor_label"]] = q
for lab in dict.fromkeys(d["hill"] for d in DOOR):
    r = rows[lab]; q = HM[r["asset_key"]]["secs"][0]; sc = np.array([r["ScaleX"], r["ScaleY"], r["ScaleZ"]]); lv, n, uv = [np.array(q[k], float) for k in ("v", "n", "uv")]; t = np.array(q["t"]).reshape(-1, 3); assert (sc > 0).all() and len(HM[r["asset_key"]]["secs"]) == 1
    wv = xf(r, lv); lv = lv * sc / 100; n = n / sc; n /= np.linalg.norm(n, axis=1)[:, None]; Vn, Nn, Un, Tn = list(lv), list(n), list(uv), []; holes = {}
    for k, d in enumerate(DOOR):   # every door of this hill: its hole in the plan (world x, y), per triangle
        if d["hill"] != lab: continue
        a = np.radians(d["yaw"]); R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]); L = (wv - d["p"]) @ R.T; f = d["face"]; back = lambda p: (np.array(p) @ R[:2, :2]) + d["p"][:2]; want = 2 * porch.W * (porch.CUT - porch.LO) / f[1]; got = 0
        lo, hi = L[t].min(1), L[t].max(1)
        for i in np.where((lo[:, 0] < 9) & (hi[:, 0] > -3) & (lo[:, 1] < 3) & (hi[:, 1] > -3))[0]:
            p = L[t[i]]; P = Polygon(p[:, :2])
            if P.area < 1e-6: continue
            z = np.linalg.solve(np.c_[p[:, :2], np.ones(3)], p[:, 2])
            if abs(z[2]) > 1. or abs(z[0] - f[1]) > .1: continue
            q4 = Polygon([((q - z[2] - z[1] * y) / z[0], y) for q, y in ((porch.LO, -porch.W), (porch.CUT, -porch.W), (porch.CUT, porch.W), (porch.LO, porch.W))]); g = P.intersection(q4).area
            if g > 1e-4: got += g; holes.setdefault(i, []).append(Polygon([back(c) for c in q4.exterior.coords]))
        assert abs(got - want) < .03 * want, (k, "the hole leaves the hill's face", got, want)
    for i, hs in holes.items():
        tri = t[i]; o = wv[tri][:, :2].mean(0); p = wv[tri][:, :2] - o; P = Polygon(p); M = np.linalg.inv(np.r_[p.T, np.ones((1, 3))]); w3 = wv[tri]; up = np.cross(w3[1] - w3[0], w3[2] - w3[0])[2] > 0; left = P.difference(unary_union([sh.affinity.translate(q, *-o) for q in hs]))
        for q3 in sh.constrained_delaunay_triangles(left).geoms:
            e = np.array(q3.exterior.coords)[:3]; b = (M @ np.c_[e, np.ones(3)].T).T; j = len(Vn); Vn += list(b @ lv[tri]); Nn += list(b @ n[tri]); Un += list(b @ uv[tri]); d2 = (e[1] - e[0])[0] * (e[2] - e[0])[1] - (e[1] - e[0])[1] * (e[2] - e[0])[0] > 0; Tn.append((j, j + 1, j + 2) if d2 == up else (j, j + 2, j + 1))
    T2 = np.concatenate([np.delete(t, list(holes), 0), np.array(Tn)]); V2 = np.array(Vn); fw = V2[T2]; same = np.einsum("ij,ij->i", np.cross(fw[:, 1] - fw[:, 0], fw[:, 2] - fw[:, 0]), np.array(Nn)[T2].mean(1)) > 0; T2 = T2 if same.mean() > .5 else T2[:, ::-1]; name = "SM_EX_DoorHill_" + lab.replace("SM_", "").replace("DirtLowHillA_", "")
    out(name, V2, T2, ["Hill"], n=np.array(Nn), uv=np.array(Un)); HILLS.append((lab, name, r)); print(name, len(t), "->", len(T2), "tris,", sum(map(len, holes.values())), "cuts,", sum(d["hill"] == lab for d in DOOR), "doors")
# ---- the plugin's list ----
own = sorted(os.path.basename(p)[4:-4] for p in glob.glob(G + "/out_*.npz")); KN = {"SM_EX_K_" + n for n, f in parts.FLAGS.items() if f == 3}; names = own + sorted("SM_EX_K_" + n for n in parts.PARTS if n not in NEW); ix = {n: i for i, n in enumerate(names)}
fl = lambda v: (lambda s: s + ("" if "." in s else ".") + "f")(("%.2f" % v).rstrip("0").rstrip("."))
P, LA, HI, IS, VA, VH, DO = [], [], [], [], [], [], []
piece = lambda n, q=(0, 0, 0, 0, 0, 0, 1, 1, 1), g=-1: P.append("{{%d, %s, %d}, %d}" % (ix[n], ", ".join(fl(x) for x in (q[0] * 100, q[1] * 100, q[2] * 100, q[4], q[3], q[5], *q[6:9])), 3 if n in KN or n in NOCOL else 0, g))
setx = lambda x: ("SM_EX_K_Set", (x, 0, 0, 0, 0, 0, 1, 1.93 / 1.3, 3.7 / 2.7 * .98))
for m in IN:
    i = m["spec"]["id"]; a, b, c, d = len(P), len(LA), len(HI), len(VA); piece("SM_EX_In_" + i); [piece(f"SM_EX_InPool_{i}_{k}", g=30 + k) for k in range(len(m["levels"]))]; piece(*setx(X0 + .1)); piece(*setx(X0 + 2.5))
    for q, g in sorted(zip(m["pl"], m["grp"]), key=lambda q: np.hypot(q[0][1], q[0][2]) + 3 * abs(q[0][3])): piece("SM_EX_K_" + q[0], q[1:], g)
    rr = np.random.default_rng(m["spec"]["seed"])
    for k, (x, y, z, yaw, w, h) in enumerate(m["plugs"]): piece("SM_EX_K_" + ("Cavein" if rr.uniform() < .55 else "Boarded"), (x, y, z, yaw, 0, 0, 1, w / 1.3 * 1.04, h / 2.7 * 1.02), 22 + k)
    LA += ["{%s, %d}" % (", ".join(fl(x) for x in (l[0] * 100, l[1] * 100, l[2] * 100, l[3], l[4])), g) for l, g in zip(m["lamps"], m["lgrp"])]; HI += ["{%s}" % ", ".join(fl(x * 100) for x in h[:3]) for h in m["hide"]]
    for v in m["var"]: e = len(VH); VH += v["hide"]; VA.append("{0x%xu, %d, %d, %d, %d}" % (v["on"], v["water"], e, len(VH), v["one"]))
    lev = (m["levels"] + [0, 0])[:2]; IS.append('{"%s", %d, %d, %d, %d, %d, %d, %d, %d, {%s, %s}, %d}' % (m["spec"]["name"], a, len(P), b, len(LA), c, len(HI), d, len(VA), *(fl(z * 100) for z in lev), len(m["levels"])))
for k, d in enumerate(DOOR):
    p = (np.array(d["p"]) + OFF) * 100; a = len(P); XF, XE, _ = porch.dims(d["face"][1]); piece(f"SM_EX_Front_{k:02d}"); piece(f"SM_EX_Door_{k:02d}"); piece("SM_EX_K_Lantern", (XF - .75, 1.5, 2.45, 0, 0, 0, 1, 1, 1)); [piece(*setx(x)) for x in np.arange(X0 - 2.3, XE + .3, -2.4)]
    DO.append('{"mine%02d", %.1f, %.1f, %.1f, %.4f, %d, %d, %d, %s, 0x%xu}' % (d["spot"], *p, d["yaw"], [h[0] for h in HILLS].index(d["hill"]), a, len(P), fl((XF - .75) * 100), sum(1 << int(n[1:]) for n in d["fits"])))
hr = [(np.array([r["X"], r["Y"], r["Z"]]) + OFF * 100, r) for _, _, r in HILLS]; path = lambda n: "Pool" if n in own else "Sites"
inc = ["// GENERATED by dc_work/explore/sites/pool_pack.py -- edit the generators, not this", "#pragma once", "namespace pool {", "static const wchar_t* kMesh[] = {%s};" % ", ".join('L"/Game/DC/Explore/%s/%s.%s"' % (path(n), n, n) for n in names),
       "struct Piece { SPiece p; int grp; }; struct Lamp { float x, y, z, power, kind; int grp; };   // grp -1 always there, else a bit of the variant's `on` (30, 31: the water, high and low)", "static const Piece kPiece[] = {\n%s};" % ",\n".join(P), "static const Lamp kLamp[] = {%s};" % ", ".join(LA), "static const SHide kHide[] = {%s};" % ", ".join(HI),
       "struct Var { uint32_t on; int water, h0, h1, one; };   // water 0 high, 1 low, 2 none; its hiding places kVarHide[h0, h1) (numbers within the inside); one = how many of them a one-winch suit reaches", "static const Var kVar[] = {%s};" % ", ".join(VA), "static const uint8_t kVarHide[] = {%s};" % ", ".join(map(str, VH)),
       "struct In { const char* name; int p0, p1, l0, l1, h0, h1, v0, v1; float level[2]; int levels; };", "static const In kIn[] = {\n%s};" % ",\n".join(IS), "struct Door { const char* id; double x, y, z, yaw; int hill, p0, p1; float lampx; uint32_t fits; };   // fits: bit k = inside k has room behind it", "static const Door kDoor[] = {\n%s};" % ",\n".join(DO),
       "static const SHill kHill[] = {%s};" % ", ".join('{"%s", %d, %.1f, %.1f, %.1f, %.3f}' % (r["asset_key"], ix[n], *p, r["Yaw"]) for (l, n, _), (p, r) in zip(HILLS, hr)), "}"]
open(REPO + "/mt_loader/plugins/explore_pool.inc", "w").write("\n".join(inc) + "\n"); json.dump(sorted(NOCOL), open(G + "/nocol.json", "w")); print(len(own), "meshes,", len(P), "pieces,", len(DO), "doors,", len(IS), "insides,", len(VA), "variants")
# the hiding places with what is solid round them in each furnishing, for hide_check.py
I3 = np.eye(3).tolist(); HC = {}
for m in IN:
    i = m["spec"]["id"]
    for side in (0, 1): HC[f"{i}_{side}"] = dict(hide=[(h[:3], h[3]) for h, g in zip(m["hide"], m["hgrp"]) if (g < 0 and not side) or (g >= 0 and g % 2 == side)], solid=[("SM_EX_In_" + i, I3, [0, 0, 0])] + [("SM_EX_K_" + q[0], (rot(*q[4:7]) * q[7:10]).tolist(), q[1:4]) for q, g in zip(m["pl"], m["grp"]) if "SM_EX_K_" + q[0] not in KN and (g < 0 or g >= 18 or g % 2 == side)])
json.dump(HC, open(G + "/hides.json", "w"))
