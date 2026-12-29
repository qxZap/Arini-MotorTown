"""dealership.py (26 Dec 2026, dealer27): the car dealership as closed-solid static meshes, from one config.

    "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b -t 8 -P dc_work/dealership/dealership.py -- [dealership_bays.json] [--check] [--shots a,b]

-> out/<id>/SM_DLR_<id>_{Building,Interior,Lot}.fbx, out/<id>/dealer.json (slot colours, slot boxes, props, lamps, footprints, exit paths).
   --check: geometry and checks only (no FBX, no renders). --shots: only those stills (Downloads/BT_dealer27_*.png).
Frame (metres): x along the front, d into the building, z up, z 0 = the lot's asphalt. Blender = (x, -d, z), UE = (x, d, z).
Kit and closed-solid check from dc_work/shops/shops.py. The empty bays come out exactly like the full ones: a new vehicle is one
word in the config (dealer_site.py), the meshes do not change."""
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "dc_work", "shops"))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; sys.argv = sys.argv[:1]
import shops as S
from shops import mat, box, cyl, sphere, torus, tube, prism, boolean, rot, T
CFG = json.load(open(next((a for a in ARGS if a.endswith(".json")), os.path.join(HERE, "dealership_bays.json")), encoding="utf8"))
OUT = os.path.join(HERE, "out", CFG["id"]); os.makedirs(OUT, exist_ok=True)
SITE, SLOTS, BR, TH = CFG["site"], CFG["slots"], CFG["brand"], CFG["theme"]; OUTS = CFG.get("outside", [])
W, D, H, F, CEIL, ROOF, WT = 64.0, 28.0, 6.9, .10, 5.5, 6.2, .35     # outer size, floor top, ceiling, roof deck, wall
SLAB = F - .012                                                        # forecourt top
OPEN, OH, PART = 5.0, 3.6, 17.0                                       # a bay's drive-out opening w x h; the wall behind the showroom
CAR = (3.45, 3.10, 1.36, 1.75)                                        # biggest car kept clear inside: nose, tail, half width, height (Lumen LMP 6.5 x 2.45 m, Exotic 2.68 m wide)
CAR_OUT = (3.90, 3.65, 1.50, 2.45)                                    # and on the outside spots (the crew-cab pickup)
WALK0 = (32, -4.5); SPOTS = {}; RAY0, RAY_FRONT, CEIL_SKIP = 3, 5.4, None
STYLE = None                                                           # another building (gallery.py) sets this: its build(), SHOTS, NAMES
LODS = {"Building": (.45, 1.0, 1.6), "Interior": (.72, 1.3), "Lot": (.35, .9)}   # a farther version drops the pieces whose second-largest side is under this (m)
FR, BK, LF, RT = rot(180, "Z") @ rot(90, "X"), rot(90, "X"), rot(-90, "Z") @ rot(90, "X"), rot(90, "Z") @ rot(90, "X")   # a drawing (x right, y up) on a face looking front / back / left / right
GROUP = {}; NOW = ["Building"]; N = [0]; PROPS, LAMPS, C = [], [], {}


# ---- helpers in the (x, d, z) frame ------------------------------------------------------------------------------------------
def reg(o):
    GROUP[o.name] = NOW[0]; return o
def nm(s): N[0] += 1; return f"{s}_{N[0]}"
def B(m, a, b, n="b", **k):
    lo, hi = [min(p, q) for p, q in zip(a, b)], [max(p, q) for p, q in zip(a, b)]
    return reg(box(nm(n), C[m], (lo[0], -hi[1], lo[2]), (hi[0], -lo[1], hi[2]), **k))
def Y(m, c, r, h, axis="Z", seg=16, n="c", **k): return reg(cyl(nm(n), C[m], (c[0], -c[1], c[2]), r, h, axis=axis, seg=seg, **k))
def SP(m, c, r, scale=(1, 1, 1), seg=12, n="s"): return reg(sphere(nm(n), C[m], (c[0], -c[1], c[2]), r, scale, seg=seg))
def TO(m, c, R, r, axis="Z", seg=24, rseg=8, n="t"): return reg(torus(nm(n), C[m], (c[0], -c[1], c[2]), R, r, axis=axis, seg=seg, rseg=rseg, phase=1))
def TU(m, pts, r, seg=6, n="u"): return reg(tube(nm(n), C[m], [(p[0], -p[1], p[2]) for p in pts], r, seg=seg))
def PR(m, pts, depth, M, n="p"):
    """shops.prism, but with the caps' normals set before the ear clip (without them a concave outline came out folded over itself)"""
    bm = bmesh.new(); lo, hi = [[bm.verts.new((x, y, z)) for x, y in pts] for z in (-depth / 2, depth / 2)]; k = len(pts); f = [bm.faces.new(lo[::-1]), bm.faces.new(hi)]
    for i in range(k): bm.faces.new((lo[i], lo[(i + 1) % k], hi[(i + 1) % k], hi[i]))
    bm.normal_update(); area = f[1].calc_area(); bmesh.ops.triangulate(bm, faces=f, quad_method="BEAUTY", ngon_method="EAR_CLIP"); assert abs(sum(q.calc_area() for q in bm.faces if len(q.verts) == 3) - 2 * area) < 1e-3 * area + 1e-6, n
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return reg(S.finish(nm(n), bm, C[m]))
def at(x, d, z, M=Matrix()): return T(x, -d, z) @ M
FONT, TXT = {}, {}
def TX(m, s, size, M, depth=.03, font="impact", n="txt"):
    if font not in FONT: FONT[font] = bpy.data.fonts.load(f"C:/Windows/Fonts/{font}.ttf")
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.font = FONT[font]; cu.size = size; cu.extrude = depth / 2; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.fill_mode = "BOTH"; cu.resolution_u = 2; cu.space_character = 1.05
    o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=min(4e-4, size * 1.2e-3))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    q = nm(n); TXT[q] = s; return reg(S.finish(q, bm, C[m]))
def star(R, r=None, n=5, a0=90):
    r = r or R * .40
    return [((R if k % 2 == 0 else r) * math.cos(math.radians(a0 + 180 * k / n)), (R if k % 2 == 0 else r) * math.sin(math.radians(a0 + 180 * k / n))) for k in range(2 * n)]
PB = json.load(open(os.path.join(HERE, "out", "prints.json")))
def PRINT(name, w, h, M, t=.02):
    """a flat printed board: closed box, its front face shows its own whole picture (own texture and slot per board), the other faces are dark"""
    if "print_" + name not in C: C["print_" + name] = picture(name)
    o = reg(box(nm("print"), C["print_" + name], (-w / 2, -h / 2, -t / 2), (w / 2, h / 2, t / 2))); uv = o.data.uv_layers.new(name="UVMap"); o.data.materials.append(C["dark"]); front = 0
    for p in o.data.polygons:
        p.material_index = 0 if p.normal.z > .5 else 1; front += p.normal.z > .5
        for li in p.loop_indices:
            v = o.data.vertices[o.data.loops[li].vertex_index].co
            uv.data[li].uv = (v.x / w + .5, v.y / h + .5)
    assert front in (1, 2); o.data.transform(M); o.data.update(); return o
def picture(name):
    m = mat("Print_" + name, (.8, .8, .8), .5); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "out", "prints", f"T_DLR_P_{CFG['id']}_{name}.png"))
    nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .35; return m
PRINTS = "T_DLR_Prints"
def PROP(path, x, d, z, yaw, s=1.0): PROPS.append([path, x, d, z, yaw, s])
CITY, PRO, AST = "/Game/Models/PolygonCity/Meshes/Props/", "/Game/Models/PolygonProRacer/Models/Props/", "/Game/AssetsvilleTown2/Meshes/"


def materials():
    th = lambda k: tuple(TH[k])
    C.update(wall=mat("Wall", th("wall"), .75), main=mat("Navy", th("main"), .45), accent=mat("Red", th("accent"), .45), wood=mat("Wood", th("wood"), .55), inside=mat("InsideWall", (.88, .87, .84), .85),
             ceil=mat("Ceiling", (.80, .81, .83), .9), dark=mat("Dark", (.10, .11, .13), .55), black=mat("Black", (.035, .035, .04), .5), steel=mat("Steel", (.52, .54, .57), .4, .7), chrome=mat("Chrome", (.80, .81, .83), .18, 1.0),
             floor=mat("FloorTile", (.70, .70, .69), .16), floor2=mat("FloorTileDark", (.33, .34, .37), .18), grout=mat("Grout", (.22, .22, .24), .8), conc=mat("Concrete", (.53, .52, .50), .9), conc2=mat("ConcretePale", (.57, .565, .55), .9),
             shopfl=mat("WorkshopFloor", (.40, .43, .46), .45), roof=mat("Roof", (.30, .31, .33), .9), white=mat("White", (.96, .96, .94), .5), yellow=mat("Yellow", (.96, .72, .08), .55), orange=mat("Orange", (.92, .36, .04), .5),
             blue=mat("Blue", (.08, .24, .58), .45), green=mat("Leaf", (.17, .40, .15), .85), green2=mat("Leaf2", (.29, .53, .20), .85), soil=mat("Soil", (.17, .11, .07), .95), rubber=mat("Rubber", (.055, .055, .06), .85),
             card=mat("Cardboard", (.66, .50, .31), .9), carpet=mat("Rug", (.42, .08, .10), .95), leather=mat("Leather", (.26, .13, .08), .5), glass=mat("Glass", (.70, .82, .86), .04, 0, alpha=.16),
             light=mat("LightPanel", (1.0, .97, .90), .4, emit=5.0), sign=mat("SignLight", (1.0, .99, .95), .4, emit=2.2), neon=mat("NeonRed", (1.0, .12, .10), .4, emit=6.0), neonb=mat("NeonBlue", (.16, .45, 1.0), .4, emit=6.0), print=mat("Print", (.8, .8, .8), .6))


FRONT = ((.5, 27.55), (36.45, W - .5))                                # the two glass fronts; the entrance portal between them
DOORS = ((40.0, 44.6), (50.4, 55.0))                                  # the workshop's gates in the back wall
SIDEWIN = (1.2, 15.4, .75, 5.0)
CUTS = []                                                             # wall openings (for the see-through check): (face, a0, a1, z0, z1)


def cutter(a, b):
    lo, hi = [min(p, q) for p, q in zip(a, b)], [max(p, q) for p, q in zip(a, b)]
    return box("cut", C["wall"], (lo[0], -hi[1], lo[2]), (hi[0], -lo[1], hi[2]), export=False)


def repaint(o, rules):
    """material by face: rules = [(test(centre (x, d, z), normal), material name)], first hit wins"""
    for _, m in rules:
        if C[m].name not in [s.name for s in o.data.materials]: o.data.materials.append(C[m])
    ix = {s.name: i for i, s in enumerate(o.data.materials)}
    for p in o.data.polygons:
        c = (p.center.x, -p.center.y, p.center.z); n = (p.normal.x, -p.normal.y, p.normal.z)
        for t, m in rules:
            if t(c, n): p.material_index = ix[C[m].name]; break


