"""SM_BT_RigLife (26 Dec 2026): the oil rig's lamps, helideck markings, lit windows and MOVING parts, one mesh in the rig's own frame,
placed at the rig's transform. The base SM_BT_OilRig is not touched. Every piece is a closed solid. All motion is in the material
(M_BT_RigLife, w_import.py), driven by the vertex data written here:
  vertex colour rgb = linear colour, alpha = part id * 20 / 255
     0 static  1 travels with the top drive  2 kelly foot (spins)  3 kelly head (spins + travels)  4 crane  5 crane hook  6 radar
  UV0.x = (kind + 0.5) / 8:  0 plain  1 lamp, night only  2 steady, always on  3 flashing, always on  4 window     UV0.y = phase / hash
blender -b -P build.py        checks everything (asserts), writes SM_BT_RigLife.fbx, rig_life.json, rig_life.blend"""
import sys, json, math, random; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
OUT = r"D:/MTLiveMap/dc_work/rig/r26"
random.seed(26)
rig = load_rig(); base = bmesh.new(); base.from_mesh(rig.data); BASE = BVHTree.FromBMesh(base)
# motion, shared with the material (w_import.py) and the previews (preview.py) through rig_life.json
MO = dict(travel=22.0, travel_period=44.0, spin_rps=0.8, crane=(53.0, -46.0), slew_deg=50.0, slew_period=110.0, hoist=5.0, hoist_period=37.0,
          radar=(36.2, -9.0), radar_rps=0.35, flame=(91.815, 0.0, 99.38), flame_h=11.0)
P = []                                           # solids: dict(tag, v=[Vector], f=[[i]], ids, col, kind, ph)
def solid(tag, v, f, col, pid=0, kind=0, ph=0.0):
    P.append(dict(tag=tag, v=[Vector(p) for p in v], f=f, ids=[pid] * len(v) if isinstance(pid, int) else pid, col=col, kind=kind, ph=ph)); return P[-1]
def prism(tag, ring0, ring1, col, **k):          # two matching rings (counter-clockwise seen from ring1's side) -> closed solid
    n = len(ring0)
    return solid(tag, list(ring0) + list(ring1), [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], col, **k)
