"""shop_rest.py (27 Dec 2026): the three restaurant buildings (SM_RS_Wok, SM_RS_Pizza, SM_RS_Burger), one generator, dc_work/shops/shops.py's kit and checks.
    "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b -P dc_work/restaurants/shop_rest.py [-- --norender]
-> shop/SM_RS_*.fbx, shop/shop.json (slots, boxes), shop/ren/*.png, mt_loader/plugins/rest_places.inc (props, queue, sites from sites.json)
Metres, front +X, origin at the back wall's foot = floor level; Unreal's y is the negative of Blender's.
Vanilla kitchen furniture is not in the mesh: PROPS lists it (Unreal frame, cm) and the plugin places it."""
import bpy, bmesh, os, sys, json, math
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = HERE + "/shop"
sys.path.insert(0, ROOT + "/dc_work/shops")
import shops as S
from shops import mat, box, cyl, torus, tube, text, boolean, rot, T
X1, Y, WT, H, HP = 11.2, 6.0, .24, 3.9, 4.8
DOOR = (.1, 2.3, 2.75); WIN = ((-5.1, -2.9), (-2.7, -.5), (3.0, 5.2)); WZ = (.7, 2.75); CX = (5.3, 6.0); CY1 = 3.8      # counter: front .. back, its open end
FACE = rot(90, "Z") @ rot(90, "X")
SH, AV = "/Game/Models/PolygonShops/Meshes/Props/SM_Prop_", "/Game/AssetsvilleTown/Meshes/InteriorProps/"
# vanilla prop, blender x, y, z, yaw offset; Synty's front is local +Y -> Unreal yaw -90 looks at the counter. (half sizes: only for the look render)
COMMON = [(SH + "Market_Drinks_Fridge_01", .80, -5.2, 0, 0, (.48, .53, 1.14)), (SH + "Kitchen_Sink_01", .80, -3.25, 0, 0, (1.34, .5, .87)), (AV + "Other/SM_cashRegister", 5.65, 1.2, 1.09, 180, (.25, .31, .16)), (SH + "Kitchen_Prep_Table_02", 3.0, 5.2, 0, 180, (.55, .52, .53))]
KIND = {
    "Wok": dict(sign="GOLDEN WOK", wall=(.55, .10, .09), trim=(.93, .70, .20), dark=(.12, .10, .10), menu=[("Beef noodles", 700), ("Shrimp noodles", 780), ("Garden noodles", 600)], roof="/Game/Models/PolygonCity/Meshes/Props/SM_Prop_LargeSign_Noodles_01",
        props=[(SH + "Kitchen_Prep_Table_01", .82, -.75, 0, 0, (.87, .52, .53)), (SH + "Kitchen_Extractor_01", .26, 1.35, 2.15, 0, (.79, .56, .34)), (SH + "Kitchen_Extractor_01", .26, 2.95, 2.15, 0, (.79, .56, .34)), (SH + "Kitchen_Prep_Table_03", .82, 4.75, 0, 0, (.87, .52, .53))]),
    "Pizza": dict(sign="PALAZU PIZZA", wall=(.18, .38, .24), trim=(.90, .86, .74), dark=(.11, .13, .11), menu=[("Pepperoni", 650), ("Mushroom, olive", 620), ("Deep pan", 720)], roof="/Game/Models/PolygonCity/Meshes/Props/SM_Prop_LargeSign_Pizza_01",
        props=[(SH + "Kitchen_Prep_Table_01", .82, -.75, 0, 0, (.87, .52, .53)), (SH + "Kitchen_Prep_Table_04", .82, 1.15, 0, 0, (.87, .52, .53)), (SH + "Kitchen_Pizza_Oven_02", 1.15, 3.5, 0, 0, (1.19, .83, 1.0))]),
    "Burger": dict(sign="PALAZU BURGER", wall=(.86, .42, .10), trim=(.96, .90, .78), dark=(.16, .12, .10), menu=[("Classic, fries", 560), ("Double", 680), ("Garden, fries", 600)], roof="/Game/Models/PolygonCity/Meshes/Props/SM_Prop_LargeSign_Burger_01",
        props=[(SH + "Kitchen_Prep_Table_01", .82, -.85, 0, 0, (.87, .52, .53)), (SH + "Kitchen_Grill_01_Preset", .85, .95, 0, 0, (.8, .55, .55)), (SH + "Kitchen_Extractor_01", .26, .95, 2.15, 0, (.79, .56, .34)), (SH + "Kitchen_Deep_Fryer_01", .82, 3.1, 0, 0, (1.11, .52, 1.13)), (SH + "Kitchen_Prep_Table_03", .82, 5.05, 0, 0, (.87, .52, .53))])}