def shell():
    NOW[0] = "Building"
    o = B("wall", (0, 0, -.30), (W, D, H), "Shell"); q = F - .06
    cuts = [cutter((WT, WT, q), (W - WT, D - WT, CEIL)), cutter((WT, WT, ROOF), (W - WT, D - WT, H + 1)), cutter((28.45, -1, q), (35.55, 1, 4.7))]
    for a, b in FRONT: cuts.append(cutter((a, -1, q), (b, 1, 5.2))); CUTS.append(("front", a, b, q, 5.2))
    CUTS.append(("front", 28.45, 35.55, q, 4.7))
    for a, b in DOORS: cuts.append(cutter((a, D - 1, q), (b, D + 1, 4.2))); CUTS.append(("back", a, b, q, 4.2))
    for s, x in (("left", 0), ("right", W)): cuts.append(cutter((x - 1, SIDEWIN[0], SIDEWIN[2]), (x + 1, SIDEWIN[1], SIDEWIN[3]))); CUTS.append((s, *SIDEWIN))
    boolean(o, cuts)
    inside = lambda c, n: WT - .01 < c[0] < W - WT + .01 and WT - .01 < c[1] < D - WT + .01 and c[2] < CEIL + .01
    repaint(o, [(lambda c, n: inside(c, n) and n[2] < -.5, "ceil"), (inside, "inside"), (lambda c, n: n[2] > .5 and abs(c[2] - ROOF) < .02, "roof")])
    # floors: polished tiles in the showroom, plain slabs behind
    B("grout", (WT - .02, WT - .02, F - .12), (W - WT + .02, PART + .05, F - .0055), "Grout")
    nx, nd = 30, 8; tw, td = (W - 2 * WT) / nx, (PART - WT) / nd
    for i in range(nx):
        for j in range(nd):
            B("floor2" if j == 4 else "floor", (WT + i * tw + .012, WT + j * td + .012, F - .05), (WT + (i + 1) * tw - .012, WT + (j + 1) * td - .012, F), "Tile")
    B("floor", (WT - .02, PART + .06, F - .13), (34.05, D - WT + .02, F - .001), "BackFloor"); B("shopfl", (34.06, PART + .06, F - .14), (W - WT + .02, D - WT + .02, F - .002), "ShopFloor")
    for a, b in FRONT + ((28.45, 35.55),): B("steel", (a + .01, -.10, -.06), (b - .01, WT + .008, F + .002), "Sill")
    for a, b in DOORS: B("steel", (a + .01, D - WT + .026, -.06), (b - .01, D + .10, F + .002), "Sill")
    # partition behind the showroom
    p = B("inside", (WT - .03, PART, F - .04), (W - WT + .03, PART + .2, CEIL + .03), "Partition")
    ops = [(.9, 7.0, .9, 2.9), (8.4, 14.5, .9, 2.9), (15.9, 21.4, .9, 2.9)]                              # office windows
    for a, b in ((7.25, 8.15),): pass
    drs = [(5.6, 6.9), (13.1, 14.4), (20.0, 21.3), (35.0, 36.4)]                                          # person doors
    boolean(p, [cutter((a, PART - 1, z0), (b, PART + 1, z1)) for a, b, z0, z1 in ((.9, 5.35, .95, 2.75), (8.4, 12.85, .95, 2.75), (15.9, 19.75, .95, 2.75), (37.6, 46.4, 1.0, 3.3))] +
            [cutter((a, PART - 1, F - .02), (b, PART + 1, 2.65)) for a, b in drs] + [cutter((23.0, PART - 1, F - .02), (33.2, PART + 1, 3.5))])
    for a, b, z0, z1 in ((.9, 5.35, .95, 2.75), (8.4, 12.85, .95, 2.75), (15.9, 19.75, .95, 2.75), (37.6, 46.4, 1.0, 3.3)):
        B("glass", (a - .03, PART + .09, z0 - .03), (b + .03, PART + .11, z1 + .03), "PGlass"); frame(a, b, z0, z1, PART - .03, PART + .23, "dark", .07, mull=2)
    for a, b in drs: frame(a, b, None, 2.65, PART - .04, PART + .24, "dark", .08)
    frame(23.0, 33.2, None, 3.5, PART - .045, PART + .245, "main", .16)
    # rooms: cross walls in the back
    for x, a, b, hole in ((7.6, PART + .19, 22.52, None), (15.1, PART + .19, 22.52, None), (22.4, PART + .19, 22.52, None)): B("inside", (x - .08, a, F - .03), (x + .08, b, CEIL + .02), "RoomWall")
    w = B("inside", (WT - .025, 22.5, F - .035), (34.02, 22.68, CEIL + .025), "StockWall"); boolean(w, [cutter((31.4, 22, F - .02), (32.9, 23, 2.65))]); frame(31.4, 32.9, None, 2.65, 22.46, 22.72, "dark", .08)
    w = B("inside", (34.0, PART + .18, F - .045), (34.2, D - WT + .025, CEIL + .035), "ShopWall"); boolean(w, [cutter((33, 24.2, F - .02), (35, 25.8, 2.65))])
    for d in (24.2, 25.8): B("dark", (33.96, d - .05, F - .035), (34.24, d + .05, 2.70), "Jamb")
    B("dark", (33.95, 24.13, 2.62), (34.25, 25.87, 2.74), "Head")


def frame(a, b, z0, z1, d0, d1, m, t, mull=0):
    """a frame round an opening in a wall across d: jambs, head (and sill, if it is a window), half in the hole and half proud"""
    lo = F - .045 if z0 is None else z0 - t * .55
    for x, s in ((a, -1), (b, 1)): B(m, (x - t * .5 - .003 * s, d0, lo), (x + t * .5 - .003 * s, d1, z1 + t * .3), "Jamb")
    B(m, (a - t * .62, d0 - .006, z1 - t * .4), (b + t * .62, d1 + .006, z1 + t * .62), "Head")
    if z0 is not None: B(m, (a - t * .7, d0 - .012, z0 - t * .7), (b + t * .7, d1 + .012, z0 + t * .33), "Sill")
    for k in range(mull):
        x = a + (b - a) * (k + 1) / (mull + 1); B(m, (x - .025, d0 + .02, (z0 or F) - .02), (x + .025, d1 - .02, z1 + .01), "Mull")


def front():
    NOW[0] = "Building"
    for k, (a, b) in enumerate(FRONT):
        xs = [s["x"] for s in SLOTS if a < s["x"] < b]
        B("dark", (a - .02, .06, OH + F), (b + .02, .30, OH + F + .20), "Transom"); B("glass", (a - .03, .17, OH + F + .17), (b + .03, .19, 5.23), "TGlass")
        B("dark", (a - .05, .05, 5.13), (b + .05, .31, 5.27), "HeadRail")
        n = int((b - a) / 1.7)
        for i in range(1, n): x = a + (b - a) * i / n; B("dark", (x - .03, .10, OH + F + .18), (x + .03, .26, 5.15), "TMull")
        edges = [a] + [e for x in xs for e in (x - OPEN / 2, x + OPEN / 2)] + [b]
        for e0, e1 in zip(edges[::2], edges[1::2]):                                    # the fixed glass between two openings, a sliding leaf parked behind it
            for x in (e0 + .05, e1 - .05): B("dark", (x - .07, .07, F - .03), (x + .07, .29, OH + F + .02), "Post")
            if e1 - e0 < .3: continue
            B("dark", (e0 + .06, .11, F - .025), (e1 - .06, .16, F + .30), "Kick"); B("glass", (e0 + .06, .125, F + .27), (e1 - .06, .145, OH + F + .03), "PierGlass")
            if e1 - e0 > 1.0:
                l0, l1 = e0 + .16, e1 - .16
                for z0, z1 in ((F + .012, F + .16), (OH + F - .14, OH + F - .015)): B("chrome", (l0, .205, z0), (l1, .255, z1), "LeafRail")
                for x in (l0 + .03, l1 - .03): B("chrome", (x - .036, .20, F + .02), (x + .036, .26, OH + F - .022), "LeafStile")
                B("glass", (l0 + .02, .222, F + .14), (l1 - .02, .238, OH + F - .12), "Leaf"); B("dark", (l0 + .05, .245, F + .95), (l0 + .09, .315, F + 1.35), "Handle")
        for x in xs:                                                                    # bay number over its opening
            s = next(s for s in SLOTS if s["x"] == x); B("main", (x - .42, -.035, OH + F - .015), (x + .42, .075, OH + F + .175), "BayPlate"); TX("sign", f"BAY {s['id']}", .15, at(x, -.035, OH + F + .08, FR), .02)
        # canopy over the drive-outs with a light strip, hung from the fascia
        B("wall", (a - .30, -1.75, 3.93), (b + .30 - (.60 if k == 0 else 0), .055, 4.09), "Canopy") if k == 0 else B("wall", (a + .30, -1.75, 3.93), (b + .30, .055, 4.09), "Canopy")
        ca, cb = (a - .30, b - .30) if k == 0 else (a + .30, b + .30)
        B("accent", (ca - .02, -1.80, 3.90), (cb + .02, -1.70, 4.12), "CanopyEdge"); B("light", (ca + .3, -1.45, 3.90), (cb - .3, -1.33, 3.945), "CanopyLight")
        for i in range(9):
            x = ca + .5 + (cb - ca - 1.0) * i / 8; TU("steel", [(x, -1.5, 4.07), (x, -.30, 5.50)], .022)
        # fascia: navy band, red foot, white cap, lit letters and stars
        fa, fb = (-.22, 27.72) if k == 0 else (36.28, W + .22)
        B("main", (fa, -.36, 5.42), (fb, .03, 6.72), "Fascia"); B("accent", (fa - .015, -.40, 5.33), (fb + .015, .02, 5.47), "FasciaFoot"); B("white", (fa - .03, -.42, 6.68), (fb + .03, .06, 6.86), "FasciaCap")
        B("neon", (fa + .05, -.425, 5.485), (fb - .05, -.345, 5.525), "FLine"); B("sign", (fa + .05, -.405, 6.60), (fb - .05, -.345, 6.665), "FWashLine")
        mid = (fa + fb) / 2; TX("sign", BR["left" if k == 0 else "right"], .98, at(mid, -.36, 6.05, FR), .07)
        for i in range(6):
            for sd in (-1, 1): PR("sign", star(.21), .05, at(mid + sd * (9.6 + i * .72), -.36, 6.07, FR), "Star") if 9.6 + i * .72 < (fb - fa) / 2 - .3 else None
    # the entrance portal
    for x0, x1 in ((27.70, 28.55), (35.45, 36.30)):
        B("white", (x0, -1.95, -.08), (x1, .32, 9.55), "Portal"); B("accent", (x0 + .12, -1.99, .30), (x1 - .12, -1.90, 9.35), "PortalStripe"); B("dark", (x0 - .04, -2.0, -.10), (x1 + .04, -.02, .22), "PortalFoot")
    B("white", (27.66, -1.97, 8.95), (36.34, .34, 9.75), "PortalTop"); B("main", (28.50, -1.80, 4.95), (35.50, .30, 9.0), "PortalSign"); B("accent", (28.52, -1.84, 4.88), (35.48, .28, 5.02), "PortalFootBand")
    B("light", (29.2, -1.35, 4.855), (34.8, -.55, 4.90), "PortalLight")
    TX("sign", BR["name"][0], 1.55, at(32, -1.80, 7.85, FR), .10); TX("sign", BR["name"][1], 1.55, at(32, -1.80, 6.50, FR), .10); TX("sign", BR["tag"], .34, at(32, -1.80, 5.48, FR), .06)
    for x in (27.70, 36.30): B("neon", (x - .035, -2.02, .35), (x + .035, -1.90, 8.90), "PLine")
    B("neon", (27.80, -2.02, 9.30), (36.20, -1.93, 9.36), "PLine")
    for x in (29.55, 34.45): PR("neon", star(.34), .06, at(x, -1.80, 6.52, FR), "PStar")
    PR("white", star(1.15), .34, at(32, -.9, 10.62, FR), "TopStar"); PR("neon", star(.80), .40, at(32, -.9, 10.62, FR), "TopStar2"); B("steel", (31.75, -1.02, 9.70), (32.25, -.78, 10.45), "StarFoot")
    # entrance glass with its doors slid open: 3.0 m free
    B("dark", (28.43, .08, 2.95), (35.57, .28, 3.13), "EHead"); B("glass", (28.43, .17, 3.11), (35.57, .19, 4.73), "EGlassTop"); B("dark", (28.43, .09, 4.60), (35.57, .27, 4.76), "EHead2")
    for x in (30.0, 32.0, 34.0): B("dark", (x - .03, .10, 3.10), (x + .03, .26, 4.62), "EMull")
    for x0, x1, s in ((28.50, 30.45, 1), (33.55, 35.50, -1)):
        for x in (x0 + .03, x1 - .03): B("dark", (x - .05, .09, F - .03), (x + .05, .275, 2.98), "EPost")
        B("glass", (x0 + .04, .125, F - .02), (x1 - .04, .145, 2.99), "EGlass"); B("chrome", (x0 + .10, .20, F + .015), (x1 - .10, .24, F + .13), "ELeafRail"); B("glass", (x0 + .11, .212, F + .11), (x1 - .11, .228, 2.93), "ELeaf")
        hx = x1 - .22 if s == 1 else x0 + .22; TU("chrome", [(hx, .30, 1.0), (hx, .30, 1.6)], .022); [TU("chrome", [(hx, .20, z), (hx, .305, z)], .014) for z in (1.05, 1.55)]
    B("dark", (30.6, -1.5, .05), (33.4, -.2, F + .008), "Mat"); B("accent", (30.8, .6, F - .02), (33.2, 2.4, F + .010), "Mat2")
    # side glass
    for x, s in ((0, -1), (W, 1)):
        a, b, z0, z1 = SIDEWIN; i0, i1 = (x + .16, x + .18) if s < 0 else (x - .18, x - .16)
        B("glass", (i0, a - .03, z0 - .03), (i1, b + .03, z1 + .03), "SGlass"); o0, o1 = (x - .05, x + .37) if s < 0 else (x - .37, x + .05)
        for z, t in ((z0, .10), (z1, .10)): B("dark", (o0, a - .10, z - t / 2), (o1, b + .10, z + t / 2 + .004), "SRail")
        for i in range(9): d = a + (b - a) * i / 8; B("dark", (o0 + .012, d - .045, z0), (o1 - .012, d + .045, z1 + .02), "SMull")
        B("dark", (o0 + .03, a, 3.10), (o1 - .03, b, 3.18), "SMid")