def beam(tag, a, b, w, h, col, w1=None, h1=None, **k):   # a box from a to b, w across, h up (w1/h1 at the b end)
    a, b = Vector(a), Vector(b); q = (b - a).to_track_quat("X", "Z"); w1 = w1 or w; h1 = h1 or h
    r = lambda p, w, h: [p + q @ Vector((0, y * w / 2, z * h / 2)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return prism(tag, r(a, w, h), r(b, w1, h1), col, **k)
def box(tag, c, s, col, **k): return beam(tag, (c[0] - s[0] / 2, c[1], c[2]), (c[0] + s[0] / 2, c[1], c[2]), s[1], s[2], col, **k)
def cyl(tag, a, b, r, col, n=12, r1=None, **k):
    a, b = Vector(a), Vector(b); q = (b - a).to_track_quat("Z", "Y"); r1 = r if r1 is None else r1
    g = lambda p, r: [p + q @ Vector((r * math.cos(t * 2 * math.pi / n), r * math.sin(t * 2 * math.pi / n), 0)) for t in range(n)]
    return prism(tag, g(a, r), g(b, r1), col, **k)
def ring(tag, pts_in, pts_out, z0, z1, col, **k):        # a flat closed band between two matching loops
    n = len(pts_in); v = [Vector((*p[:2], z)) for z in (z0, z1) for L in (pts_in, pts_out) for p in L]; f = []
    for i in range(n):
        j = (i + 1) % n; a, b, c, d = i, n + i, 2 * n + i, 3 * n + i; a2, b2, c2, d2 = j, n + j, 2 * n + j, 3 * n + j
        f += [[a, a2, b2, b], [c, d, d2, c2], [b, b2, d2, d], [a, c, c2, a2]]
    return solid(tag, v, f, col, **k)
YEL, DARK, GREY, WHITE, STEEL = (.85, .65, .08), (.045, .05, .055), (.42, .44, .46), (.8, .8, .78), (.3, .31, .33)
WARM, COOL, RED, GREEN, AMBER, ORANGE = (1, .74, .42), (.95, .97, 1), (1, .02, .01), (.02, 1, .15), (1, .45, .04), (.85, .2, .03)
def close(p, T, skip=None):
    for f in p["f"]:
        v = [p["v"][i] for i in f]; c = sum(v, Vector()) / len(v); n = (v[1] - v[0]).cross(v[2] - v[1]).normalized()
        for q in [c] + [c.lerp(a, .8) for a in v]:
            h = T.find_nearest(q, .0049)
            if h[0] and abs(h[1].dot(n)) > .999: return True
    return False
def cast(o, d): return BASE.ray_cast(Vector(o), Vector(d).normalized())
SEATS = []
def flood(o, d, col=COOL, kind=1, s=(.7, .45), tag="flood"):      # a fixture held by whatever the ray from outside meets first
    h = cast(o, d)
    if not h[0]: return None
    d = Vector((d[0], d[1], 0)).normalized(); p = h[0]; side = Vector((-d.y, d.x, 0)) * .2
    for e in (side, -side, Vector((0, 0, .07)), Vector((0, 0, -.07))):      # something solid behind it, never a hanging chain or a rail
        g = cast(Vector(o) + e, d)
        if not g[0] or (g[0] - p).length > .5: return None
    if -22 < p.x < -18 and -66 < p.y < -54.5: return None                     # the stair tower and its bridge stay clear
    if any((p - q).length < 2.5 for q in SEATS): return None
    SEATS.append(p); ph = random.random()
    for e in (0, .011, .023, .037, .052):         # a nudge where a face would lie in one of the rig's own planes
        a = beam(tag, p + d * (.15 + e), p - d * (.22 + e), s[0] + e, s[1] + e, DARK)
        b = beam(tag + "_lens", p - d * (.20 + e), p - d * (.26 + e), s[0] - .12, s[1] - .12, col, kind=kind, ph=ph)
        if not close(a, BASE) and not close(b, BASE): return p
        del P[-2:]
    return None                                   # no clean seat here: no lamp here
def beacon(x, y, ph=None, col=RED, r=.22, z0=130, tag="beacon", **k):      # a lamp standing on the highest thing at (x, y)
    z = cast((x, y, z0), (0, 0, -1))[0].z
    cyl(tag, (x, y, z - .04), (x, y, z + .30), r * .55, DARK, 8, **k)
    cyl(tag + "_lens", (x, y, z + .28), (x, y, z + .28 + 2 * r), r, col, 10, r1=r * .6, kind=2 if ph is None else 3, ph=ph or 0, **k)

# ---- helideck: green deck, white edge line, yellow aiming circle, white H, green perimeter lights ----
HP = [(-79.84, -32.25), (-73.27, -38.81), (-63.99, -38.81), (-57.43, -32.25), (-57.43, -22.97), (-63.99, -16.4), (-73.27, -16.4), (-79.84, -22.97)]
hc = Vector((sum(p[0] for p in HP) / 8, sum(p[1] for p in HP) / 8)); hz = cast((hc.x, hc.y, 100), (0, 0, -1))[0].z
AP = 11.2                                        # apothem of the plate
oct_ = lambda inset: [tuple(hc + (Vector(p) - hc) * (1 - inset / AP)) for p in HP]
circ = lambda r, n=48: [(hc.x + r * math.cos(2 * math.pi * t / n), hc.y + r * math.sin(2 * math.pi * t / n)) for t in range(n)]
at = lambda L, z: [Vector((*p, z)) for p in L]
prism("heli_deck", at(oct_(.06), hz - .03), at(oct_(.06), hz + .010), (.035, .12, .07))
ring("heli_line", oct_(1.0), oct_(.7), hz - .02, hz + .020, WHITE)
ring("heli_circle", circ(5.0), circ(6.0), hz - .02, hz + .020, YEL)
for s in (-1, 1): box("heli_H", (hc.x + s * 1.3, hc.y, hz), (.6, 4.0, .04), WHITE)
box("heli_Hbar", (hc.x, hc.y, hz), (1.98, .6, .04), WHITE)      # stops 1 cm short of the legs: no shared plane
for i in range(8):
    a, b = Vector(oct_(.35)[i]), Vector(oct_(.35)[(i + 1) % 8])
    for t in (.17, .5, .83):
        q = a.lerp(b, t); cyl("heli_lamp", (*q, hz - .02), (*q, hz + .05), .11, DARK, 8)
        cyl("heli_lamp_lens", (*q, hz + .04), (*q, hz + .16), .085, GREEN, 8, r1=.05, kind=1)
# ---- lit windows: a thin pane 2 cm in front of every one of the rig's glass faces ----
n_win = 0
for f in base.faces:
    if f.material_index != 1: continue
    c, n = f.calc_center_median(), f.normal
    w = max(abs((v.co - c).dot(n.cross(Vector((0, 0, 1))).normalized())) for v in f.verts) if abs(n.z) < .1 else 0
    h = max(abs(v.co.z - c.z) for v in f.verts)
    if w < .3 or h < .3: continue
    beam("window", c + n * .012, c + n * .03, 2 * w - .06, 2 * h - .06, WARM if random.random() < .75 else COOL, kind=4, ph=random.random()); n_win += 1
# ---- floodlights on the deck edges (rays from the open sea inward), on the derrick, on the stair tower ----
for z in (40.35, 36.35, 32.35, 28.35, 47.3, 48.3, 59.3):
    for k in range(-52, 60, 7):
        for o, d in (((-100, k, z), (1, 0, 0)), ((100, k, z), (-1, 0, 0)), ((k, -100, z), (0, 1, 0)), ((k, 100, z), (0, -1, 0))): flood(o, d, WARM if (k + int(z)) % 3 else COOL, s=(.9, .6))
for z in (44.58, 52.58, 57.0, 72.58, 76.5, 79.0):      # working lights up the derrick
    for q in (-3, 3):
        for o, d in (((q, -30, z), (0, 1, 0)), ((q, 30, z), (0, -1, 0)), ((-30, q, z), (1, 0, 0)), ((24, q, z), (-1, 0, 0))): flood(o, d, COOL)
for k in range(1, 12, 2):                        # a warm lamp outside the stair tower's corner column at every sea-side landing
    z = .8 + k * (28.45 - .8) / 11 + .85
    beam("stair_lamp", (-21.30, -58.28, z), (-21.44, -58.28, z), .16, .22, DARK); beam("stair_lamp_lens", (-21.43, -58.28, z), (-21.47, -58.28, z), .10, .16, WARM, kind=1)
# ---- obstruction lights: always on ----
for x, y in ((3.2, 3.2), (-3.2, -3.2)): beacon(x, y, 0.0, r=.4)
for z in (65.5, 84.58):
    for sx, sy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
        h = cast((sx * 30, sy * 30, z), (-sx, -sy, 0))
        if h[0]: d = Vector((-sx, -sy, 0)).normalized(); beam("obstr", h[0] + d * .15, h[0] - d * .2, .4, .4, DARK); beam("obstr_lens", h[0] - d * .18, h[0] - d * .42, .32, .32, RED, kind=2)
for x, y in ((-33.66, -14.57), (-16.41, 62.94), (-31.96, -71.5)): beacon(x, y, .5, r=.3)     # the three big cranes' tips
for x, y in ((93.1, 2.7), (93.1, -2.7), (86.4, 2.7)): beacon(x, y, .5, r=.25)                # the flare platform
for a in (45, 135, 225, 315):                    # white corner lights low over the sea, for the ships
    d = Vector((-math.cos(math.radians(a)), -math.sin(math.radians(a)), 0)); flood(tuple(-d * 130 + Vector((0, 0, 27))), d, COOL, 3, (.6, .6), "nav"); P[-1]["ph"] = .25
# ---- the second hoist: a beam across the derrick, a travelling top drive, a spinning kelly down to its rotary table ----
HX, HY, ZF, ZB = 0.0, -3.5, cast((0, -3.5, 43.0), (0, 0, -1))[0].z, 79.0
xe = [cast((0, HY, ZB), (s, 0, 0))[0] for s in (-1, 1)]; assert all(xe), "nothing to hang the hoist beam on"
beam("hoist_beam", (xe[0].x - .1, HY, ZB), (xe[1].x + .1, HY, ZB), .5, .6, YEL)
cyl("rotary", (HX, HY, ZF - .05), (HX, HY, ZF + .35), .8, DARK, 16); cyl("rotary_ring", (HX, HY, ZF + .33), (HX, HY, ZF + .42), .55, YEL, 16)
T0 = 52.3                                        # underside of the top drive at its lowest: just over the derrick's walkway ring (51.7)
K = .15; sq = lambda z: [Vector((HX + sx * K, HY + sy * K, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
prism("kelly", sq(ZF + .37), sq(T0 + .1), STEEL, pid=[2] * 4 + [3] * 4)
box("drive", (HX, HY, T0 + 1.0), (1.5, 1.2, 2.0), YEL, pid=1); box("drive_motor", (HX, HY - .75, T0 + 1.1), (.9, .5, 1.3), DARK, pid=1)
box("block", (HX, HY, T0 + 2.6), (1.1, .5, 1.4), ORANGE, pid=1); box("drive_neck", (HX, HY, T0 + 1.95), (.3, .3, .3), STEEL, pid=1)
box("drive_lamp_lens", (HX, HY - 1.03, T0 + 1.3), (.5, .10, .2), COOL, pid=1, kind=1)
for x in (-.4, -.14, .14, .4): beam("hoist_line", (x, HY, T0 + 3.2), (x, HY, ZB - .25), .05, .05, DARK, pid=[1] * 4 + [0] * 4)
assert T0 + 3.3 + MO["travel"] < ZB - .4, "the block would reach the beam"
# ---- the slewing deck crane on the south-east roof, reaching out over the sea ----
CX, CY = MO["crane"]; CZ = cast((CX, CY, 60), (0, 0, -1))[0].z; H = CZ + 5.6
cyl("pedestal", (CX, CY, CZ - .05), (CX, CY, H), .75, YEL, 16); cyl("pedestal_foot", (CX, CY, CZ - .04), (CX, CY, CZ + .35), 1.15, DARK, 16)
C = lambda x, y, z: (CX + x, CY + y, H + z)
cyl("slew_ring", C(0, 0, -.02), C(0, 0, .35), 1.2, DARK, 16, pid=4)
box("crane_house", C(-.9, 0, 1.5), (3.4, 2.2, 2.4), YEL, pid=4); box("counterweight", C(-3.0, 0, 1.2), (1.0, 2.4, 1.6), DARK, pid=4)
box("crane_cab", C(1.3, -1.6, 1.3), (1.6, 1.1, 1.9), WHITE, pid=4); beam("cab_glass", C(2.08, -1.6, 1.5), C(2.13, -1.6, 1.5), .9, 1.1, WARM, pid=4, kind=4, ph=.1)
EL = math.radians(34); L = 21.0; ux, uz = math.cos(EL), math.sin(EL); BX, BZ = .7, 1.6
bp = lambda s, y, h: C(BX + ux * s - uz * h, y, BZ + uz * s + ux * h)
for y in (-1, 1):
    for h in (0, 1): beam("boom_chord", bp(0, y * .6, h * 1.1), bp(L, y * .25, h * .5), .14, .14, YEL, w1=.1, h1=.1, pid=4)
N = 11
for i in range(N):
    s0, s1 = L * i / N, L * (i + 1) / N; g = lambda s: 1 - s / L
    yy = lambda s: .25 + .35 * g(s); hh = lambda s: .5 + .6 * g(s)
    a, b = (0, 1) if i % 2 else (1, 0)
    for y in (-1, 1): beam("boom_lace", bp(s0, y * yy(s0), a * hh(s0)), bp(s1, y * yy(s1), b * hh(s1)), .07, .07, YEL, pid=4)
    for h in (0, 1): beam("boom_lace", bp(s0, -a * 2 * yy(s0) + yy(s0), h * hh(s0)), bp(s1, -b * 2 * yy(s1) + yy(s1), h * hh(s1)), .06, .06, YEL, pid=4)
box("boom_head", bp(L + .2, 0, .25), (.9, .7, .8), YEL, pid=4)
for y in (-.7, .7): beam("a_frame", C(-1.6, y, 2.6), C(-1.2, y * .5, 6.0), .2, .2, YEL, pid=4)
box("a_frame_top", C(-1.2, 0, 6.0), (.35, 1.1, .35), YEL, pid=4)
for y in (-.25, .25): beam("pendant", C(-1.2, y, 6.0), bp(L, y, .45), .05, .05, DARK, pid=4)
tx, _, tz = bp(L + .2, 0, .25); zh = CZ + 3.0                          # hook at the bottom of its hoist
for y in (-.12, .12): beam("hook_rope", (tx, CY + y, tz - .3), (tx, CY + y, zh + 1.0), .045, .045, DARK, pid=[4] * 4 + [5] * 4)
box("hook_block", (tx, CY, zh + .7), (.5, .6, .8), YEL, pid=5); box("hook_shank", (tx, CY, zh + .2), (.16, .16, .5), STEEL, pid=5); box("hook", (tx + .12, CY, zh - .05), (.45, .15, .16), STEEL, pid=5)
assert zh + 1.1 + MO["hoist"] < tz - .5, "the hook would reach the boom head"
z = tz + .35; cyl("crane_tip", (tx, CY, z), (tx, CY, z + .3), .12, DARK, 8, pid=4); cyl("crane_tip_lens", (tx, CY, z + .28), (tx, CY, z + .7), .22, RED, 10, r1=.13, pid=4, kind=3, ph=.5)
beam("boom_flood_lens", bp(9.0, 0, -.12), bp(9.0, 0, -.22), .5, .3, COOL, pid=4, kind=1); beam("boom_flood", bp(9.0, 0, .02), bp(9.0, 0, -.14), 1.1, .5, DARK, pid=4)
# ---- radar on the highest roof ----
RX, RY = MO["radar"]; RZ = cast((RX, RY, 90), (0, 0, -1))[0].z
cyl("radar_mast", (RX, RY, RZ - .05), (RX, RY, RZ + 3.6), .22, GREY, 10, r1=.16); cyl("radar_foot", (RX, RY, RZ - .04), (RX, RY, RZ + .12), .5, DARK, 10)
cyl("radar_gear", (RX, RY, RZ + 3.58), (RX, RY, RZ + 4.0), .32, DARK, 10, pid=6)
box("radar_bar", (RX, RY, RZ + 4.25), (4.4, .28, .55), WHITE, pid=6); box("radar_face", (RX, RY - .12, RZ + 4.25), (4.2, .12, .3), DARK, pid=6)

# ================= checks =================
def tree(v, f): return BVHTree.FromPolygons([tuple(p) for p in v], f)
def move(p, i, t):       # the material's motion at a state: t = (travel 0..1, spin rad, slew rad, hoist 0..1, radar rad)
    q = Vector(p); rot = lambda q, c, a: Vector((c[0] + (q.x - c[0]) * math.cos(a) - (q.y - c[1]) * math.sin(a), c[1] + (q.x - c[0]) * math.sin(a) + (q.y - c[1]) * math.cos(a), q.z))
    if i in (1, 3): q.z += t[0] * MO["travel"]
    if i in (2, 3): q = rot(q, (HX, HY), t[1])
    if i == 5: q.z += t[3] * MO["hoist"]
    if i in (4, 5): q = rot(q, MO["crane"], t[2])
    if i == 6: q = rot(q, MO["radar"], t[4])
    return q
if __name__ == "__main__":
    # closed, outward, volume
    for p in P:
        g = bmesh.new(); vv = [g.verts.new(q) for q in p["v"]]; [g.faces.new([vv[i] for i in f]) for f in p["f"]]; g.normal_update()
        assert all(len(e.link_faces) == 2 and e.is_contiguous for e in g.edges), ("open / inconsistent", p["tag"])
        vol = g.calc_volume(signed=True)
        if vol < 0: p["f"] = [f[::-1] for f in p["f"]]
        assert abs(vol) > 1e-6, ("flat", p["tag"]); g.free()
    stat = [p for p in P if not any(p["ids"])]; mov = [p for p in P if any(p["ids"])]
    # static: held by the rig, directly or through another static piece (windows stand 1.2 cm off their glass on purpose)
    for p in P: p["t"] = tree(p["v"], p["f"])
    held = [p for p in stat if p["t"].overlap(BASE)]; todo = [p for p in stat if p not in held and p["tag"] != "window"]
    while todo:
        new = [p for p in todo if any(p["t"].overlap(q["t"]) for q in held)]
        assert new, ("floating", sorted({p["tag"] for p in todo}))
        held += new; todo = [p for p in todo if p not in new]
    # moving: every piece hangs together, group by group, at rest
    grp = lambda p: {4: "crane", 5: "crane", 6: "radar"}.get(max(p["ids"]), "drive")
    for gname, seed in (("drive", "rotary_ring"), ("crane", "pedestal"), ("radar", "radar_mast")):
        G = [p for p in mov if grp(p) == gname]; held = [p for p in stat if p["tag"] in (seed, "hoist_beam")]
        while G:
            new = [p for p in G if any(p["t"].overlap(q["t"]) for q in held)]; assert new, ("loose in", gname, {p["tag"] for p in G}); held += new; G = [p for p in G if p not in new]
    # parallel faces closer than 5 mm (z-fighting): against the rig, and between static pieces
    bad = [p["tag"] for p in P if close(p, BASE)]; assert not bad, ("coplanar with the rig", bad)
    for i, p in enumerate(P):
        bb = lambda q: [min(a[k] for a in q["v"]) for k in range(3)] + [max(a[k] for a in q["v"]) for k in range(3)]
        p["bb"] = bb(p)
    for p in P:
        for q in P:
            if p is q or any(p["bb"][k] > q["bb"][k + 3] + .005 or q["bb"][k] > p["bb"][k + 3] + .005 for k in range(3)): continue
            assert not close(p, q["t"]), ("coplanar", p["tag"], q["tag"])
    # moving parts never meet the rig or a static piece across the whole travel (contacts by design aside)
    OK = {("kelly", "rotary"), ("kelly", "rotary_ring"), ("hoist_line", "hoist_beam"), ("slew_ring", "pedestal"), ("radar_gear", "radar_mast"), ("crane_house", "pedestal")}
    n_state = 0
    for k in range(73):
        u = k / 72; t = (u, u * 2 * math.pi * 3, math.radians(MO["slew_deg"]) * (2 * u - 1), (k * 5 % 73) / 72, u * 2 * math.pi); n_state += 1
        for p in mov:
            T = tree([move(v, i, t) for v, i in zip(p["v"], p["ids"])], p["f"])
            assert not T.overlap(BASE), ("hits the rig", p["tag"], t)
            for q in stat:
                if (p["tag"], q["tag"]) not in OK: assert not T.overlap(q["t"]), ("hits", p["tag"], q["tag"], t)
    tip = max(math.hypot(v.x - CX, v.y - CY) for p in mov if grp(p) == "crane" for v in p["v"])
    assert min(math.hypot(CX - x, CY - y) for x, y in ((-20, -67), (-23.75, -76.4))) > tip + 30, "crane over the boat landing"
    low = min(v.z for p in mov if grp(p) == "crane" for v in p["v"]); assert low > 40, low             # clear of every ship's deck
    # nothing of ours on the walkways: the stair, bridge and landing keep 1.05 m x 2 m clear
    for p in stat:
        for v in p["v"]: assert not (-21.25 < v.x < -18.75 and -64.7 < v.y < -55.6 and v.z < 31), ("on the stair", p["tag"])
    # ---- the real lamps (LampFlood placeholders): a free 1.2 x 1.2 x 3.9 m column on a floor, aimed at (tx, ty) ----
    LAMPS = [(-16.0, -68.0, 5, -21, -64), (-25.2, -53.2, 32, -12, -50), (-39.8, 13.0, 45, -28, 0), (-19.5, 4.0, 45, -32, 10), (-15.6, -38.0, 45, -2, -28), (26.4, -38.0, 45, 12, -28), (12.8, -16.8, 45, 2, -6), (43.0, -30.0, 45, 53, -44)]
    lamps = []
    def spot(x, y, z0):
        h = cast((x, y, z0), (0, 0, -1))
        if not h[0]: return None
        z = h[0].z; b = tree([(x + sx * .6, y + sy * .6, z + k) for k in (.08, 3.9) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
        fl = [cast((x + sx * .55, y + sy * .55, z + 1), (0, 0, -1))[0] for sx in (-1, 0, 1) for sy in (-1, 0, 1)]
        return None if b.overlap(BASE) or any(b.overlap(p["t"]) for p in P) or not all(f and abs(f.z - z) < .02 for f in fl) else z
    for x0, y0, z0, ax, ay in LAMPS:                 # the nearest free spot to the wish, within 4 m
        x, y = min(((x0 + i * .25, y0 + j * .25) for i in range(-16, 17) for j in range(-16, 17) if spot(x0 + i * .25, y0 + j * .25, z0) is not None),
                   key=lambda q: math.hypot(q[0] - x0, q[1] - y0)); z = spot(x, y, z0)
        dx, dy = ax - x, -(ay - y); lamps.append(dict(x=x * 100, y=-y * 100, z=round(z * 100, 1), yaw=round(math.degrees(math.atan2(-dx, dy)), 2)))   # UE cm (y mirrored), lamp faces +Y
    # ---- the flame: three nested closed teardrops; its own translucent material moves it ----
    fx, fy, fz = MO["flame"]; FL = []
    for r, h, n in ((1.75, 11.0, 18), (1.15, 7.6, 14), (.65, 4.4, 12)):
        prof = [(a, .30 * (1 - a) + 1.55 * a ** .5 * (1 - a) ** 1.25) for a in (i / 14 * .97 for i in range(14))]      # a smooth teardrop
        v = [Vector((fx, fy, fz + .02))] + [Vector((fx + r * w * math.cos(2 * math.pi * k / n), fy + r * w * math.sin(2 * math.pi * k / n), fz + .1 + s * h)) for s, w in prof for k in range(n)] + [Vector((fx, fy, fz + h))]
        m = len(prof); f = [[0, 1 + (k + 1) % n, 1 + k] for k in range(n)] + [[1 + a * n + k, 1 + a * n + (k + 1) % n, 1 + (a + 1) * n + (k + 1) % n, 1 + (a + 1) * n + k] for a in range(m - 1) for k in range(n)] + [[1 + (m - 1) * n + k, 1 + (m - 1) * n + (k + 1) % n, len(v) - 1] for k in range(n)]
        FL.append((v, f))
    # ---- mesh ----
    bm = bmesh.new(); cl = bm.loops.layers.float_color.new("Col"); uv = bm.loops.layers.uv.new("UVMap")
    for p in P:
        vv = [bm.verts.new(q) for q in p["v"]]
        for f in p["f"]:
            nf = bm.faces.new([vv[i] for i in f]); nf.material_index = 0
            for l, i in zip(nf.loops, f): l[cl] = (*p["col"], p["ids"][i] * 20 / 255); l[uv].uv = ((p["kind"] + .5) / 8, p["ph"])
    for v, f in FL:
        vv = [bm.verts.new(q) for q in v]
        for q in f:
            nf = bm.faces.new([vv[i] for i in q]); nf.material_index = 1; nf.smooth = True
            for l in nf.loops: l[cl] = (1, 1, 1, 0); l[uv].uv = (0, 0)
    assert all(len(e.link_faces) == 2 for e in bm.edges)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new("SM_BT_RigLife"); bm.to_mesh(me); me.materials.append(bpy.data.materials.new("Life")); me.materials.append(bpy.data.materials.new("Flame"))
    o = bpy.data.objects.new(me.name, me); bpy.context.collection.objects.link(o); me.calc_loop_triangles(); tris = len(me.loop_triangles)
    # one simple hull: the crane pedestal is solid, everything else is out of reach or flush
    cyl_ = P[[p["tag"] for p in P].index("pedestal")]; um = bpy.data.meshes.new("UCX_SM_BT_RigLife_00"); um.from_pydata(cyl_["v"], [], cyl_["f"]); u = bpy.data.objects.new(um.name, um); bpy.context.collection.objects.link(u)
    from collections import Counter
    info = dict(motion=MO, hoist=(HX, HY), tris=tris, lamps=lamps, windows=n_win, solids=len(P), bounds=[[min(v.co[i] for v in me.vertices) for i in range(3)], [max(v.co[i] for v in me.vertices) for i in range(3)]])
    json.dump(info, open(f"{OUT}/rig_life.json", "w"), indent=1)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); u.select_set(True)
    bpy.ops.export_scene.fbx(filepath=f"{OUT}/SM_BT_RigLife.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", colors_type="LINEAR", add_leaf_bones=False)
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/rig_life.blend")
    print("RIGLIFE ok: solids", len(P), "tris", tris, "windows", n_win, "states", n_state, "crane reach", round(tip, 1), "lamps", lamps); print("RIGLIFE", dict(Counter(p["tag"] for p in P)))
