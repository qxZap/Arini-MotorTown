"""crane_check.py (21 Dec 2026, deploy AD): the crane's clearance gate. Fails (exit 1) on any coplanar overlap inside a
part, or any interpenetration / gap under 5 mm between parts that are not joined, over the whole cycle the plugin plays:
deploying, fishing (the hook block swinging with the tow, tow_sim.py's tilts), hauling, retracting, folding, and a full
slew sweep. On success it writes crane_check.ok = sha1 of fish_models.py; fish_stage.py refuses to stage without it.

    blender -b --python dc_work/fishing/crane_check.py
"""
import hashlib, json, math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fish_models as fm
import sim_plugin as sp
# 23 Dec c: CC_BIG=1 checks the Big Trawler Net Crane's own arm (crane_big.py) instead; writes crane_check_big[_trawler].ok
BIG = bool(os.environ.get("CC_BIG"))
if BIG:
    import crane_big
    crane_big.patch(fm)

GAP = 0.005                                     # m: the least distance between two separate parts
JOINED = {("S3", "Wire"), ("Wire", "Hook")}      # the whip line leaves S3's sheave and carries the hook block: they touch
Sm = Matrix.Diagonal((1, -1, 1, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
BUILD = {"Base": fm.crane_base, "Slew": fm.crane_slew, "S1": fm.crane_s1, "S2": fm.crane_s2, "S3": fm.crane_s3,
         "Hook": lambda: fm.hook_block(ring=False), "Ring": fm.towing_ring, "Swivel": fm.towing_swivel, "Wire": fm.hoist_wire, "Gauge": fm.gauge_needle}
# 21 Dec AE: the hook block's body and its towing ring are checked as two parts -- the ring is linked through the throat and
# must keep 5 mm off the hook everywhere (it went THROUGH the hook's bar before)
ONLY = os.environ.get("CC_ONLY")
# AI: CC_BOAT=trawler checks the crane as the trawler carries it -- scaled (CC_SCALE, fishing.hpp CraneScale), at its
# factory mount (CC_MOUNT, vehicle cm), with the x4 net bundle on the hook (CC_NETSIZE) -- against the trawler's own
# meshes (deck, hold, hatch lid, gangways, stair lid, mast...). Pass writes crane_check_trawler.ok.
BOAT = os.environ.get("CC_BOAT")
MOUNT = tuple(float(x) for x in os.environ.get("CC_MOUNT", "-1633,0,170.2").split(",")) if BOAT else (0, 0, 0)
CS = float(os.environ.get("CC_SCALE", "2.5")) if BOAT else 1.0
NSIZE = float(os.environ.get("CC_NETSIZE", "4")) if BOAT else 1.66
if ONLY: BUILD = {k: v for k, v in BUILD.items() if k == ONLY} or {"RollDrum": fm.roll_drum, "RollWrap": fm.roll_wrap}.get(ONLY) and {ONLY: {"RollDrum": fm.roll_drum, "RollWrap": fm.roll_wrap}[ONLY]}   # AP: the roll net's own parts (per-part checks only)
if BOAT and not ONLY: BUILD["Bag"] = fm.bag_stowed           # the bundle as it hangs on the hook (net size)
objs = {k: f().finish() for k, f in BUILD.items()}
hull = {}
if BOAT == "trawler":
    import glob
    for f in sorted(glob.glob(os.path.join(os.path.dirname(HERE), "factory", "trawler", "out", "SM_Trawler*.fbx"))):
        if "Walk" in f or "Dash" in f: continue              # the walk collision copy and the cabin dashboard
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f)
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type == "MESH" and not o.name.startswith("UCX_"): hull[o.name] = o
            elif o.name.startswith("UCX_"): bpy.data.objects.remove(o)
    print("CRANECHECK trawler parts:", ", ".join(sorted(hull)))
fails = []


# ---- 1. inside each part: no two faces of different pieces share a plane where they overlap ----
def coplanar(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    island = {}
    for f in bm.faces:
        if f.index in island: continue
        stack, k = [f], len(set(island.values()))
        while stack:
            g = stack.pop()
            if g.index in island: continue
            island[g.index] = k
            stack += [h for e in g.edges for h in e.link_faces if h.index not in island]
    bad = 0
    faces = list(bm.faces)
    for i, a in enumerate(faces):
        na, ca = a.normal, a.calc_center_median()
        for b in faces[i + 1:]:
            if island[a.index] == island[b.index] or abs(na.dot(b.normal)) < 0.9999: continue
            if abs((b.calc_center_median() - ca).dot(na)) > 0.0005: continue
            # same plane: do they overlap? (a's vertices in b's polygon or the other way, in the plane)
            ax = na.orthogonal().normalized(); ay = na.cross(ax)
            P = lambda v: (v.dot(ax), v.dot(ay))
            def inside(pt, poly):
                c, n = False, len(poly)
                for j in range(n):
                    (x1, y1), (x2, y2) = poly[j], poly[(j + 1) % n]
                    if (y1 > pt[1]) != (y2 > pt[1]) and pt[0] < (x2 - x1) * (pt[1] - y1) / (y2 - y1 + 1e-12) + x1: c = not c
                return c
            pa = [P(v.co) for v in a.verts]; pb = [P(v.co) for v in b.verts]
            cen = lambda pp: (sum(x for x, _ in pp) / len(pp), sum(y for _, y in pp) / len(pp))
            if inside(cen(pa), pb) or inside(cen(pb), pa) or any(inside(q, pb) for q in pa) or any(inside(q, pa) for q in pb):
                bad += 1
                if bad <= 8: print("CRANECHECK  coplanar", o.name, tuple(round(x, 3) for x in ca), tuple(round(x, 3) for x in na), len(a.verts), len(b.verts))
    bm.free()
    return bad


STATIC = {"Net": fm.net_deployed, "Bag": fm.bag_stowed, "Float": fm.net_float}   # coplanar check only (not in the cycle)
for k, f in STATIC.items():
    if ONLY and k != ONLY: continue
    o = f().finish(); n = coplanar(o)
    if n: fails.append(f"{k}: {n} coplanar overlapping face pair(s) between its pieces")
    print(f"CRANECHECK {k}: {len(o.data.polygons)} faces, coplanar overlaps {n}")
    bpy.data.objects.remove(o)
for k, o in objs.items():
    n = coplanar(o)
    if n: fails.append(f"{k}: {n} coplanar overlapping face pair(s) between its pieces")
    print(f"CRANECHECK {k}: {len(o.data.polygons)} faces, coplanar overlaps {n}")


if ONLY: sys.exit(1 if fails else 0)
# ---- 2. the cycle ----
def ue(M):
    m = Matrix(M); m[0][3] /= 100; m[1][3] /= 100; m[2][3] /= 100
    return Sm @ m @ Sm


def xf3(loc, P, Y, R):
    X, Yx, Z = sp.rot_axes(P, Y, R)
    return [[X[0], Yx[0], Z[0], loc[0]], [X[1], Yx[1], Z[1], loc[1]], [X[2], Yx[2], Z[2], loc[2]], [0, 0, 0, 1]]


def place(phi, psi, hd, bag=True):
    crane = sp.xf(MOUNT, 0, 0, (CS, CS, CS))
    jp = [phi[0], phi[1] + 180 - phi[0], phi[2] - phi[1] - 180]
    slew = sp.mul(crane, sp.xf((0, 0, 100), 0, psi))
    s1 = sp.mul(slew, sp.xf((0, 0, 25), -jp[0])); s2 = sp.mul(s1, sp.xf((0, 0, 220), -jp[1])); s3 = sp.mul(s2, sp.xf((0, 0, -200), -jp[2]))
    tip = sp.apply(s3, (0, 90, 171))
    fw = (math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0); rt = (-fw[1], fw[0], 0)   # hangHook keeps the crane's yaw (0 here)
    fw, rt = (1, 0, 0), (0, 1, 0)
    hf = sum(a * b for a, b in zip(hd, fw)); hr = sum(a * b for a, b in zip(hd, rt))
    R = math.degrees(math.asin(max(-1, min(1, -hr)))); P = math.degrees(math.atan2(hf, -hd[2]))
    def sc(M, k): return [[M[i][j] * (k if j < 3 else 1) for j in range(4)] for i in range(3)] + [M[3]]
    M = {"Base": crane, "Slew": slew, "S1": s1, "S2": s2, "S3": s3, "Wire": sc(xf3(tip, P, 0, R), CS),
         "Hook": sc(xf3([tip[i] + hd[i] * 35 * CS for i in range(3)], P, 0, R), CS),
         "Bag": sc(xf3([tip[i] + hd[i] * 115 * CS for i in range(3)], P, 0, R), NSIZE)}
    M["Gauge"] = sp.mul(crane, xf3([c * 100 for c in fm.GAUGE_C], 0, 0, GAUGE_ROLL[0]))   # the needle, at its current reading
    M["Ring"] = M["Swivel"] = M["Hook"]   # rigid in the hook's frame here (each linked piece keeps 5 mm off the next)
    for k, o in objs.items():
        o.matrix_world = ue(M[k]) if (k != "Bag" or bag) else ue(sp.xf((0, 0, -1e7), 0, 0))   # no bundle while the net is out


def lerp(a, b, t): u = sp.smoother(t); return tuple(x + (y - x) * u for x, y in zip(a, b))


frames = []                                                     # (label, phi, psi, hook dir)
down = (0, 0, -1)
for i in range(41): frames.append(("deploying", lerp(sp.P["FOLD"], sp.P["TRAWL"], i / 40), 0, down))
TOW = os.path.join(HERE, "render_ad", "tow_trawler.json" if BOAT == "trawler" else "tow_fisher.json")
tow = [F for F in json.load(open(TOW))["frames"] if F["phase"] == "tow"] if os.path.exists(TOW) else []
assert tow, f"no tow frames in {TOW} (run tow_sim.py first): the fishing poses would go unchecked"
for F in tow[::6]:                                              # fishing: the hook block swinging with the tow (crane frame)
    y = math.radians(F["byaw"]); h = F["hd"]
    hl = (h[0] * math.cos(y) + h[1] * math.sin(y), -h[0] * math.sin(y) + h[1] * math.cos(y), h[2])
    frames.append(("fishing", sp.P["TRAWL"], 0, hl))
seq = [sp.P["TRAWL"], sp.P["LIFT"], sp.P["OVER"], sp.P["STOW"], sp.P["FOLD2"]]
retr = []
for i in range(81):
    q = i / 80; k = min(3, int(q * 4)); retr.append(lerp(seq[k], seq[k + 1], q * 4 - k))
for ph in retr: frames.append(("retracting", ph, 0, down))
for ph in retr[::10]:                                           # folding from wherever the release came
    for j in range(11): frames.append(("folding", lerp(ph, sp.P["STOW"], j / 10), 0, down))
    for j in range(11): frames.append(("folding", lerp(sp.P["STOW"], sp.P["FOLD2"], j / 10), 0, down))
for ps in range(0, 361, 15):                                    # the slew turning the folded arm all the way round
    frames.append(("slew", sp.P["FOLD"], ps, down))
for ps in range(-45, 46, 15):                                   # the trawling arm always points astern (sternSlew): only
    frames.append(("slew", sp.P["TRAWL"], ps, down))            # a crane placed up to 45 deg off turns it at all

JOINED |= {("Bag", "Hook"), ("Bag", "Ring"), ("Bag", "Swivel"), ("Bag", "Wire")}   # the bundle hangs from the hook
names = list(objs)
pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if (a, b) not in JOINED and (b, a) not in JOINED]
DECK = {"SM_Trawler", "SM_Trawler_Back"}                    # the base plate stands on these (by design)
hpairs = [(a, h) for a in names for h in hull if not (a == "Base" and h in DECK)]
HT = {}
for h, o in hull.items():
    Wh = [o.matrix_world @ v.co for v in o.data.vertices]; HT[h] = (BVHTree.FromPolygons(Wh, [p.vertices for p in o.data.polygons]), Wh)
dg = bpy.context.evaluated_depsgraph_get()
worst = {}
GAUGE_ROLL = [0.0]
for n, (label, phi, psi, hd) in enumerate(frames):
    GAUGE_ROLL[0] = -135 + 270 * ((n * 37) % 100) / 100           # the needle over its whole range across the cycle
    place(phi, psi, hd, bag=label != "fishing")
    dg.update()
    W = {k: [o.matrix_world @ v.co for v in o.data.vertices] for k, o in objs.items()}
    T = {k: BVHTree.FromPolygons(W[k], [p.vertices for p in o.data.polygons]) for k, o in objs.items()}
    for a, b in pairs:
        if T[a].overlap(T[b]):
            fails.append(f"frame {n} ({label}, phi {tuple(round(x) for x in phi)}, slew {psi}): {a} and {b} interpenetrate"); continue
        d = min(min((T[b].find_nearest(v)[3] for v in W[a][::2]), default=9), min((T[a].find_nearest(v)[3] for v in W[b][::2]), default=9))
        if d < worst.get((a, b), (9,))[0]: worst[(a, b)] = (d, n, label)
        if d < GAP: fails.append(f"frame {n} ({label}): {a} and {b} only {d * 1000:.1f} mm apart")
    for a, h in hpairs:
        if a == "Bag" and label == "fishing": continue
        if T[a].overlap(HT[h][0]):
            fails.append(f"frame {n} ({label}, phi {tuple(round(x) for x in phi)}, slew {psi}): {a} hits the boat's {h}"); continue
        d = min((HT[h][0].find_nearest(v)[3] for v in W[a][::2]), default=9)
        if d < worst.get((a, h), (9,))[0]: worst[(a, h)] = (d, n, label)
        if d < GAP: fails.append(f"frame {n} ({label}): {a} only {d * 1000:.1f} mm from the boat's {h}")
for (a, b), (d, n, label) in sorted(worst.items(), key=lambda x: x[1][0])[:10]:
    print(f"CRANECHECK closest {a}-{b}: {d * 1000:.0f} mm (frame {n}, {label})")
print(f"CRANECHECK {len(frames)} poses, {len(pairs)} part pairs")
if fails:
    for f in fails[:40]: print("CRANECHECK FAIL", f)
    print(f"CRANECHECK FAILED: {len(fails)} problem(s)")
    sys.exit(1)
h = hashlib.sha1(open(os.path.join(HERE, "fish_models.py"), "rb").read()).hexdigest()
if BIG: h = hashlib.sha1((h + open(os.path.join(HERE, "crane_big.py"), "rb").read().hex()).encode()).hexdigest()
open(os.path.join(HERE, ("crane_check_big" if BIG else "crane_check") + ("_trawler" if BOAT == "trawler" else "") + ".ok"), "w").write(h)
print("CRANECHECK OK", h)