def cladding():
    """what keeps the side and back walls from being blank: plinth, ribs, stripe bands, gates, pipes, signs, lamps, the roof"""
    NOW[0] = "Building"
    def seg(a, b, holes):
        out, p = [], a
        for h0, h1 in sorted(holes): out.append((p, h0)); p = h1
        return [s for s in out + [(p, b)] if s[1] - s[0] > .05]
    gates = [(a - .16, b + .16) for a, b in DOORS] + [(36.7, 38.2)]
    for a, b in seg(-.05, W + .05, gates): B("conc", (a, D - .02, -.12), (b, D + .07, .55), "Plinth")
    for x, s in ((0, -1), (W, 1)):
        B("conc", (x - (.07 if s < 0 else .02), -.02, -.125), (x + (.02 if s < 0 else .07), D + .06, .545), "Plinth")
        B("main", (x - (.045 if s < 0 else .02), 15.9, 4.62), (x + (.02 if s < 0 else .045), D + .03, 5.32), "Band"); B("accent", (x - (.05 if s < 0 else .02), 15.88, 4.38), (x + (.02 if s < 0 else .05), D + .035, 4.60), "Band")
        d = 16.3
        while d < D - .1: B("wall", (x - (.035 if s < 0 else .02), d - .03, .52), (x + (.02 if s < 0 else .035), d + .03, 4.40), "Rib"); d += .55
        for z in (5.75, 6.15, 6.55): B("wall", (x - (.03 if s < 0 else .02), .1, z - .03), (x + (.02 if s < 0 else .03), D - .05, z + .03), "HRib")
        M = LF if s < 0 else RT; TX("sign", " ".join(BR["name"]), .52, at(x + s * .05, 22.0, 4.98, M), .05)
        PR("accent", star(1.35), .08, at(x + s * .055, 22.0, 2.45, M), "SideStar"); PR("white", star(.92), .10, at(x + s * .06, 22.0, 2.45, M), "SideStar2")
        B("dark", (x - .06, -.06, H - .06), (x + .06, D + .06, H + .06), "Cap") if False else None
    for a, b in ((-.036, W + .036),): B("main", (a, D - .02, 4.625), (b, D + .045, 5.325), "Band"); B("accent", (a - .006, D - .02, 4.385), (b + .006, D + .05, 4.605), "Band")
    x = .4
    while x < W - .2:
        if not any(a - .1 < x < b + .1 for a, b in gates): B("wall", (x - .03, D - .02, .52), (x + .03, D + .035, 4.41), "Rib")
        x += .55
    TX("sign", "SERVICE", .56, at(47.5, D + .045, 4.975, BK), .05); TX("sign", "PARTS", .56, at(16, D + .045, 4.975, BK), .05)
    for z in (5.75, 6.15, 6.55): B("wall", (.1, D - .02, z - .03), (W - .1, D + .03, z + .03), "HRib")
    B("dark", (20.75, D - .02, .65), (30.25, D + .055, 4.25), "MuralFrame"); PRINT("mural", 9.2, 3.45, at(25.5, D + .065, 2.5, BK), .03)
    # parapet cap in four pieces
    for a, b in (((-.08, .12), (.40, D + .08)), ((W - .40, .12), (W + .08, D + .08))): B("dark", (a[0], a[1], H - .03), (b[0], b[1], H + .07), "Cap")
    B("dark", (.38, D - .40, H - .025), (W - .38, D + .075, H + .065), "Cap"); B("dark", (.38, .115, H - .025), (W - .38, .42, H + .065), "Cap")
    # gates rolled up: drum box, guides, a slat hem showing
    for i, (a, b) in enumerate(DOORS): gate(i, a, b)
    B("dark", (36.72, D - .05, F - .02), (38.18, D + .09, 2.62), "BDoorFrame"); B("steel", (36.84, D - .04, F - .015), (38.06, D + .115, 2.50), "BDoor"); B("chrome", (37.0, D + .10, 1.05), (37.06, D + .19, 1.30), "BHandle")
    for x in (.45, 34.6, W - .45): TU("steel", [(x, D + .12, H - .3), (x, D + .12, .30), (x, D + .30, .16)], .055, 8); [B("steel", (x - .09, D - .01, z), (x + .09, D + .20, z + .06), "Clip") for z in (1.6, 3.6, 5.6)]
    # roof plant, one block each, ducts, skylights, hatch
    for k, (x, d) in enumerate(((9, 20), (23, 20.5), (49, 20))):
        B("steel", (x - 1.6, d - 1.0, ROOF + .18), (x + 1.6, d + 1.0, ROOF + 1.45), "HVAC"); [B("dark", (x + s * 1.3 - .12, d - 1.05, ROOF - .02), (x + s * 1.3 + .12, d + 1.05, ROOF + .22), "Skid") for s in (-1, 1)]
        for s in (-.75, .75): Y("dark", (x + s, d, ROOF + 1.47), .56, .10, seg=20); Y("black", (x + s, d, ROOF + 1.515), .47, .05, seg=20); [B("steel", (x + s - .44, d - .03 + .01 * q, ROOF + 1.53 + .006 * q), (x + s + .44, d + .03 + .01 * q, ROOF + 1.56 + .006 * q), "Fan", rot=S.rotz(q * 60)) for q in range(3)]
        for z in range(6): B("dark", (x - 1.35, d + .97, ROOF + .38 + z * .16), (x + 1.35, d + 1.03, ROOF + .45 + z * .16), "Louvre")
        B("steel", (x + 1.55, d - .35, ROOF + .40), (x + 3.6, d + .35, ROOF + .95), "Duct"); B("steel", (x + 3.2, d - .36, ROOF - .02), (x + 3.92, d + .36, ROOF + .96), "DuctDown")
    for x in (6, 14, 22, 42, 50, 58): B("dark", (x - 1.3, 7.2, ROOF - .02), (x + 1.3, 9.8, ROOF + .30), "SkyCurb"); B("sign", (x - 1.18, 7.32, ROOF + .27), (x + 1.18, 9.68, ROOF + .36), "SkyLens")
    B("dark", (59.5, 24.2, ROOF - .02), (60.7, 25.4, ROOF + .45), "Hatch"); B("steel", (59.42, 24.12, ROOF + .43), (60.78, 25.48, ROOF + .52), "HatchLid")
    for k, x in enumerate((3.4, 30, 38, 61.5)): Y("steel", (x, 25.5, ROOF + .4), .12, .9, seg=12); Y("dark", (x, 25.5, ROOF + .92), .20, .12, seg=12)
    for d in range(6): Y("dark", (55.5, 21 + d * .01, ROOF + .02), .01, .01, seg=6) if False else None


def gate(i, a, b):
    for x in (a, b): B("steel", (x - .13, D - .30, F - .04), (x + .13, D + .11, 4.24), "Guide")
    B("steel", (a - .15, D - .32, 3.98), (b + .15, D + .13, 4.36), "GateHead"); B("wall", (a + .1, D - .14, 3.70), (b - .1, D - .08, 4.02), "Hem"); B("accent", (a + .11, D - .16, 3.66), (b - .11, D - .06, 3.73), "Hem2")
    Y("steel", ((a + b) / 2, D - WT - .30, 4.55), .27, b - a + .2, axis="X", seg=18); TX("white", str(i + 1), .55, at(a - .72, D + .055, 3.5, BK), .07)


def bays():
    NOW[0] = "Interior"
    for s in SLOTS:
        x, d = s["x"], s["d"]; Y("black", (x, d, F - .012), 3.24, .044, seg=64, n="Disc"); Y("chrome", (x, d, F - .005), 3.12, .042, seg=64, n="Disc"); Y("floor2", (x, d, F + .002), 3.04, .040, seg=64, n="Disc")
        for a in range(12):                                                              # tick marks round the plate, and its number in front
            q = math.radians(a * 30 + 15); B("white", (x + 2.78 * math.cos(q) - .10, d + 2.78 * math.sin(q) - .018, F + .010), (x + 2.78 * math.cos(q) + .10, d + 2.78 * math.sin(q) + .018, F + .028), "Tick", rot=S.rotz(-math.degrees(q)))
        TX("white", str(s["id"]), .62, at(x, d - 2.42, F + .0225, rot(180, "Z")), .012)
        TO("light", (x, d, 4.95), 2.05, .055, seg=40, rseg=8, n="Halo"); [TU("dark", [(x + 2.05 * math.cos(q), d + 2.05 * math.sin(q), 4.97), (x + .5 * math.cos(q), d + .5 * math.sin(q), CEIL + .02)], .010, 5) for q in (.6, 2.7, 4.8)]
        Y("dark", (x, d, CEIL - .02), .55, .07, seg=20)
        # the bay's stand: a lectern with the card, behind the car's tail on its right
        px, pd = x + 2.35, d + 3.62; B("dark", (px - .20, pd - .16, F - .01), (px + .20, pd + .16, F + .05), "StandFoot"); B("steel", (px - .035, pd - .035, F + .04), (px + .035, pd + .035, F + 1.05), "StandPole")
        B("main", (px - .26, pd - .19, F + 1.02), (px + .26, pd + .19, F + 1.07), "StandTop", rot=Matrix.Rotation(math.radians(-24), 3, "X")); B("sign", (px - .20, pd - .13, F + 1.065), (px + .20, pd + .13, F + 1.082), "Card", rot=Matrix.Rotation(math.radians(-24), 3, "X"), pivot=(px, -pd, F + 1.045))
    # stanchions with red ropes between neighbours
    for a, b in FRONT:
        xs = sorted(s["x"] for s in SLOTS if a < s["x"] < b)
        for u, v in zip(xs, xs[1:]):
            m = (u + v) / 2
            for d in (7.6, 9.3): Y("chrome", (m, d, F + .02), .16, .05, seg=16); Y("chrome", (m, d, F + .50), .024, .96, seg=8); SP("chrome", (m, d, F + 1.0), .045, seg=8)
            TU("accent", [(m, 7.6 + 1.7 * t, F + .92 - .26 * 4 * t * (1 - t)) for t in [k / 8 for k in range(9)]], .022, 6)


def plant(x, d, z, s=1.0, k=0):
    Y("white", (x, d, z + .22 * s), .20 * s, .46 * s, seg=14, r2=.26 * s); Y("soil", (x, d, z + .445 * s), .235 * s, .03, seg=14)
    r = random.Random(int(x * 100 + d * 7))
    for i in range(9):
        a = i * 2.4 + r.random(); l = (.55 + .5 * r.random()) * s; h = (.55 + .75 * r.random()) * s; m = "green" if i % 2 else "green2"
        M = at(x, d, z + .43 * s, rot(math.degrees(a), "Z") @ rot(90 - math.degrees(math.atan2(l * .55, h)), "Y").inverted() @ Matrix.Identity(4))
        PR(m, [(0, -.03 * s), (h * .55, -.10 * s), (h * 1.1, 0), (h * .55, .10 * s), (0, .03 * s)], .014, at(x, d, z + .42 * s, rot(math.degrees(a), "Z") @ rot(-(48 + 30 * r.random()), "Y")), "Leaf")


def desk(x, d, yaw=0, w=1.9):
    """a sales desk; the seller sits on its +d side"""
    g = lambda dx, dd: (x + dx, d + dd)
    B("wood", (x - w / 2, d - .42, F + .72), (x + w / 2, d + .42, F + .77), "Desk"); B("main", (x - w / 2 + .06, d - .36, F + .10), (x + w / 2 - .06, d - .31, F + .725), "DeskFront"); B("accent", (x - w / 2 + .052, d - .37, F + .52), (x + w / 2 - .052, d - .302, F + .58), "DeskLine")
    for s in (-1, 1): B("dark", (x + s * (w / 2 - .06) - .025, d - .39, F - .01), (x + s * (w / 2 - .06) + .025, d + .39, F + .73), "DeskLeg")
    B("white", (x + w / 2 - .52, d - .10, F + .06), (x + w / 2 - .10, d + .37, F + .715), "Drawers"); [B("chrome", (x + w / 2 - .40, d + .36, z), (x + w / 2 - .22, d + .39, z + .02), "Pull") for z in (F + .24, F + .42, F + .60)]
    B("black", (x - .28, d + .02, F + .92), (x + .28, d + .05, F + 1.25), "Mon"); B("blue", (x - .26, d + .045, F + .94), (x + .26, d + .056, F + 1.23), "MonFace"); B("black", (x - .03, d + .0, F + .76), (x + .03, d + .03, F + .95), "MonNeck"); B("black", (x - .12, d - .06, F + .765), (x + .12, d + .10, F + .78), "MonFoot")
    B("black", (x - .22, d + .20, F + .765), (x + .20, d + .34, F + .785), "Keys"); B("white", (x - .72, d - .12, F + .765), (x - .50, d + .18, F + .777), "Paper"); Y("accent", (x - .60, d - .26, F + .81), .04, .10, seg=10); Y("dark", (x + .62, d - .24, F + .815), .035, .11, seg=8); [TU("yellow" if k else "blue", [(x + .62, d - .24, F + .80), (x + .62 + .03 * k - .015, d - .25, F + .97)], .006, 5) for k in (0, 1)]