# where people stand (blender x, y): the queue from the counter out of the door, then the ones who wait for their food
QUEUE = [(6.75, 1.2)] + [(6.75 + 1.05 * i, 1.2) for i in range(1, 7)]; WAIT = [(6.9, -.6), (6.9, -1.9), (6.9, -3.2), (8.4, -1.2), (8.4, -2.6), (8.4, -4.0), (9.8, -3.0)]


def lathe(name, m, prof, M, seg=28):
    """profile [(r, z)] from a pole to a pole -> one closed solid"""
    bm = bmesh.new(); rings = [[bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)] for r, z in prof]
    for A, B in zip(rings, rings[1:]):
        for k in range(seg):
            k1 = (k + 1) % seg
            if len(A) == 1: bm.faces.new((A[0], B[k1], B[k]))
            elif len(B) == 1: bm.faces.new((A[k], A[k1], B[0]))
            else: bm.faces.new((A[k], A[k1], B[k1], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return S.finish(name, bm, m, True)


def nbox(name, c, x, y, z, s=1.0):                                         # a paper noodle box: wider at the top, a wire handle
    bm = bmesh.new(); a, b, h = .052 * s, .068 * s, .125 * s; lo = [bm.verts.new((x + i * a, y + j * a, z)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; hi = [bm.verts.new((x + i * b, y + j * b, z + h)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(lo[::-1]); bm.faces.new(hi); [bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i])) for i in range(4)]; S.finish(name, bm, c["paper"], True)
    cyl(name + "S", c["red"], (x + .0615 * s, y, z + .065 * s), .026 * s, .012, axis="X", seg=14); tube(name + "H", c["steel"], [(x, y - b * .9, z + h * .93), (x, y - b * .7, z + h + .05 * s), (x, y + b * .7, z + h + .05 * s), (x, y + b * .9, z + h * .93)], .0025, seg=5)


def build(kind):
    K = KIND[kind]
    c = dict(wall=mat("Wall" + kind, K["wall"], .8), inside=mat("InsideCream", (.88, .84, .74), .85), trim=mat("Trim" + kind, K["trim"], .5), dark=mat("Dark" + kind, K["dark"], .6), conc=mat("Concrete", (.55, .54, .51), .88),
             floor=mat("FloorTile", (.62, .58, .52), .45), line=mat("TileLine", (.40, .37, .33), .8), steel=mat("SteelGrey", (.60, .62, .64), .35, .6), iron=mat("WokIron", (.09, .09, .10), .4, .5), wood=mat("Wood", (.50, .33, .18), .7), white=mat("White", (.94, .94, .92), .5),
             glass=mat("Glass", (.62, .80, .86), .05, 0, alpha=.18), glow=mat("SignGlow", (1.0, .93, .78), .4, emit=0.6), lamp=mat("LampWarm", (1.0, .88, .66), .3, emit=1.0), red=mat("Red", (.80, .12, .08), .5), paper=mat("Paper", (.95, .93, .87), .8), noodle=mat("NoodleRaw", (.93, .82, .50), .7), board=mat("Board", (.07, .08, .09), .7))
    S.human_scale_ok(("door", DOOR[1] - DOOR[0], DOOR[2]))
    shell = box("Shell", c["wall"], (0, -Y, -.15), (X1, Y, HP)); IN = Vector((WT, -Y + WT, 0)), Vector((X1 - WT, Y - WT, H))
    boolean(shell, [box("c_room", c["wall"], IN[0], IN[1], export=False), box("c_top", c["wall"], (WT, -Y + WT, H + .3), (X1 - WT, Y - WT, HP + .2), export=False), box("c_door", c["wall"], (X1 - .4, DOOR[0], 0), (X1 + .1, DOOR[1], DOOR[2]), export=False)]
            + [box(f"c_w{k}", c["wall"], (X1 - .4, a, WZ[0]), (X1 + .1, b, WZ[1]), export=False) for k, (a, b) in enumerate(WIN)])
    S.paint_inside(shell, *IN, c["inside"])
    S.prism("Base", c["conc"], [(-.35, -1.2), (-.35, -.02), (X1 + 1.2, -.02), (X1 + 2.4, -.12), (X1 + 2.4, -1.2)], 2 * Y + .7, rot(90, "X"))
    box("Floor", c["floor"], (IN[0].x + .01, IN[0].y + .01, -.05), (IN[1].x - .01, IN[1].y - .01, .012))
    for i in range(1, 11): box(f"FL{i}", c["line"], (i * 1.0 - .008 + .24, IN[0].y + .02, -.03), (i * 1.0 + .008 + .24, IN[1].y - .02, .0175))
    for n, lo, hi in (("a", (-.06, -Y - .06), (WT + .06, Y + .06)), ("b", (X1 - WT - .06, -Y - .06), (X1 + .06, Y + .06)), ("c", (WT + .05, -Y - .048), (X1 - WT - .05, -Y + WT + .06)), ("d", (WT + .05, Y - WT - .06), (X1 - WT - .05, Y + .048))):
        box("Cap" + n, c["trim"], (*lo, HP - .05 - (.012 if n in "cd" else 0)), (*hi, HP + .10 + (.012 if n in "cd" else 0)))
    box("Kick0", c["dark"], (X1 - .02, -Y - .03, -.12), (X1 + .035, DOOR[0] - .16, .42)); box("Kick1", c["dark"], (X1 - .02, DOOR[1] + .16, -.12), (X1 + .035, Y + .03, .42))
    for k, (a, b) in enumerate(WIN):
        box(f"WGl{k}", c["glass"], (X1 - .13, a - .03, WZ[0] - .03), (X1 - .11, b + .03, WZ[1] + .03))
        for j in range(3): y = a + (b - a) * j / 2; box(f"WMul{k}{j}", c["dark"], (X1 - .17, y - .04, WZ[0] - .06), (X1 + .03, y + .04, WZ[1] + .06))
        for z in WZ: box(f"WRail{k}{z}", c["dark"], (X1 - .18, a - .055, z - .05), (X1 + .045, b + .055, z + .05))
    for s in DOOR[:2]: box(f"DPost{s}", c["trim"], (X1 - .28, s - .14 if s < 1 else s - .03, -.03), (X1 + .10, s + .03 if s < 1 else s + .14, DOOR[2] - .01))
    box("DHead", c["trim"], (X1 - .29, DOOR[0] - .16, DOOR[2] - .03), (X1 + .11, DOOR[1] + .16, DOOR[2] + .14)); box("DSill", c["steel"], (X1 - WT - .03, DOOR[0] - .02, -.06), (X1 + .13, DOOR[1] + .02, .024))
    # a striped awning over the windows, the sign over it
    for i in range(24):
        y = -5.9 + i * .4875; o = box(f"Awn{i}", c["trim" if i % 2 else "wall"], (0, y + .003, -.03 - .004 * (i % 2)), (1.55, y + .4845, .03 + .004 * (i % 2))); o.data.transform(T(X1 - .03, 0, 3.32) @ rot(14, "Y"))
    box("AwnBar", c["dark"], (X1 + 1.42, -5.95, 2.90), (X1 + 1.49, 5.86, 2.97)); [tube(f"AwnT{y}", c["dark"], [(X1 - .02, y, 2.93), (X1 + 1.45, y, 2.935)], .02, seg=6) for y in (-5.8, -.2, 5.7)]
    box("Sign", c["dark"], (X1 - .02, -4.9, 3.62), (X1 + .14, 4.9, 4.62)); box("SignLine", c["trim"], (X1 - .01, -4.9, 3.53), (X1 + .17, 4.9, 3.60)); text("SignText", c["glow"], K["sign"], .92, T(X1 + .14, 0, 4.11) @ FACE, depth=.05)
    # counter with a wooden top, menu boards hanging over it
    box("Counter", c["wall"], (CX[0] + .06, -Y + WT - .02, -.03), (CX[1] - .08, CY1, 1.03)); box("CounterTop", c["wood"], (CX[0], -Y + WT - .03, 1.02), (CX[1], CY1 + .08, 1.09)); box("CounterStripe", c["trim"], (CX[1] - .10, -Y + WT - .01, .50), (CX[1] - .055, CY1 - .02, .64))
    for i, (n, p) in enumerate(K["menu"]):
        y = -3.7 + i * 3.35; box(f"Menu{i}", c["board"], (5.60, y - 1.5, 2.62), (5.68, y + 1.5, 3.42)); text(f"MenuT{i}", c["glow"], n, .30, T(5.68, y, 3.18) @ FACE, depth=.016); text(f"MenuP{i}", c["trim"], str(p), .27, T(5.68, y, 2.84) @ FACE, depth=.016)
        for d in (-1.2, 1.2): cyl(f"MenuR{i}{d}", c["steel"], (5.64, y + d, 3.67), .012, .54, seg=6)
    # tiled splash wall, ceiling lights
    box("Splash", c["white"], (WT - .02, -Y + WT + .02, 1.0), (WT + .02, Y - WT - .02, 2.1))
    for k, x in enumerate((2.6, 7.2, 9.6)):
        for y in (-3.6, 0, 3.6): box(f"Tube{k}{y}", c["lamp"], (x - .07, y - .8, H - .10), (x + .07, y + .8, H - .05)); box(f"TubeB{k}{y}", c["white"], (x - .12, y - .85, H - .06), (x + .12, y + .85, H + .01))
    # two tables for those who wait
    for i, (x, y) in enumerate(((9.9, -4.9), (9.9, 4.6))):
        cyl(f"Tb{i}", c["wood"], (x, y, .76), .42, .05, seg=24); cyl(f"TbL{i}", c["dark"], (x, y, .36), .04, .78, seg=10); cyl(f"TbF{i}", c["dark"], (x, y, .02), .26, .06, seg=20)
        for j, (dx, dy) in enumerate(((-.75, 0), (.0, .75) if y < 0 else (0, -.75))): cyl(f"St{i}{j}", c["trim"], (x + dx, y + dy, .47), .19, .06, seg=18); cyl(f"StL{i}{j}", c["dark"], (x + dx, y + dy, .215), .03, .49, seg=8); cyl(f"StF{i}{j}", c["dark"], (x + dx, y + dy, .016), .16, .045, seg=16)
    if kind == "Wok":
        # the range: noodle pot with its basket, and the wok
        rx0, rx1, ry0, ry1, rz = .30, 1.30, .45, 3.75, .94; box("Range", c["steel"], (rx0, ry0, .10), (rx1, ry1, rz)); box("RangeFoot", c["iron"], (rx0 + .04, ry0 + .04, -.03), (rx1 - .08, ry1 - .04, .11)); box("RangeBack", c["steel"], (rx0 - .02, ry0 + .01, rz - .02), (rx0 + .06, ry1 - .01, rz + .32))
        for i in range(4): cyl(f"Knob{i}", c["iron"], (rx1 + .015, ry0 + .5 + i * .78, .80), .035, .05, axis="X", seg=14)
        for n, y in (("P", 1.35), ("W", 2.95)):
            cyl("Burn" + n, c["iron"], (.82, y, rz + .012), .30, .05, seg=24)
            for k in range(4): a = k * math.pi / 2 + .4; o = box(f"Grate{n}{k}", c["iron"], (.20, -.018, 0), (.40, .018, .075)); o.data.transform(T(.82, y, rz + .01) @ Matrix.Rotation(a, 4, "Z"))
        zt = rz + .077
        lathe("Pot", c["steel"], [(0, 0), (.27, 0), (.275, .02), (.275, .34), (.29, .345), (.29, .36), (.262, .36), (.262, .025), (0, .025)], T(.82, 1.35, zt)); cyl("PotWater", mat("Water", (.55, .72, .76), .1), (.82, 1.35, zt + .246), .2685, .02, seg=28)
        for s in (-1, 1): torus(f"PotEar{s}", c["steel"], (.82, 1.35 + s * .30, zt + .27), .05, .010, axis="Z", seg=14, rseg=6)
        lathe("Basket", c["steel"], [(0, 0), (.085, .005), (.10, .05), (.105, .17), (.112, .17), (.107, .045), (.09, -.006), (0, -.012)], T(.90, 1.45, zt + .235)); tube("BasketRod", c["steel"], [(.99, 1.50, zt + .40), (1.16, 1.60, zt + .47), (1.42, 1.72, zt + .52)], .008); cyl("BasketGrip", c["wood"], (0, 0, 0), .017, .16, axis="X", seg=10, M=T(1.47, 1.745, zt + .53) @ rot(25, "Z") @ rot(-9, "Y"))
        lathe("Wok", c["iron"], [(0, 0), (.10, .004), (.20, .045), (.29, .125), (.345, .205), (.352, .20), (.30, .112), (.21, .032), (.105, -.010), (0, -.014)][::1], T(.82, 2.95, zt + .016)); tube("WokRod", c["iron"], [(1.13, 3.02, zt + .19), (1.30, 3.05, zt + .27)], .014); cyl("WokGrip", c["wood"], (0, 0, 0), .020, .22, axis="X", seg=10, M=T(1.38, 3.065, zt + .305) @ rot(10, "Z") @ rot(-24, "Y"))
        for i in range(5):                                                 # raw noodles in nests, paper boxes
            for r in (.075, .055, .034): torus(f"Nest{i}{r}", c["noodle"], (.62 + (i % 2) * .24, -1.25 + i * .19, 1.075 + (.075 - r) * .5), r, .012, seg={.075: 17, .055: 14, .034: 11}[r], rseg={.075: 6, .055: 5, .034: 7}[r])
        for i in range(9): nbox(f"NB{i}", c, .60 + i % 3 * .19, 4.35 + i // 3 * .20, 1.0565)
        for i in range(3): nbox(f"NC{i}", c, 5.62, -.9 + i * .24, 1.081)
        o = tube("Ladle", c["steel"], [(.29, 4.1, 1.95), (.30, 4.1, 1.62), (.33, 4.1, 1.55)], .008); lathe("LadleCup", c["steel"], [(0, 0), (.04, .01), (.055, .045), (.06, .045), (.045, .004), (0, -.008)], T(.38, 4.1, 1.515))
    if kind == "Pizza":
        for i, y in enumerate((1.70, 2.08)): cyl(f"PeelR{i}", c["wood"], (.30, y, 1.75), .014, 1.0, seg=8); box(f"Peel{i}", c["wood" if i else "steel"], (.29, y - .16, 1.0 - .02 * i), (.305, y + .16, 1.36)) if i else box(f"Peel{i}", c["steel"], (.294, y - .11, 1.02), (.306, y + .11, 1.30))
        for i in range(5): cyl(f"Dough{i}", c["noodle"], (.55 + (i % 2) * .26, -1.25 + i * .2, 1.085), .085, .06, seg=18, r2=.05)
        for i in range(8): box(f"PBox{i}", c["paper"], (5.42, -2.0 + (i % 2) * .008, 1.081 + i * .048), (5.88, -1.54 + (i % 2) * .008, 1.081 + i * .048 + .040))
        cyl("Pin", c["wood"], (.95, 1.1, 1.115), .035, .36, axis="Y", seg=14); [cyl(f"PinG{s}", c["wood"], (.95, 1.1 + s * .23, 1.115), .014, .12, axis="Y", seg=10) for s in (-1, 1)]
    if kind == "Burger":
        box("SpatB", c["steel"], (.60, -1.18, 1.060), (.70, -1.06, 1.068)); tube("SpatR", c["steel"], [(.69, -1.12, 1.069), (.78, -1.12, 1.10), (.98, -1.12, 1.12)], .006)
        for i in range(6): lathe(f"BunT{i}", mat("Bun", (.80, .52, .24), .7), [(0, 0), (.055, 0), (.06, .015), (.045, .042), (0, .055)], T(.55 + i % 3 * .15, -.55 + i // 3 * .16, 1.0585), seg=16)
        for i in range(4): box(f"BBox{i}", c["paper"], (5.50 + (i % 2) * .005, -1.1, 1.081 + i * .077), (5.70 + (i % 2) * .005, -.9, 1.081 + i * .077 + .07))
    return c, IN


SITES = json.load(open(HERE + "/sites.json")) if os.path.exists(HERE + "/sites.json") else []
rep = {}; inc = ["// GENERATED by dc_work/restaurants/shop_rest.py -- edit that, not this", "#pragma once", "struct RProp { const wchar_t* path; double x, y, z, yaw; };", "struct RPlace { int kit; const wchar_t* mesh; double x, y, z, yaw; };"]
for kind in KIND:
    bpy.ops.wm.read_factory_settings(use_empty=True); S.SOLIDS.clear(); S.MATS.clear(); sc, cam = S.scene_base(); c, IN = build(kind)
    for o in S.SOLIDS: S.check_closed(o)
    hits = sorted(set(S.check_coplanar(S.SOLIDS))); [print("COPLANAR", kind, h) for h in hits]; assert not hits, len(hits)
    acc = {}
    for o in S.SOLIDS:
        for p in o.data.polygons:
            s = acc.setdefault(o.data.materials[p.material_index].name, [[1e9] * 3, [-1e9] * 3])
            for i in p.vertices:
                v = o.matrix_world @ o.data.vertices[i].co
                for a in range(3): s[0][a] = min(s[0][a], v[a] * 100); s[1][a] = max(s[1][a], v[a] * 100)
    path, tris, mats = S.export("x", S.SOLIDS); os.replace(path, f"{OUT}/SM_RS_{kind}.fbx"); mj = {}
    for m in S.MATS.values():
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); g = lambda k: b.inputs[k].default_value
        mj[m.name] = dict(c=list(g("Base Color"))[:3], r=g("Roughness"), m=g("Metallic"), a=g("Alpha"), e=g("Emission Strength") if m.name.split("_")[-1] in ("SignGlow", "LampWarm") else 0.0)
    rep["SM_RS_" + kind] = dict(mats={k: mj[k] for k in mats}, boxes=acc, tris=tris); print("REST", kind, len(S.SOLIDS), "pieces", tris, "tris", len(mats), "slots")
    P = COMMON + KIND[kind]["props"]; u = [f'{{L"{p}.{p.split("/")[-1]}", {x * 100:.0f}, {-y * 100:.0f}, {z * 100 + 1.4 * (z == 0):.1f}, {-90 + a}}}' for p, x, y, z, a, _ in P] + [f'{{L"{KIND[kind]["roof"]}.{KIND[kind]["roof"].split("/")[-1]}", 1000, 330, {H * 100 + 30:.0f}, -90}}']
    inc.append(f"static const RProp kProps{kind}[] = {{" + ", ".join(u) + "};")
    if not S.RENDER: continue
    for i, (p, x, y, z, a, h) in enumerate(P): S.box(f"V{i}", mat("Vanilla", (.6, .62, .65), .6), (x - h[1] if "Extractor" not in p else x, y - h[0], z + .015), (x + h[1] if "Extractor" not in p else x + 1.1, y + h[0], z + 2 * h[2]), export=False)
    S.interior_lights(*IN, 120); [bpy.data.objects.remove(bpy.data.objects[n]) for n in ("Quay", "QuayEdge", "Sea", "Bollard0", "Bollard1")]
    S.box("Ground", mat("GroundR", (.36, .42, .28), .95), (-20, -40, -.6), (60, 60, -.13), export=False); [S.silhouette((x, y, 0), 180) for x, y in (QUEUE[0], WAIT[1])]
    for n, a, b, l, e in (("street", (X1 + 12, -9, 3.0), (7, 0, 2.6), 26, 0), ("hall", (X1 - .5, -5.2, 2.2), (2, 2.4, 1.3), 17, -.6), ("kitchen", (5.0, -5.2, 2.0), (.5, 2.6, 1.0), 18, -.6)): S.shoot(sc, cam, f"{HERE}/ren/{kind}_{n}.png", a, b, l, e)
json.dump(rep, open(OUT + "/shop.json", "w"), indent=1)
pts = lambda L: ", ".join(f"{{{x * 100:.0f}, {-y * 100:.0f}}}" for x, y in L)
inc += [f"static const double kQueue[][2] = {{{pts(QUEUE)}}}, kWait[][2] = {{{pts(WAIT)}}};", f"static const double kCook[4] = {{100, {-CY1 * 100 - 200:.0f}, {CX[0] * 100:.0f}, {(Y - WT) * 100:.0f}}};   // behind the counter: x0, y0, x1, y1",
        "static const double kLamps[][4] = {{290, -290, 370, 1}, {290, 290, 370, 1}, {830, -290, 370, 1}, {830, 290, 370, 1}, {560, 0, 190, 0}};   // x, y, z, a ceiling spot (1) or the fill (0)",
        "static const RPlace kPlaces[] = {" + ", ".join(f'{{{s["kit"]}, L"/Game/DC/Restaurants/SM_RS_{n}.SM_RS_{n}", {s["x"]:.0f}, {s["y"]:.0f}, {s["z"]:.1f}, {s["yaw"]:.2f}}}' for s in SITES for n in [list(KIND)[s["kit"]]]) + "};"]
if SITES: open(ROOT + "/mt_loader/plugins/rest_places.inc", "w").write("\n".join(inc) + "\n")