def showroom():
    NOW[0] = "Interior"
    # ceiling: dark trusses and light panels
    for i in range(15):
        x = 2.2 + i * (W - 4.4) / 14; B("dark", (x - .05, WT - .01, CEIL - .17), (x + .05, PART + .02, CEIL + .01), "Truss")
    for d in (3.0, 9.6, 13.4): B("dark", (WT - .01, d - .035, CEIL - .115), (W - WT + .01, d + .035, CEIL + .012), "Runner")
    for i in range(14):
        x = 2.2 + (i + .5) * (W - 4.4) / 14
        for d in (11.4, 15.2): B("light", (x - .95, d - .16, CEIL - .045), (x + .95, d + .16, CEIL + .01), "Panel")
    # feature wall with the reception in front of it, on the entrance axis
    B("main", (28.4, 13.6, F - .02), (35.6, 13.95, 3.9), "Feature"); B("accent", (28.3, 13.55, 3.86), (35.7, 14.0, 4.02), "FeatureCap"); B("wood", (28.36, 13.57, F - .015), (35.64, 13.98, F + .16), "FeatureFoot")
    TX("sign", " ".join(BR["name"]), .86, at(32, 13.6, 3.18, FR), .06); PR("neon", star(.44), .05, at(32, 13.6, 2.22, FR), "FStar"); [TU("neonb", [(32 + s * .62, 13.57, z), (32 + s * 2.6, 13.57, z)], .022, 6) for s in (-1, 1) for z in (2.10, 2.22, 2.34)]
    B("light", (28.6, 13.53, 3.80), (35.4, 13.59, 3.845), "FWash"); PRINT("tv", 3.3, 1.65, at(32, 13.955, 2.2, BK), .05)
    pts = [(1.95 * math.cos(q), .75 * math.sin(q)) for q in [math.pi + math.pi * k / 14 for k in range(15)]]                     # a curved desk, bow to the door
    arc = lambda R0, R1, z0, z1, m, e=[0]: e.__setitem__(0, e[0] + .007) or PR(m, [(R1 * math.cos(q), R1 * .55 * math.sin(q)) for q in [math.pi * k / 18 for k in range(19)]] + [(R0 * math.cos(q), R0 * .55 * math.sin(q)) for q in [math.pi * k / 18 for k in range(18, -1, -1)]], z1 - z0, at(32, 11.9 + e[0], (z0 + z1) / 2), "Reception")
    arc(1.75, 2.05, F - .02, F + 1.04, "wood"); arc(1.60, 2.14, F + 1.03, F + 1.09, "white"); arc(1.70, 2.09, F + .30, F + .36, "accent"); arc(1.35, 1.80, F + .74, F + .79, "white"); arc(1.68, 2.13, F - .01, F + .09, "dark")
    for a in (60, 120): q = math.radians(a); B("black", (32 + 1.55 * math.cos(q) - .24, 11.9 - .85 * math.sin(q) - .015, F + .86), (32 + 1.55 * math.cos(q) + .24, 11.9 - .85 * math.sin(q) + .015, F + 1.15), "RMon"); B("black", (32 + 1.55 * math.cos(q) - .03, 11.9 - .85 * math.sin(q) - .022, F + .77), (32 + 1.55 * math.cos(q) + .03, 11.9 - .85 * math.sin(q) + .008, F + .88), "RNeck")
    PR("accent", star(.24), .05, at(32, 11.9 - 2.05 * .55, F + .66, FR), "DeskStar"); Y("white", (33.0, 10.95, F + 1.15), .06, .14, seg=10); [SP("accent", (33.0 + .05 * math.cos(q), 10.95 + .05 * math.sin(q), F + 1.27), .045, seg=8) for q in (0, 2.1, 4.2)]; Y("chrome", (31.1, 10.92, F + 1.10), .05, .05, seg=12)
    PROP(PRO + "SM_Prop_Chair_01", 32, 12.35, F, 180)
    # sales desks: two each side of the reception
    for x in (15.6, 21.2, 41.2, 46.8):
        desk(x, 12.7); PROP(PRO + "SM_Prop_Chair_01", x, 13.75, F, 180); [PROP(PRO + "SM_Prop_Chair_02", x + s * .52, 11.65, F, 0 + s * 8) for s in (-1, 1)]
        B("carpet", (x - 1.7, 11.0, F - .02), (x + 1.7, 14.6, F + .008), "DeskRug")
    for x in (18.4, 26.4, 37.6, 44.0): plant(x, 13.0, F - .005, 1.25)
    # lounge on the left: rug, couches (vanilla), seats you can sit on, table, coffee bar, screen
    B("carpet", (1.3, 10.6, F - .02), (9.6, 14.9, F + .009), "Rug"); B("main", (1.55, 10.85, F - .015), (9.35, 14.65, F + .015), "Rug2"); PR("white", star(.9), .012, at(5.4, 12.75, F + .0155), "RugStar")
    PROP(PRO + "SM_Prop_Couch_01", 5.4, 14.35, F, 180); PROP(PRO + "SM_Prop_Couch_01", 2.05, 12.75, F, -90); PROP("SeatRow", 8.7, 12.7, F, 90)
    B("wood", (4.55, 12.35, F + .36), (6.25, 13.15, F + .41), "Table"); [B("dark", (4.65 + a * 1.44, 12.43 + b * .58, F - .012), (4.71 + a * 1.44, 12.49 + b * .58, F + .365), "TLeg") for a in (0, 1) for b in (0, 1)]
    for k, (x, d, m) in enumerate(((4.85, 12.6, "accent"), (5.35, 12.85, "blue"), (5.9, 12.62, "yellow"))): B(m, (x - .11, d - .15, F + .40), (x + .11, d + .15, F + .418 + .003 * k), "Mag", rot=S.rotz(k * 25 - 20))
    # coffee bar along the left window's end
    B("wood", (WT - .01, 15.45, F - .01), (4.6, 16.05, F + .98), "Bar"); B("white", (WT - .015, 15.38, F + .97), (4.68, 16.12, F + 1.03), "BarTop"); B("accent", (WT, 15.435, F + .45), (4.62, 15.50, F + .53), "BarLine")
    B("chrome", (.9, 15.55, F + 1.02), (1.65, 15.98, F + 1.50), "Espresso"); B("black", (.95, 15.52, F + 1.12), (1.60, 15.60, F + 1.38), "EspFace"); [Y("chrome", (x, 15.50, F + 1.19), .035, .07, seg=8) for x in (1.12, 1.42)]
    for k in range(5): Y("white", (2.05 + k * .13, 15.85, F + 1.075), .042, .10, seg=10)
    Y("glass", (3.2, 15.75, F + 1.15), .17, .24, seg=16); [TO("card" if k % 2 else "orange", (3.2, 15.75, F + 1.055 + k * .05), .075, .024, seg=12, rseg=6) for k in range(3)]; B("steel", (3.75, 15.55, F + 1.02), (4.35, 15.98, F + 1.62), "Fridge"); B("neonb", (3.80, 15.535, F + 1.10), (4.30, 15.565, F + 1.55), "FridgeGlow")
    for x in (1.1, 2.2, 3.3): Y("dark", (x, 14.98, F + .02), .19, .05, seg=16); Y("chrome", (x, 14.98, F + .36), .03, .68, seg=8); Y("accent", (x, 14.98, F + .72), .19, .09, seg=16)
    PRINT("menu", 1.35, 1.35, at(1.3, PART - .022, 3.75, FR), .05); TX("neon", "COFFEE", .55, at(4.0, PART - .03, 3.72, FR), .05)
    # partition: posters, the deal board, room names
    for k, (n, x) in enumerate((("p_muscle", 9.6), ("p_oval", 11.6), ("p_rally", 17.0), ("p_race", 19.0))): B("dark", (x - .73, PART - .035, 3.02), (x + .73, PART + .01, 5.16), "PFrame"); PRINT(n, 1.32, 1.98, at(x, PART - .045, 4.09, FR), .02)
    B("dark", (6.55, PART - .035, 3.02), (8.65, PART + .01, 4.98), "PFrame"); PRINT("deal", 1.86, 1.86, at(7.6, PART - .045, 4.0, FR), .02)
    for s, a, b in (("SALES", 5.6, 6.9), ("FINANCE", 13.1, 14.4), ("MANAGER", 20.0, 21.3), ("SERVICE", 35.0, 36.4)): B("main", (a - .02, PART - .075, 2.74), (b + .02, PART + .02, 2.99), "RoomPlate"); TX("sign", s, .20, at((a + b) / 2, PART - .075, 2.865, FR), .02)
    TX("neon", "PARTS  &  GEAR", .62, at(25.55, PART - .02, 4.35, FR), .05); PRINT("p_muscle", 1.32, 1.98, at(24.1, PART - .02, 4.55, FR), .02) if False else None
    # wheel and tyre wall on the right, the crate engine in front of it
    B("wood", (48.2, PART - .06, .75), (62.9, PART + .02, 4.75), "WheelWall"); [B("dark", (48.3, PART - .085, z), (62.8, PART - .04, z + .05), "Rail") for z in (1.32, 2.62, 3.92)]
    for k in range(8):
        for j, z in enumerate((1.62, 2.92)): wheel(49.3 + k * 1.78, PART - .235, z + .0, ("chrome", "accent", "dark", "white", "yellow", "steel", "blue")[(k * 3 + j * 2) % 7], 5 + (k + j) % 3 * 2 - (1 if k % 2 else 0))
    TX("sign", "WHEELS", .52, at(55.5, PART - .06, 4.32, FR), .05)
    for k, x in enumerate((49.6, 51.4, 60.4, 62.2)): [TO("rubber", (x, 15.5, F + .135 + j * .235), .30, .125, seg=22, rseg=8) for j in range(4 - k % 2)]
    engine(55.9, 13.6)
    # the mural over the partition's right half is the workshop's side; this one is on the short wall by the lounge's end
    for x in (12.9, 25.3, 39.0, 50.6): Y("dark", (x, 10.15, CEIL - .24), .05, .30, seg=8); [Y("light", (x + dx, 10.15, CEIL - .42), .11, .16, seg=12) for dx in (-.25, .25)]; B("dark", (x - .3, 10.12, CEIL - .41), (x + .3, 10.18, CEIL - .36), "Bar")
    for x in (28.0, 36.0): plant(x, 2.2, F - .005, 1.45)
    for d, x in ((10.2, 63.0), (15.9, 47.4)): plant(x, d, F - .005, 1.2)


def wheel(x, d, z, m, n):
    """a wheel hung on the wall, face to the room"""
    n = max(4, n); TO("rubber", (x, d, z), .335, .115, axis="Y", seg=26, rseg=8); Y(m, (x, d + .02, z), .262, .17, axis="Y", seg=26); Y("dark", (x, d - .055, z), .222, .06, axis="Y", seg=22)
    for k in range(n): a = 2 * math.pi * k / n; B(m, (x - .024, d - .112, z + .05), (x + .024, d - .072, z + .238), "Spoke", rot=Matrix.Rotation(a, 3, "Y"), pivot=(x, -d, z))
    Y(m, (x, d - .092, z), .078, .070, axis="Y", seg=14); Y("chrome", (x, d - .13, z), .026, .03, axis="Y", seg=10)


def engine(x, d, label="CRATE  V8"):
    B("floor2", (x - 1.3, d - 1.0, F - .01), (x + 1.3, d + 1.0, F + .16), "EPlinth"); B("accent", (x - 1.33, d - 1.03, F + .13), (x + 1.33, d + 1.03, F + .20), "EPlinthTop")
    z = F + .85; [B("steel", (x + s * .42 - .04, d - .35, F + .18), (x + s * .42 + .04, d + .35, F + .24), "EFoot") for s in (-1, 1)]; [B("steel", (x + s * .42 - .035, d - .035, F + .22), (x + s * .42 + .035, d + .035, z - .1), "EPost") for s in (-1, 1)]
    B("accent", (x - .42, d - .22, z - .22), (x + .42, d + .22, z + .16), "Block"); B("dark", (x - .36, d - .15, z - .36), (x + .36, d + .15, z - .20), "Sump")
    for s in (-1, 1):
        R = Matrix.Rotation(math.radians(s * 42), 3, "X"); c = (x, -d, z + .06)
        B("accent", (x - .39 - s * .004, d - .13, z + .18), (x + .39 + s * .004, d + .13, z + .40), "Head", rot=R, pivot=c); B("chrome", (x - .37 - s * .004, d - .10, z + .39), (x + .37 + s * .004, d + .10, z + .50), "Cover", rot=R, pivot=c)
        for k in range(4): px = x - .285 + k * .19; TU("chrome", [(px, d - s * .30, z + .12), (px, d - s * .47, z + .05), (px + .03, d - s * .50, z - .14)], .028, 8)
        TU("chrome", [(x - .32, d - s * .50, z - .14), (x + .50, d - s * .50, z - .16)], .045, 8)
    B("steel", (x - .30, d - .12, z + .20), (x + .30, d + .12, z + .40), "Intake"); Y("dark", (x, d, z + .46), .10, .16, seg=14); Y("chrome", (x, d, z + .56), .26, .10, seg=24); Y("accent", (x, d, z + .56), .275, .05, seg=24); Y("chrome", (x, d, z + .625), .04, .05, seg=10)
    for px, pz, r in ((x - .47, z - .10, .13), (x - .47, z + .20, .09)): Y("dark", (px, d, pz), r, .05, axis="X", seg=18)
    TX("sign", "CRATE V8", .13, at(x, d - 1.03, F + .165, FR), .012) if False else None; B("main", (x - .55, d - 1.05, F + .02), (x + .55, d - .98, F + .12), "EPlate"); TX("sign", label, .085, at(x, d - 1.05, F + .07, FR), .012)


def rooms():
    NOW[0] = "Interior"
    for k, x0 in enumerate((WT, 7.68, 15.18)):
        x1 = (7.52, 15.02, 22.32)[k]; xm = (x0 + x1) / 2 - .4
        desk(xm, 20.2); PROP(PRO + "SM_Prop_Chair_01", xm, 21.25, F, 180); [PROP(PRO + "SM_Prop_Chair_02", xm + s * .52, 19.2, F, 0) for s in (-1, 1)]
        B("steel", (x1 - .75, 21.9, F - .01), (x1 - .15, 22.49, F + 1.35), "Cabinet"); [B("chrome", (x1 - .52, 21.87, F + .28 + j * .33), (x1 - .38, 21.92, F + .31 + j * .33), "CPull") for j in range(4)]
        B("main" if k != 1 else "accent", (x0 + .02, 22.44, F + 2.55), (x1 - .02, 22.51, F + 2.95), "Stripe"); plant(x0 + .55, 21.9, F - .006, 1.05)
        for j in range(3): B("wood", (xm - .9 + j * .72, 22.46, F + 1.55), (xm - .35 + j * .72, 22.515, F + 2.2), "Cert"); B("white", (xm - .85 + j * .72, 22.45, F + 1.60), (xm - .40 + j * .72, 22.47, F + 2.15), "Cert2")
        for d in (18.6, 21.0): B("light", ((x0 + x1) / 2 - .8, d - .15, CEIL - .04), ((x0 + x1) / 2 + .8, d + .15, CEIL + .01), "Panel")
        B("carpet", (x0 + .9, 18.4, F - .02), (x1 - .9, 21.7, F + .008), "ORug")
    # parts counter
    B("main", (24.4, 19.3, F - .01), (31.0, 19.95, F + 1.02), "PCounter"); B("wood", (24.3, 19.2, F + 1.01), (31.1, 20.02, F + 1.07), "PTop"); B("accent", (24.42, 19.285, F + .5), (30.98, 19.35, F + .6), "PLine"); TX("sign", "PARTS", .34, at(27.7, 19.3, F + .80, FR), .02)
    B("black", (25.2, 19.45, F + 1.06), (25.65, 19.75, F + 1.13), "Till"); B("black", (25.22, 19.58, F + 1.12), (25.63, 19.62, F + 1.42), "Till2"); Y("chrome", (30.2, 19.5, F + 1.10), .05, .07, seg=12)
    B("wood", (23.0, 22.12, F - .01), (30.9, 22.50, F + .12), "SBase")
    for i in range(6): x = 23.0 + i * 1.58; B("wood", (x - .03, 22.08, F), (x + .03, 22.49, F + 2.9), "SSide")
    r = random.Random(3)
    for z in (.62, 1.16, 1.70, 2.24, 2.78):
        B("wood", (23.0, 22.10, F + z), (30.9, 22.48, F + z + .035), "SShelf")
    for z in (.12, .655, 1.195, 1.735, 2.275):
        for i in range(5):
            x = 23.10 + i * 1.58
            while x < 23.0 + (i + 1) * 1.58 - .40:
                w = r.choice((.22, .30, .38)); h = r.uniform(.22, .42); B(r.choice(("card", "accent", "blue", "yellow", "white", "orange", "card")), (x, 22.13 + r.random() * .04, F + z - .01), (x + w, 22.44, F + z + h), "Part"); x += w + .035
    # merch: a rail of jackets, shirts and caps on the left wall, oil cans in a pyramid
    for z in (1.9,): TU("chrome", [(22.75, 17.9, F + z), (22.75, 21.7, F + z)], .02, 8); [TU("chrome", [(22.45, d, F + z), (22.76, d, F + z)], .016, 6) for d in (18.0, 21.6)]
    for k in range(9): d = 18.25 + k * .39; PR(("accent", "main", "white", "yellow", "main", "accent", "dark", "white", "blue")[k], [(-.24, 0), (.24, 0), (.22, .62), (.40, .52), (.44, .64), (.14, .80), (-.14, .80), (-.44, .64), (-.40, .52), (-.22, .62)][::1], .07, at(22.76, d, F + 1.06, rot(90, "X")), "Shirt")
    for k in range(8): d = 18.2 + k * .46; SP(("accent", "main", "white", "yellow")[k % 4], (22.62, d, F + 2.45), .10, (1, 1, .75), seg=10); Y(("accent", "main", "white", "yellow")[k % 4], (22.74, d, F + 2.415), .085, .018, seg=12)
    B("wood", (22.46, 18.0, F + 2.36), (22.86, 21.8, F + 2.40), "CapShelf"); TX("sign", "GEAR", .42, at(22.48, 19.9, 3.55, RT), .04)
    for j, n in enumerate((4, 3, 2, 1)): [Y(("accent", "yellow")[(i + j) % 2], (32.3 - (n - 1) * .11 + i * .22, 18.6, F + .125 + j * .245), .10, .25, seg=12) for i in range(n)]
    for x in (24.8, 28.0, 31.2): B("light", (x - .9, 18.1, CEIL - .04), (x + .9, 18.4, CEIL + .01), "Panel"); B("light", (x - .9, 21.0, CEIL - .04), (x + .9, 21.3, CEIL + .01), "Panel")
    # stock room
    for row, d in enumerate((23.2, 26.9)):
        for i in range(7):
            x = 1.2 + i * 4.1
            if row == 0 and x > 27: continue
            for px in (x, x + 3.7): [B("blue", (px - .04, d + q - .04, F - .01), (px + .04, d + q + .04, F + 3.1), "Rack") for q in (-.38, .38)]
            for z in (.35, 1.25, 2.15, 3.0): B("orange", (x - .03, d - .40, F + z), (x + 3.73, d + .40, F + z + .06), "RackShelf")
            for z in (.35, 1.25, 2.15):
                if (i + row + int(z)) % 3 == 0: [TO("rubber", (x + .45 + j * .30, d, F + z + .06 + .335), .22, .115, axis="X", seg=18, rseg=8) for j in range(10)]
                else:
                    q = x + .15
                    while q < x + 3.0: w = r.uniform(.4, .8); B("card", (q, d - .32, F + z + .05), (q + w, d + .30, F + z + r.uniform(.40, .72)), "Carton"); q += w + .06
    for x in (6, 14, 22, 30): B("light", (x - .9, 24.9, CEIL - .04), (x + .9, 25.2, CEIL + .01), "Panel")
    B("steel", (30.6, 24.6, F + .10), (31.9, 25.4, F + .16), "Cart"); [Y("rubber", (30.75 + a * 1.0, 24.7 + b * .6, F + .05), .05, .04, axis="Y", seg=10) for a in (0, 1) for b in (0, 1)]; TU("steel", [(30.65, 24.7, F + .15), (30.60, 24.7, F + 1.0), (30.60, 25.3, F + 1.0), (30.65, 25.3, F + .15)], .02, 6); B("card", (30.95, 24.7, F + .155), (31.6, 25.25, F + .62), "Carton")


def lift(x, d):
    for s in (-1, 1):
        px = x + s * 1.75; B("blue", (px - .16, d - .20, F - .01), (px + .16, d + .20, F + 3.7), "LiftPost"); B("dark", (px - .34, d - .36, F - .015), (px + .34, d + .36, F + .035), "LiftBase"); B("yellow", (px - s * .10 - .12, d - .23, F + .28), (px - s * .10 + .12, d + .23, F + .85), "Carriage")
        for q in (-1, 1): B("yellow", (px - s * .14, d + q * .06, F + .30), (px - s * 1.02, d + q * .16, F + .40), "Arm", rot=S.rotz(-q * s * -38), pivot=(px - s * .14, -(d + q * .1), F + .35)); 
    B("blue", (x - 1.95, d - .14, F + 3.62), (x + 1.95, d + .14, F + 3.80), "LiftTop")


def workshop():
    NOW[0] = "Interior"
    B("yellow", (34.25, 23.35, F - .02), (W - WT - .02, 23.47, F + .006), "Line")
    for i, (a, b) in enumerate(DOORS):                                                   # a two-post lift inside each gate
        x = (a + b) / 2; d = 22.0
        lift(x, d)
        B("yellow", (a + .1, 24.0, F - .02), (a + .2, 27.6, F + .008), "Lane"); B("yellow", (b - .2, 24.0, F - .02), (b - .1, 27.6, F + .008), "Lane")
    # bench with pegboard and tools under the viewing window's right, tool chests
    B("steel", (48.4, 17.22, F + .02), (55.4, 17.92, F + .86), "Bench"); B("wood", (48.3, 17.19, F + .85), (55.5, 17.98, F + .92), "BenchTop"); [B("accent", (48.5 + k * 1.15, 17.90, F + .12 + j * .24), (49.55 + k * 1.15, 17.945, F + .32 + j * .24), "Drawer") for k in range(6) for j in range(3)]; [B("chrome", (48.85 + k * 1.15, 17.94, F + .24 + j * .24), (49.2 + k * 1.15, 17.965, F + .26 + j * .24), "Pull") for k in range(6) for j in range(3)]
    B("dark", (48.4, 17.19, F + 1.15), (55.4, 17.235, F + 2.45), "Peg"); r = random.Random(8)
    for k in range(22): x = 48.7 + k * .30; h = r.uniform(.25, .6); z = F + 1.35 + (k % 2) * .5; m = r.choice(("chrome", "accent", "yellow", "steel")); B(m, (x - .02, 17.23, z), (x + .02, 17.255, z + h), "Tool"); Y("chrome", (x, 17.245, z + h), .045, .040, axis="Y", seg=8)
    B("steel", (49.6, 17.35, F + .91), (49.95, 17.65, F + 1.10), "Vice"); B("steel", (49.55, 17.62, F + 1.0), (50.0, 17.82, F + 1.12), "Vice2")
    TX("sign", "SERVICE  BAY", .42, at(51.9, PART + .20, 4.2, rot(90, "X")), .04)
    for k, x in enumerate((57.0, 59.0)):
        B("accent", (x - .55, 17.25, F + .10), (x + .55, 17.85, F + 1.02), "Chest"); B("dark", (x - .58, 17.22, F + 1.0), (x + .58, 17.88, F + 1.05), "ChestTop"); B("accent", (x - .45, 17.27, F + 1.04), (x + .45, 17.75, F + 1.42), "ChestUp"); [B("chrome", (x - .42, 17.845, F + .20 + j * .155), (x + .42, 17.875, F + .225 + j * .155), "Pull") for j in range(5)]; [B("chrome", (x - .35, 17.745, F + 1.12 + j * .11), (x + .35, 17.77, F + 1.14 + j * .11), "Pull") for j in range(3)]; [Y("rubber", (x + a * .42, 17.55 + b * .2, F + .055), .055, .05, axis="Y", seg=10) for a in (-1, 1) for b in (-1, 1)]
    # tyre rack, drums, compressor, reel, bins
    for i in range(2):
        x = 60.9; z0 = F + .45 + i * 1.0; [TU("steel", [(x, d, z0), (W - WT - .1, d, z0)], .025, 6) for d in (18.9, 23.0)] if False else None
    for z in (.55, 1.45, 2.35):
        for q in (62.75, 63.25): TU("steel", [(q, 18.6, F + z), (q, 24.4, F + z)], .025, 6)
        [TO("rubber", (63.0, 18.95 + j * .31, F + z + .30), .225, .115, axis="Y", seg=18, rseg=8) for j in range(17)]
    for d in (18.55, 21.5, 24.45): [B("blue", (q - .035, d - .035, F - .01), (q + .035, d + .035, F + 2.9), "RackPost") for q in (62.62, 63.38)]
    for k, m in enumerate(("blue", "accent", "blue")): Y(m, (57.6 + k * .72, 27.1, F + .44), .30, .90, seg=18); [TO(m, (57.6 + k * .72, 27.1, F + z), .30, .02, seg=18, rseg=6) for z in (.30, .60)]; Y("dark", (57.6 + k * .72 + .1, 27.1, F + .90), .05, .05, seg=8)
    Y("accent", (61.6, 26.8, F + .55), .32, 1.3, axis="X", seg=18); [B("dark", (61.6 + s * .45 - .05, 26.55, F - .01), (61.6 + s * .45 + .05, 27.05, F + .32), "CFoot") for s in (-1, 1)]; B("steel", (61.3, 26.6, F + .84), (61.9, 27.0, F + 1.16), "Motor")
    for d in (19.8, 24.0): TO("yellow", (34.36, d, F + 2.9), .20, .055, axis="X", seg=20, rseg=8); Y("dark", (34.32, d, F + 2.9), .13, .28, axis="X", seg=14)
    for x in (37, 42.3, 47.5, 52.7, 58, 62): [B("light", (x - .9, d - .12, CEIL - .045), (x + .9, d + .12, CEIL + .01), "Panel") for d in (19.0, 25.4)]
    PROP(PRO + "SM_Prop_Tyre_Stack_05", 47.5, 26.6, F + .04, 0); PROP(PRO + "SM_Prop_Front_Jack_01", 38.4, 25.2, F, 30); PROP(AST + "StreetProps/SM_toolbox", 53.6, 17.55, F + .92, 90)
    B("card", (35.0, 26.6, F - .01), (35.8, 27.3, F + .6), "Carton"); B("card", (35.1, 26.7, F + .59), (35.7, 27.2, F + 1.05), "Carton")
    B("wood", (34.15, 18.2, F + .55), (34.6, 20.2, F + .62), "WaitBench"); [B("dark", (34.25, d - .04, F - .01), (34.55, d + .04, F + .56), "WLeg") for d in (18.4, 20.0)]


def slab():
    """the forecourt slab (9 cm up, ramps at its edges: site "ramp" = metres out per side, front right back left), stall lines, planters, the totem, pennants. Site polygon from the config."""
    NOW[0] = "Lot"; P = SITE["slab"]; Z = SLAB; n = len(P); g = SITE.get("ramp", [.95] * n)
    pts = [Vector(p) for p in P]; ar = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])); assert ar > 0, "slab polygon must run front-left, front-right, back-right, back-left"
    off = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]; u, v = (b - a).normalized(), (c - b).normalized(); m, k = Vector((u.y, -u.x)), Vector((v.y, -v.x)); q = m.dot(k); G = (g[i - 1], g[i]); off.append(b + m * ((G[0] - q * G[1]) / (1 - q * q)) + k * ((G[1] - q * G[0]) / (1 - q * q)))
    bm = bmesh.new(); ring = lambda q, z: [bm.verts.new((p.x, -p.y, z)) for p in q]; t, e, b = ring(pts, Z), ring(off, -.03), ring(off, -.40)
    bm.faces.new(t); bm.faces.new(b)
    for i in range(n): j = (i + 1) % n; bm.faces.new((t[i], t[j], e[j], e[i])); bm.faces.new((e[i], e[j], b[j], b[i]))
    d0, d1 = P[0][1], P[2][1]; J = [d0 + 4.4 * i for i in range(1, 99) if d0 + 4.4 * i < d1 - .5]      # expansion joints: strips of the slab's own top, dead flush, never past its edge
    for q in [d + e for d in J for e in (-.035, .035)]:
        top = [f for f in bm.faces if all(v.co.z > Z - 1e-6 for v in f.verts)]; bmesh.ops.bisect_plane(bm, geom=[*top, *{e for f in top for e in f.edges}, *{v for f in top for v in f.verts}], plane_co=(0, -q, 0), plane_no=(0, 1, 0))
    o = reg(S.finish("Slab_0", bm, C["conc2"])); o.data.materials.append(C["conc"])
    for f in o.data.polygons: f.material_index = int(f.center.z > Z - 1e-6 and any(abs(-f.center.y - d) < .02 for d in J))
    # 29 Dec 2026 (user: a border between the pavement and the dealer): the trench between the slab and the raised pavement is filled level with
    # both. A strip = its cross lines [inner x, d, outer x, d, 1 at slab height / 0 on the asphalt], the outer edge 2 cm into the pavement's kerb
    for k, V in enumerate(SITE.get("verge", [])):
        bm = bmesh.new(); C_ = [[bm.verts.new((x, -d, z)) for x, d, z in ((a, b, h), (e, f, h), (e, f, -.38), (a, b, -.38))] for a, b, e, f, q in V for h in [Z if q else -.03]]
        for u, v in zip(C_, C_[1:]):
            for i in range(4): bm.faces.new((u[i], u[(i + 1) % 4], v[(i + 1) % 4], v[i]))
        bm.faces.new(C_[0]); bm.faces.new(C_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); reg(S.finish(f"Slab_V{k}", bm, C["conc2"]))
    L = lambda d: P[0][0] + (P[3][0] - P[0][0]) * (d - d0) / (d1 - d0); R = lambda d: P[1][0] + (P[2][0] - P[1][0]) * (d - d0) / (d1 - d0)
    line = lambda m, a, b, h=.006: B(m, (a[0], a[1], Z - .03), (b[0], b[1], Z + h), "Paint")
    return d0, L, R, line


def lot():
    NOW[0] = "Lot"; Z = SLAB; d0, L, R, line = slab()
    # customer stalls along the boulevard, 2.95 m wide, with planters every six
    x = -6.6; i = 0; ST = []
    while x < SITE.get("stalls_to", 69):
        if i % 7 == 6: planter(x + .75, d0 + 2.7, 1.1, 4.2); x += 1.5; i += 1; continue
        ST.append(x); [line("white", (q - .06, d0 + .5), (q + .06, d0 + 5.6), .011) for q in ([x] if (i % 7) else [x + .06])]; line("white", (x + 2.89, d0 + .5), (x + 2.95, d0 + 5.6), .0165) if i % 7 == 5 else None
        B("conc", (x + .55, d0 + .62, Z - .02), (x + 2.35, d0 + .80, Z + .11), "WheelStop"); x += 2.95; i += 1
    # drive lane arrows toward the way out, yellow keep-clear hatch in front of the openings
    for s in SLOTS: [line("yellow", (s["x"] + q * 2.62 - .06, -5.2), (s["x"] + q * 2.62 + .06, -1.95), .011) for q in (-1, 1)]; line("yellow", (s["x"] - 2.60, -5.32), (s["x"] + 2.60, -5.21), .011)
    for x in (2, 20, 44, 62): PR("yellow", [(-1.5, -.12), (.4, -.12), (.4, -.45), (1.4, 0), (.4, .45), (.4, .12), (-1.5, .12)], .04, at(x, SITE["lane_d"], Z - .008, rot(180, "Z")), "Arrow")
    # paving: a red-edged walk from the stalls to the door, a darker apron along the glass
    B("floor2", (30.0, d0 + 6.4, Z - .03), (34.0, -2.10, Z + .0055), "Walk"); [B("accent", (x - .10, d0 + 6.38, Z - .03), (x + .10, -2.11, Z + .011), "Walk") for x in (29.95, 34.05)]
    for i in range(8): line("white", (30.35 + i * .46, -15.6), (30.35 + i * .46 + .24, -12.4), .011)
    for a, b in ((-.3, 27.6), (36.4, W + .3)): B("conc", (a, -1.88, Z - .03), (b, -.42, Z + .0055), "Apron")
    # planters at the pillars between the bays, bollards by the entrance
    for a, b in FRONT:
        xs = sorted(s["x"] for s in SLOTS if a < s["x"] < b); [planter((u + v) / 2, -.62, 1.35, .72, low=True) for u, v in zip(xs, xs[1:])]
    for x in (28.1, 35.9): [Y("steel", (x, -2.7 - q * 1.2, Z + .42), .075, .92, seg=12) for q in (0, 1)]; [Y("accent", (x, -2.7 - q * 1.2, Z + .74), .082, .10, seg=12) for q in (0, 1)]
    totem(-7.9, d0 + 1.6 + 1.2)
    pennants(d0, [-3.0, 17.0, 34.9] if OUTS else [-3.0, 17.0, 47.0, 70.0])
    if OUTS: outside(d0)
    # back yard: a fenced bin store, tyres
    x, d = 5.0, D + 3.0
    for a, b in (((x + .01, d + 2.6), (x + 5.99, d + 2.7)), ((x, d - .02), (x + .1, d + 2.65)), ((x + 5.9, d - .02), (x + 6.0, d + 2.65))): B("wood", (*a, Z - .03), (*b, 2.0 - .02 * (b[0] - a[0] < 1)), "Fence")
    for k, m in enumerate(("main", "green")): B(m, (x + .5 + k * 2.7, d + .6, .22), (x + 2.7 + k * 2.7, d + 2.0, 1.42), "Bin"); B("black", (x + .45 + k * 2.7, d + .55, 1.40), (x + 2.75 + k * 2.7, d + 2.05, 1.50), "Lid"); [Y("rubber", (x + .7 + k * 2.7 + a * 1.8, d + .8 + b, Z + .08), .09, .08, axis="Y", seg=10) for a in (0, 1) for b in (0, 1)]
    for x, d, yaw in ((12.6, D + 1.1, 0), (33.0, D + 1.2, 40)): PROP(PRO + "SM_Prop_Tyre_Stack_04", x, d, Z + .05, yaw)
    # lamps: only the three classes that already ship (LampStreet along the stalls, LampFlood on the yard, LampWall inside and out)
    for x in (12.6, 31.05): LAMPS.append(["LampStreet", x, d0 + 5.9, Z, 0])
    for s in SLOTS: LAMPS.append(["LampWall", s["x"], s["d"], CEIL - .16, 0, 90])                  # roll 90: the wall lamp's beam (+Y) straight down on the car
    LAMPS.append(["LampWall", 32, 9.0, CEIL - .02, 0, 90])
    for s in OUTS[1::2]: LAMPS.append(["LampWall", s["x"], s["d"], Z + 3.24, 0, 90])
    for x in (47.5,): LAMPS.append(["LampWall", x, PART + .21, 4.75, 0])
    LAMPS.append(["LampWall", 32, D + .06, 3.6, 0]); LAMPS.append(["LampFlood", 60.5, D + 12.5, Z, 180])
    return ST


def outside(d0):
    """sales spots along the boulevard, noses to the lane so a car drives straight out: marked plate, price board, one canopy on street-side posts"""
    Z = SLAB; xs = [s["x"] for s in OUTS]; p = xs[1] - xs[0]; a, b = xs[0] - p / 2, xs[-1] + p / 2; d = OUTS[0]["d"]; dp = d0 + .72; zc = Z + 3.30
    line = lambda m, u, v, h: B(m, (u[0], u[1], Z - .03), (v[0], v[1], Z + h), "Paint")
    for s in OUTS:
        x = s["x"]; line("floor2", (x - 1.95, d - 3.72), (x + 1.95, d + 4.0), .0055); [line("white", (x + q * 2.0 - .05, d - 3.74), (x + q * 2.0 + .05, d + 4.02), .011) for q in (-1, 1)]; line("accent", (x - 1.94, d + 4.03), (x + 1.94, d + 4.20), .011)
        TX("white", str(s["id"]), .85, at(x, d + 3.35, Z + .002, rot(0, "Z")), .02); B("conc", (x - .95, d - 3.62, Z - .02), (x + .95, d - 3.44, Z + .11), "WheelStop") if False else None
        # the board behind the tail: price side to the lane, the lot's name to the street
        B("main", (x - 1.55, dp - .06, Z + 1.02), (x + 1.55, dp + .06, Z + 2.42), "OBoard"); B("accent", (x - 1.58, dp - .075, Z + .94), (x + 1.58, dp + .075, Z + 1.06), "OBand"); B("sign", (x - 1.42, dp + .05, Z + 1.16), (x + 1.42, dp + .072, Z + 1.60), "OCard")
        TX("sign", f"SPOT {s['id']}", .56, at(x, dp + .06, Z + 2.02, BK), .03); TX("main", "PRICE AT THE CAR", .22, at(x, dp + .072, Z + 1.385, BK), .02); TX("sign", "FOR SALE", .52, at(x, dp - .06, Z + 1.90, FR), .03); [PR("neon", star(.13), .03, at(x + q, dp - .06, Z + 1.36, FR), "OStar") for q in (-.5, 0, .5)]
        for q in (-1.3, 1.3): B("steel", (x + q - .04, dp - .04, Z - .02), (x + q + .04, dp + .04, Z + 1.05), "OLeg")
        B("light", (x - 1.35, d - .10, zc - .035), (x + 1.35, d + .10, zc + .02), "OLight")
    for x in [a + .10] + [(u + v) / 2 for u, v in zip(xs, xs[1:])] + [b - .10]:
        B("steel", (x - .09, dp - .13, Z - .02), (x + .09, dp + .13, zc + .05), "OPost"); B("conc", (x - .20, dp - .24, Z - .03), (x + .20, dp + .24, Z + .24), "OFoot"); B("steel", (x - .07, dp - .20, zc + .16), (x + .07, d + 2.35, zc + .42), "ORib")
    B("white", (a - .15, dp - .42, zc), (b + .15, d + 2.55, zc + .18), "OCanopy"); B("main", (a - .22, d + 2.45, zc - .14), (b + .22, d + 2.68, zc + .52), "OFascia"); B("accent", (a - .24, d + 2.43, zc - .20), (b + .24, d + 2.71, zc - .10), "OFasciaFoot"); B("neon", (a - .15, d + 2.66, zc + .415), (b + .15, d + 2.71, zc + .455), "OLine")
    B("main", (a - .22, dp - .52, zc - .10), (b + .22, dp - .38, zc + .52), "OFascia"); B("accent", (a - .24, dp - .55, zc - .16), (b + .24, dp - .36, zc - .06), "OFasciaFoot")
    m = (a + b) / 2; TX("sign", "OPEN  AIR  LOT", .40, at(m, d + 2.68, zc + .18, BK), .04); TX("sign", "PICK  ONE  AND  DRIVE", .40, at(m, dp - .52, zc + .23, FR), .04)
    for q in (-9, -7.5, 7.5, 9): [PR("sign", star(.19), .04, at(m + q, e, zc + .19, M_), "OStar") for e, M_ in ((d + 2.68, BK), (dp - .52, FR))]


def planter(x, d, w, l, low=False):
    z = SLAB; h = .42 if low else .50
    B("conc", (x - w / 2, d - l / 2, z - .04), (x + w / 2, d + l / 2, z + h), "Planter"); B("dark", (x - w / 2 - .03, d - l / 2 - .03, z + h - .05), (x + w / 2 + .03, d + l / 2 + .03, z + h + .03), "PRim"); B("soil", (x - w / 2 + .07, d - l / 2 + .07, z + h), (x + w / 2 - .07, d + l / 2 - .07, z + h + .045), "PSoil")
    r = random.Random(int(x * 10)); m = max(3, int(max(w, l) / .42))
    for k in range(m):
        q = (k + .5) / m - .5; cx, cd = (x + q * (w - .3), d) if w > l else (x, d + q * (l - .3)); s = r.uniform(.24, .32) * (1 if low else 1.25)
        reg(S.finish(nm("Bush"), ico((cx + r.uniform(-.05, .05), -(cd + r.uniform(-.05, .05)), z + h + s * .55), s, r), C["green" if k % 2 else "green2"]))
        if k % 2 == 0: SP("accent" if k % 4 else "white", (cx, cd, z + h + s * 1.42), .055, seg=8)


def ico(c, s, r):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=s)
    for v in bm.verts: v.co *= r.uniform(.88, 1.14)
    bmesh.ops.translate(bm, vec=c, verts=bm.verts); return bm


def totem(x, d):
    z = SLAB; B("conc", (x - 1.35, d - .6, z - .04), (x + 1.35, d + .6, z + .45), "TFoot"); [B("steel", (x + s * .95 - .09, d - .10, z + .40), (x + s * .95 + .09, d + .10, z + 5.2), "TPost") for s in (-1, 1)]
    B("main", (x - 1.55, d - .28, z + 3.6), (x + 1.55, d + .28, z + 8.8), "TBody"); B("accent", (x - 1.62, d - .33, z + 3.45), (x + 1.62, d + .33, z + 3.72), "TBand"); B("accent", (x - 1.62, d - .33, z + 8.70), (x + 1.62, d + .33, z + 8.95), "TBand"); B("white", (x - 1.2, d - .24, z + 1.55), (x + 1.2, d + .24, z + 2.95), "TPlate")
    PR("white", star(1.5), .50, at(x, d, z + 10.35, FR), "TStar"); PR("neon", star(1.05), .58, at(x, d, z + 10.35, FR), "TStar2")
    for M, s in ((FR, -1), (BK, 1)):
        for j, w in enumerate(BR["totem"]): TX("sign", w, (.88, 1.35, 1.15)[j], at(x, d + s * .28, z + 7.85 - j * 1.32, M), .05)
        TX("accent", "OPEN", .62, at(x, d + s * .24, z + 2.42, M), .04); TX("main", "DRIVE  ONE  TODAY", .24, at(x, d + s * .24, z + 1.84, M), .03)


def pennants(d0, X):
    z = SLAB; cols = ("accent", "white", "blue")
    for x in X: Y("white", (x, d0 + .28, z + 3.2), .06, 6.5, seg=10); SP("accent", (x, d0 + .28, z + 6.5), .12, seg=10); Y("conc", (x, d0 + .28, z + .15), .20, .36, seg=14)
    runs = [((a, d0 + .28, z + 6.3), (b, d0 + .28, z + 6.3)) for a, b in zip(X, X[1:])]
    for q, (a, b) in enumerate(runs):
        a, b = Vector(a), Vector(b); L = (b - a).length; m = 14; P = [a + (b - a) * (k / m) - Vector((0, 0, 1)) * (4 * .035 * L * (k / m) * (1 - k / m)) for k in range(m + 1)]
        TU("dark", [tuple(p) for p in P], .008, 4); u = Vector((b.x - a.x, -(b.y - a.y))); ang = math.degrees(math.atan2(u.y, u.x)); f = int(L / .62)
        for k in range(1, f):
            t = k / f; p = a + (b - a) * t - Vector((0, 0, 1)) * (4 * .035 * L * t * (1 - t)); PR(cols[k % 3], [(-.17, .004), (0, -.46), (.17, .004)], .012, at(p.x, p.y, p.z, rot(ang, "Z") @ rot(90, "X")), "Pennant")


# ---- checks ------------------------------------------------------------------------------------------------------------------
def tri_arrays(objs):
    P, I = [], []
    for k, o in enumerate(objs):
        me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); P.append(v[t.reshape(-1, 3)]); I += [k] * (len(t) // 3)
    return np.concatenate(P), np.array(I)


def clip(A, B):
    """two 2D triangles -> their overlap polygon (Sutherland-Hodgman)"""
    if sum(p.x * q.y - q.x * p.y for p, q in zip(B, B[1:] + B[:1])) < 0: B = B[::-1]
    for p, q in zip(B, B[1:] + B[:1]):
        e = q - p; side = lambda v: e.x * (v.y - p.y) - e.y * (v.x - p.x); out = []
        for u, v in zip(A, A[1:] + A[:1]):
            su, sv = side(u), side(v)
            if su >= 0: out.append(u)
            if su * sv < 0: out.append(u + (v - u) * (su / (su - sv)))
        A = out
        if not A: break
    return A


def coplanar(objs, bvh, tol=.005):
    """shops.check_coplanar for thousands of pieces, only what can flicker: faces of two pieces looking the SAME way within tol of one
    plane, overlapping, with the overlap out in the open (not buried in a third piece)"""
    P, I = tri_arrays(objs); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(n, axis=1); ok = a > 2e-6; P, I, n = P[ok], I[ok], n[ok] / a[ok, None]
    d = (n * P[:, 0]).sum(1); key = np.round(n, 2) + 0.0; lo, hi = P.min(1), P.max(1); hits = {}; rays = [Vector(v).normalized() for v in ((.31, .52, .8), (-.6, .2, .5), (.1, -.7, .33), (.7, -.1, -.2), (-.2, -.3, .9))]
    def open_(p, n_):
        for r in rays:
            v = r if r.dot(n_) > .05 else r - 2 * r.dot(n_) * n_; o, dep = p, 0
            for _ in range(80):                                                            # out of more solids than into: p was inside one
                q = bvh.ray_cast(o, v)
                if q[0] is None: break
                dep += 1 if q[1].dot(v) > 0 else -1; o = q[0] + v * 2e-5
            if dep > 0: return False
        return True
    order = np.lexsort((d, key[:, 2], key[:, 1], key[:, 0])); _, st = np.unique(key[order], axis=0, return_index=True)
    for g in np.split(order, np.sort(st)[1:]):
        dg = d[g]; end = np.searchsorted(dg, dg + tol - 1e-6, "left")
        for i in range(len(g)):
            if end[i] <= i + 1: continue
            j = g[i + 1:end[i]]; t = g[i]; j = j[(I[j] != I[t]) & np.all(lo[j] < hi[t] + tol, 1) & np.all(hi[j] > lo[t] - tol, 1)]
            if not len(j): continue
            u = P[t, 1] - P[t, 0]; u = u / np.linalg.norm(u); w = np.cross(n[t], u); f = lambda T: [Vector((float(u @ p), float(w @ p))) for p in T]; A = f(P[t])
            for q in j:
                nm_ = (objs[I[t]].name, objs[I[q]].name)
                if nm_ in hits or not S._overlap2d(A, f(P[q])): continue
                K = clip(A, f(P[q])); 
                if not K: continue
                c = sum(K, Vector((0, 0))) / len(K); top = max(d[t], d[q]) + .003
                for k in [c] + [c.lerp(v, .8) for v in K]:
                    p = Vector(u * k.x + w * k.y + n[t] * top)
                    if open_(p, Vector(n[t])): hits[nm_] = tuple(round(v, 2) for v in (p.x, -p.y, p.z)); break
    return hits


def path_of(s):
    """rear-axle track of the way out of a bay: straight out, left along the lane, left down the west side, right through the lot's drive"""
    R = 7.0; ex, ed = SITE["exit"][0]; ln = SITE["lane_d"]; ex2 = SITE["exit"][1][0]; K = [(s["x"], s["d"] + (1.4 if s["yaw"] < 0 else -1.4)), (s["x"], ln), (ex, ln), (ex, ed), (ex2, ed)]; out = [np.array(K[0])]
    for a, b, c in zip(K, K[1:], K[2:]):
        a, b, c = map(np.array, (a, b, c)); u, v = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b); r = min(R, np.linalg.norm(b - a) * .9, np.linalg.norm(c - b) * .9); p, q = b - u * r, b + v * r; o = p + v * r
        out += [o + r * (-v * math.cos(t) + u * math.sin(t)) for t in np.linspace(0, math.pi / 2, 14)]
    out.append(np.array(K[-1])); D_ = [out[0]]
    for a, b in zip(out, out[1:]):
        m = max(1, int(np.linalg.norm(b - a) / .3)); D_ += [a + (b - a) * (i + 1) / m for i in range(m)]
    return np.array(D_)


US_SPOTS = dict(reception=(32, 9.9), behind_reception=(30.6, 12.9), lounge=(5.4, 11.4), coffee=(5.6, 15.4), sales_office=(6.2, 18.3), finance=(13.7, 18.3), manager=(20.6, 18.3), parts=(27.7, 18.4), behind_counter=(27.7, 21.0), stock=(15, 25.0), workshop=(47.5, 24.4), viewing=(42, 16.2), wheels=(58, 15.9), engine=(55.9, 11.9), desk1=(18.4, 11.2), back_gate=(42.3, 27.8))


def checks(objs, stalls):
    err = []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data)                                            # recalc_face_normals now and then turns a concave prism inside out
        c0 = bm.verts[:][0].co.copy(); vol = sum((f.verts[0].co - c0).dot((f.verts[k].co - c0).cross(f.verts[k + 1].co - c0)) for f in bm.faces if len(f.verts) < 5 for k in range(1, len(f.verts) - 1)) if all(len(f.verts) < 5 for f in bm.faces) else bm.calc_volume(signed=True)
        if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(o.data); print("REVERSED", o.name, vol, bm.calc_volume(signed=True)) if "--v" in ARGS else None
        if not all(e.is_contiguous for e in bm.edges): err.append(o.name + " winding")
        bm.free()
        try: S.check_closed(o)
        except AssertionError as e: err.append(str(e) + (" " + TXT.get(o.name, "")))
    assert not err, err[:20]; print("CLOSED", len(objs), "pieces, all volumes > 0")
    P, _ = tri_arrays(objs); bvh = BVHTree.FromPolygons([tuple(v) for v in P.reshape(-1, 3)], [(i, i + 1, i + 2) for i in range(0, len(P) * 3, 3)])
    bad = coplanar(objs, bvh); fam = {}
    for k, v in bad.items(): fam.setdefault(tuple(x.rsplit("_", 1)[0] for x in k), []).append((k, v))
    for k, v in fam.items(): print("COPLANAR", k, len(v), v[0])
    assert not bad, f"{len(bad)} coplanar pairs"
    # see-through: with every piece closed a ray meets a front face first; shoot at the walls and up at the roof
    nf = 0; rnd = random.Random(1)
    for k in range(6000):
        f = ("front", "back", "left", "right", "roof")[k % 5]; z = rnd.uniform(.3, H - .1); a = rnd.uniform(.05, (W if f in ("front", "back", "roof") else D) - .05)
        o, v = {"front": ((a, RAY0, z), (0, -1, 0)), "back": ((a, -D - 3, z), (0, 1, 0)), "left": ((-3, -a, z), (1, 0, 0)), "right": ((W + 3, -a, z), (-1, 0, 0)), "roof": ((a, -rnd.uniform(.5, D - .5), 14), (0, 0, -1))}[f]
        loc, n, _, dist = bvh.ray_cast(Vector(o), Vector(v)); assert loc is not None and n.dot(Vector(v)) < 1e-6, ("hole or back face", f, o, loc, n, dist)
        open_ = any(c[0] == f and c[1] < a < c[2] and c[3] < z < c[4] for c in CUTS)
        if f == "roof": assert loc.z > ROOF - .05, ("roof hole", o)
        elif not open_: assert dist < (RAY_FRONT if f == "front" else 3.4), ("wall hole", f, o, dist)
        nf += 1
    for k in range(4000):                                                                 # from inside: the ceiling closes every room
        o = Vector((rnd.uniform(1, W - 1), -rnd.uniform(1, D - 1), 3.4))
        if CEIL_SKIP and CEIL_SKIP(o.x, -o.y): continue
        loc, n, _, _ = bvh.ray_cast(o, Vector((rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), 1)).normalized()); assert loc is not None and loc.z < CEIL + .1, ("ceiling hole", o)
    print("SEE-THROUGH", nf + 4000, "rays, none through a wall, roof or ceiling, none on a back face")
    # walk: a 78 cm wide, 1.75 m person from the forecourt to every place
    g = .15; nx, nd = int((W + 6) / g), int((D + 10) / g); free = np.zeros((nx, nd), bool); rad = .36
    for i in range(nx):
        for j in range(nd):
            x, d = -3 + i * g, -6 + j * g; free[i, j] = all(bvh.find_nearest(Vector((x, -d, F + z)), rad)[0] is None for z in (.62, 1.05, 1.40))
    from collections import deque
    ij = lambda x, d: (round((x + 3) / g), round((d + 6) / g)); q = deque([ij(*WALK0)]); assert free[q[0]]; seen = np.zeros_like(free); seen[q[0]] = 1
    while q:
        i, j = q.popleft()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            u, v = i + a, j + b
            if 0 <= u < nx and 0 <= v < nd and free[u, v] and not seen[u, v]: seen[u, v] = 1; q.append((u, v))
    spots = {**(SPOTS or US_SPOTS), **{f"bay{s['id']}": (s["x"] - 2.6, s["d"] + 3.2) for s in SLOTS if "yaw" not in s or s.get("walk", 1)}}
    miss = [k for k, (x, d) in spots.items() if not seen[ij(x, d)[0] - 2:ij(x, d)[0] + 3, ij(x, d)[1] - 2:ij(x, d)[1] + 3].any()]; assert not miss, ("cannot walk to", miss); print("WALK reaches", len(spots), "places")
    # drive: the biggest car stands free in every bay and drives out to the street without touching our pieces
    ax = 1.4; low = 9e9; paths = {}
    obst = [T_ for T_ in props_boxes()]
    def clear(px, pd, ux, ud, lo, hi, hw, hh, extra=()):
        """smallest distance of the car's box surface (sampled) to anything of ours above the floor"""
        m = 9.0
        for s in np.linspace(-lo, hi, 9):
            for t in (-hw, -hw / 2, 0, hw / 2, hw):
                if abs(t) < hw and -lo < s < hi and abs(s) > .1: continue
                x, d = px + ux * s - ud * t, pd + ud * s + ux * t
                for z in (.50, .8, 1.3, hh): r = bvh.find_nearest(Vector((x, -d, F + z)), 1.0); m = min(m, r[3] if r[0] is not None else 1.0)
                for b in obst + list(extra):
                    e = math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - d, 0, d - b[3])); m = min(m, e)
        return m
    for s in SLOTS + OUTS:
        nose, tail, hw, hh = CAR_OUT if s in OUTS else CAR; g = 1 if s["yaw"] > 0 else -1
        side = [(o["x"] - hw, o["d"] - tail, o["x"] + hw, o["d"] + nose) for o in OUTS if o is not s] if s in OUTS else []                                    # the other outside cars, all as big as the biggest
        m0 = clear(s["x"], s["d"], 0, g, tail, nose, hw, hh, side); assert m0 > .45, ("bay", s["id"], "tight", m0)
        tr = path_of(s); m1 = 9
        for a, b in zip(tr[:-1:2], tr[1::2]):
            u = (b - a) / max(1e-9, np.linalg.norm(b - a)); m1 = min(m1, clear(a[0], a[1], u[0], u[1], tail - ax, nose + ax, hw, hh, side))
        assert m1 > .30, ("way out of bay", s["id"], m1); paths[s["id"]] = tr.round(3).tolist(); low = min(low, m1); print(f"BAY {s['id']}: {m0:.2f} m free round a {nose + tail:.2f} x {2 * hw:.2f} m car; way out {m1:.2f} m to anything")
    return bvh, paths


def geom(path): return json.load(open(os.path.join(HERE, "geom", ("PR_" if PRO in path else "") + path.rsplit("/", 1)[-1] + ".json")))
def props_boxes():
    out = []
    for p, x, d, z, yaw, s in PROPS:
        v = np.array(geom(p)["v"]) / 100 * s; c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); X, Y_ = x + c * v[:, 0] - q * v[:, 1], d + q * v[:, 0] + c * v[:, 1]; out.append((X.min(), Y_.min(), X.max(), Y_.max(), p, x, d, z + v[:, 2].min(), z + v[:, 2].max()))
    for k, x, d, z, yaw, *_ in LAMPS:
        if k != "LampWall": out.append((x - .9, d - .3, x + .9, d + .3, k, x, d, z, z + 3.8) if k == "LampFlood" else (x - .2, d - .2, x + .2, d + .2, k, x, d, z, z + 5))
    return out


def check_props(bvh):
    """every placed prop stands clear of the building's solids (2 cm in from its box, above its foot) and of the other props"""
    bx = props_boxes(); bad = []
    for i, a in enumerate(bx):
        for b in bx[i + 1:]:
            if a[0] < b[2] - .02 and b[0] < a[2] - .02 and a[1] < b[3] - .02 and b[1] < a[3] - .02 and a[7] < b[8] and b[7] < a[8]: bad.append(("props overlap", a[4:7], b[4:7]))
        p = next((q for q in PROPS if q[0] == a[4] and q[1:3] == [a[5], a[6]]), None)
        if not p: continue
        v = np.array(geom(p[0])["v"]) / 100; c, q = math.cos(math.radians(p[4])), math.sin(math.radians(p[4])); cx, cy = v[:, 0].mean(), v[:, 1].mean()
        for w in v[v[:, 2] > .08][::7]:
            x, y, z = p[1] + c * w[0] - q * w[1], p[2] + q * w[0] + c * w[1], p[3] + w[2]; o = Vector((p[1] + c * cx - q * cy, -(p[2] + q * cx + c * cy), z)); t = Vector((x, -y, z)); r = bvh.ray_cast(o, (t - o).normalized(), (t - o).length) if (t - o).length > .01 else (None,)
            if r[0] is not None: bad.append(("prop in a solid", p[0].rsplit("/", 1)[-1], p[1:3], [round(k, 2) for k in (x, y, z)])); break
    [print("PROP", b) for b in bad]; assert not bad, f"{len(bad)} prop clashes"; print("PROPS", len(PROPS), "clear")


def build():
    if STYLE: return STYLE.build()
    materials(); shell(); front(); cladding(); bays(); showroom(); rooms(); workshop(); return lot()


def join(name, objs):
    for o in objs:
        if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    old = S.HERE; S.HERE = OUT; p, tris, mats = S.export("x", objs); S.HERE = old; dst = os.path.join(OUT, name + ".fbx"); os.replace(p, dst); return tris, mats


def slot_boxes(objs):
    acc = {}
    for o in objs:
        v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3) * 100
        for p in o.data.polygons:
            s = acc.setdefault(o.data.materials[p.material_index].name, [[1e9] * 3, [-1e9] * 3]); q = v[list(p.vertices)]; s[0] = np.minimum(s[0], q.min(0)).tolist(); s[1] = np.maximum(s[1], q.max(0)).tolist()
    return acc


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); S.SOLIDS.clear(); S.MATS.clear(); S._selftest()
    if CFG.get("style"): import gallery; gallery.setup(sys.modules[__name__])
    stalls = build(); objs = list(S.SOLIDS); bvh, paths = checks(objs, stalls); check_props(bvh)
    foot = [[round(min(v.co.x for v in o.data.vertices), 3), round(-max(v.co.y for v in o.data.vertices), 3), round(max(v.co.x for v in o.data.vertices), 3), round(-min(v.co.y for v in o.data.vertices), 3)] for o in objs if GROUP[o.name] == "Lot" and max(v.co.z for v in o.data.vertices) > .2 and min(v.co.z for v in o.data.vertices) < 2.0]
    mj = {}
    for m in S.MATS.values():
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); k = lambda q: b.inputs[q].default_value; mj[m.name] = dict(c=list(k("Base Color"))[:3], r=k("Roughness"), m=k("Metallic"), a=k("Alpha"), e=k("Emission Strength") if not m.name.startswith("M_BT_Print") else 0.0)
    info = dict(id=CFG["id"], prints=PRINTS, mats=mj, props=PROPS, lamps=LAMPS, paths=paths, lot_footprints=foot, size=[W, D], floor=F, disc_top=F + .022, stalls=stalls, meshes={})
    if "--check" not in ARGS:
        for g in ("Building", "Interior", "Lot"):
            part = [o for o in objs if GROUP[o.name] == g]; tris, mats = join(f"SM_DLR_{CFG['id']}_{g}", part); lod = []
            for k, lim in enumerate(LODS[g], 1):                                         # farther versions: the same mesh without its small pieces
                q = [o for o in part if sorted(o.dimensions)[1] >= lim or (k == 1 and max(o.dimensions) > 6)]; lod.append(join(f"SM_DLR_{CFG['id']}_{g}_LOD{k}", q)[0])
            info["meshes"][f"SM_DLR_{CFG['id']}_{g}"] = dict(tris=tris, slots=mats, boxes=slot_boxes(part), pieces=len(part), lod_tris=lod); print("MESH", g, len(part), "pieces", tris, "tris", len(mats), "slots, farther versions", lod)
        json.dump(info, open(os.path.join(OUT, "dealer.json"), "w"))
        import dealer_shots; dealer_shots.run(sys.modules[__name__], next((ARGS[i + 1].split(",") for i, a in enumerate(ARGS) if a == "--shots"), None))
    print("DEALER ok", len(objs), "pieces")


if __name__ == "__main__":
    sys.path.insert(0, HERE); main()
