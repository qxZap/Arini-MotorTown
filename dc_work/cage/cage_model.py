"""Rescue / personnel cage for Motor Town (25 Dec 2026, round 2: roomier), Blender 4.5, metres, +X = door side, Z up.

    blender -b -P dc_work/cage/cage_model.py -- [--render] [--fbx]

Sized from the game character's capsule (r 39 cm, half height 86 cm): 4 seated + 4 standing at once, with a free aisle
from the door to the back wall (asserted). Every part is a closed solid (asserted), no two axis-aligned box faces share a
plane where they overlap (asserted). The lifting ring is placed over the computed centre of mass. Origin = the middle of
the skids' underside, where the vehicle rests.
Writes dc_work/cage/fbx/SM_RescueCage.fbx (body + UCX), SM_RescueCage_DoorL/R.fbx (pivot on each hinge, own UCX), and
C:/Users/Milea/Downloads/BT_cage_*.png. Design: dc_work/cage/CAGE_DESIGN.md.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DL = "C:/Users/Milea/Downloads"

CAP_R, CAP_HH = 0.39, 0.86   # the game character's capsule
HX, HY = 1.60, 1.44          # wall centre lines (outer about 3.3 x 3.0 m)
WALL_IN = 0.06               # wall centre line -> inner face (rails, bars)
AISLE = 0.48                 # free aisle half width (door to back wall)
SEAT_ZONE = 0.75             # seat pan + knees/feet, from the inner wall face
DOOR = 0.65                  # door opening half width (1.3 m; was 0.9)
TOP = 2.34
DECK = 0.225
SKID_Y = 1.25
RING_UP = 2.00               # lifting ring centre above the top rail (slings about 36 deg)

MATS = {  # name: base colour (sRGB-ish), roughness, metallic -- plain game-style paint
    "Frame": ((0.85, 0.30, 0.04), 0.55, 0.0),   # rescue orange
    "Bars": ((0.62, 0.64, 0.66), 0.45, 0.35),   # galvanised mesh bars
    "Floor": ((0.20, 0.21, 0.22), 0.80, 0.0),
    "Safety": ((0.95, 0.75, 0.05), 0.55, 0.0),  # yellow: kick rail, tread nosing, ring
    "Seat": ((0.10, 0.13, 0.18), 0.70, 0.0),
    "Rubber": ((0.03, 0.03, 0.03), 0.90, 0.0),
    "Rigging": ((0.45, 0.46, 0.48), 0.40, 0.6),
    "Lens": ((0.9, 0.08, 0.05), 0.20, 0.0),
    "Plate": ((0.92, 0.92, 0.90), 0.60, 0.0),
}

BOXES = []   # (name, lo, hi) of every axis-aligned box, for the coplanar check
PARTS = {"body": [], "doorL": [], "doorR": []}


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c, r, me = MATS[name]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = me
    return m


def obj(name, bm, m, part="body", check=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if m:
        o.data.materials.append(mat(m))
        # vertex colour = the part's paint, LINEAR (the FBX value reaches UE's VertexColor node raw; M_Cage_VC)
        ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        c = (*MATS[m][0], 1.0)
        for d in ca.data:
            d.color = c
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
    if part:
        PARTS[part].append(o)
    if check:
        closed(o)
    return o


def closed(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bad = [e for e in bm.edges if not e.is_manifold]
    bm.free()
    assert not bad, f"{o.name}: {len(bad)} open/non-manifold edges"


def box(name, lo, hi, m, part="body", track=True):
    lo, hi = Vector(lo), Vector(hi)
    assert all(hi[i] > lo[i] for i in range(3)), name
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo.x + hi.x) / 2 + v.co.x * (hi.x - lo.x), (lo.y + hi.y) / 2 + v.co.y * (hi.y - lo.y),
                       (lo.z + hi.z) / 2 + v.co.z * (hi.z - lo.z)))
    if track:
        BOXES.append((name, tuple(lo), tuple(hi)))
    return obj(name, bm, m, part)


def rod(name, a, b, r, m, part="body", seg=12):
    a, b = Vector(a), Vector(b)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return obj(name, bm, m, part)


def ring(name, c, R, r, axis, m, part="body"):
    bm = bmesh.new()
    n, k = 32, 10
    grid = []
    for i in range(n):
        u = 2 * math.pi * i / n
        row = []
        for j in range(k):
            w = 2 * math.pi * j / k
            p = Vector(((R + r * math.cos(w)) * math.cos(u), (R + r * math.cos(w)) * math.sin(u), r * math.sin(w)))
            row.append(bm.verts.new(p))
        grid.append(row)
    for i in range(n):
        for j in range(k):
            bm.faces.new((grid[i][j], grid[(i + 1) % n][j], grid[(i + 1) % n][(j + 1) % k], grid[i][(j + 1) % k]))
    rot = {"x": Matrix.Rotation(math.pi / 2, 4, "Y"), "y": Matrix.Rotation(math.pi / 2, 4, "X"), "z": Matrix()}[axis]
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, m, part)




YIN = HY - WALL_IN                      # inner wall faces
XIN = HX - WALL_IN
SEAT_X = (-HX + 0.40, -HX + 1.00)       # two seats per side wall, back half
STAND_X = (XIN - 0.06 - CAP_R, XIN - 0.06 - CAP_R - 0.90)
STAND_Y = YIN - 0.06 - CAP_R
DENSITY = {"Frame": 1500, "Safety": 1500, "Bars": 3000, "Rigging": 7850, "Floor": 630, "Rubber": 1100,
           "Seat": 250, "Lens": 1200, "Plate": 540}   # kg/m^3 = steel 7850 x fill: 80 mm box tube 4 mm wall,
                                                       # 24 mm bar tube 2.5 mm wall, 8 % steel grating deck


def occupants():
    """(kind, x, y) of the 8 people: 4 seated (footprint = seat zone rect), 4 standing (capsule circle)."""
    seated = [("sit", x, sy * (YIN - SEAT_ZONE / 2)) for sy in (-1, 1) for x in SEAT_X]
    stand = [("stand", x, sy * STAND_Y) for sy in (-1, 1) for x in STAND_X]
    return seated + stand


def occupancy_check():
    occ = occupants()
    rects = [(x - 0.30, x + 0.30, *sorted((y - SEAT_ZONE / 2, y + SEAT_ZONE / 2))) for k, x, y in occ if k == "sit"]
    circ = [(x, y) for k, x, y in occ if k == "stand"]
    assert 2 * AISLE >= 2 * CAP_R + 0.15, "aisle too narrow for the capsule"
    assert 2 * DOOR >= 2 * AISLE + 0.2, "door narrower than the aisle"
    assert all(min(abs(r[2]), abs(r[3])) >= AISLE for r in rects), "seat zone in the aisle"
    for x, y in circ:
        assert abs(y) + CAP_R <= YIN - 0.05 and x + CAP_R <= XIN - 0.05, "standing spot in a wall"
        assert abs(y) - CAP_R >= AISLE, "standing spot in the aisle"
        assert abs(y) - CAP_R - AISLE <= 0.10, "standing spot not reachable from the aisle"
        for x0, x1, y0, y1 in rects:
            dx, dy = max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)
            assert math.hypot(dx, dy) >= CAP_R + 0.05, "standing spot overlaps a seated person"
    for i, a in enumerate(circ):
        for b in circ[i + 1:]:
            assert math.dist(a, b) >= 2 * CAP_R + 0.05, "standing spots overlap"
    assert 2.2725 - DECK >= 2 * CAP_HH + 0.15, "headroom"
    assert 2.255 - DECK >= 2 * CAP_HH + 0.15, "door headroom"
    print(f"occupancy: 4 seated + 4 standing, aisle {2 * AISLE:.2f} m, door {2 * DOOR:.2f} m, "
          f"headroom {2.2725 - DECK:.2f} m (capsule {2 * CAP_HH:.2f})")


def build_body():
    for s in (-1, 1):
        box(f"Skid{s}", (-HX - 0.12, s * SKID_Y - 0.05, 0.0), (HX + 0.12, s * SKID_Y + 0.05, 0.12), "Rubber")
        for e in (-1, 1):
            rod(f"SkidNose{s}{e}", (e * (HX + 0.07), s * SKID_Y, 0.06), (e * (HX + 0.18), s * SKID_Y, 0.17), 0.045, "Rubber")
    for i, x in enumerate((-(HX - 0.06), -0.55, 0.55, HX - 0.06)):
        box(f"Cross{i}", (x - 0.04, -(HY - 0.025), 0.11), (x + 0.04, HY - 0.025, 0.19), "Frame")
    box("Deck", (-HX - 0.005, -HY - 0.005, 0.185), (HX + 0.005, HY + 0.005, DECK), "Floor")
    x, i = -HX + 0.12, 0
    while x < HX - 0.20:
        box(f"Tread{i}", (x - 0.015, -(HY - 0.22), 0.22), (x + 0.015, HY - 0.22, 0.232), "Floor")
        x, i = x + 0.17, i + 1
    box("Nosing", (HX - 0.13, -DOOR + 0.02, 0.21), (HX - 0.03, DOOR - 0.02, 0.237), "Safety")

    posts = [(sx * HX, sy * HY, True) for sx in (-1, 1) for sy in (-1, 1)] + \
            [(0, -HY, False), (0, HY, False), (-HX, 0, False)]
    for x, y, corner in posts:
        n = f"Post{x:+.0f}{y:+.0f}{'c' if corner else 'm'}"
        box(n, (x - 0.04, y - 0.04, 0.15), (x + 0.04, y + 0.04, 2.30), "Frame")
        if corner:
            box("Bumper" + n, (x - 0.055, y - 0.055, 0.135), (x + 0.055, y + 0.055, 0.42), "Rubber")
            box("PadEye" + n, (x - 0.022, y - 0.018, 2.28), (x + 0.022, y + 0.018, 2.43), "Safety")

    def rail(name, z0, z1, m, wall):
        b = 0.03
        if wall in ("-y", "+y"):
            y = HY if wall == "+y" else -HY
            box(name, (-HX - 0.01, y - b, z0), (HX + 0.01, y + b, z1), m)
        elif wall == "-x":
            box(name, (-HX - b, -HY - 0.01, z0 + 0.006), (-HX + b, HY + 0.01, z1 - 0.006), m)
        else:
            for s in (-1, 1):
                lo, hi = sorted((s * (HY + 0.01), s * (DOOR + 0.05)))
                box(f"{name}{s}", (HX - b, lo, z0 + 0.006), (HX + b, hi, z1 - 0.006), m)
    for w in ("-y", "+y", "-x", "+x"):
        rail(f"Top{w}", 2.26, TOP, "Frame", w)
        rail(f"Mid{w}", 1.05, 1.11, "Frame", w)
        rail(f"Kick{w}", 0.29, 0.355, "Safety", w)
    for s in (-1, 1):
        y = s * (DOOR + 0.035)
        box(f"DoorPost{s}", (HX - 0.035, y - 0.03, 0.15), (HX + 0.035, y + 0.03, 2.30), "Frame")
    box("DoorHeader", (HX - 0.025, -DOOR - 0.07, 2.255), (HX + 0.025, DOOR + 0.07, 2.345), "Frame")
    box("RoofX", (-HX - 0.01, -0.025, 2.2725), (HX + 0.01, 0.025, 2.3275), "Frame")
    for x in (-0.8, 0.0, 0.8):
        box(f"RoofY{x}", (x - 0.025, -HY - 0.01, 2.28), (x + 0.025, HY + 0.01, 2.32), "Frame")

    k = 0
    for w in ("-y", "+y", "-x", "+x"):
        half = HX if w in ("-y", "+y") else HY
        t = -half + 0.12
        while t < half - 0.11:
            skip = abs(t) < 0.07 and w != "+x" or (w == "+x" and abs(t) < DOOR + 0.10)
            if not skip:
                if w in ("-y", "+y"):
                    p = (t, HY if w == "+y" else -HY)
                else:
                    p = (HX if w == "+x" else -HX, t)
                rod(f"Bar{k}", (*p, 0.33), (*p, 2.285), 0.012, "Bars", seg=8)
                k += 1
            t += 0.15

    for sy in (-1, 1):
        for j, x in enumerate(SEAT_X):
            y0, y1 = sorted((sy * (HY - 0.48), sy * (HY - 0.055)))
            box(f"SeatPan{sy}{j}", (x - 0.23, y0, 0.48), (x + 0.23, y1, 0.545), "Seat")
            yb0, yb1 = sorted((sy * (HY - 0.095), sy * (HY - 0.035)))
            box(f"SeatBack{sy}{j}", (x - 0.22, yb0, 0.61), (x + 0.22, yb1, 1.025), "Seat")
            for e in (-1, 1):
                yc = sy * (HY - 0.08)
                box(f"SeatStrut{sy}{j}{e}", (x + e * 0.17 - 0.018, yc - 0.018, 0.21), (x + e * 0.17 + 0.018, yc + 0.018, 0.49), "Rigging")
            yf = sy * (HY - 0.475)
            box(f"Buckle{sy}{j}", (x - 0.04, yf - 0.012, 0.50), (x + 0.04, yf + 0.012, 0.535), "Safety")

    box("StrobeBase", (-HX - 0.07, 0.10, 2.32), (-HX + 0.05, 0.22, 2.37), "Rubber")
    rod("StrobeLens", (-HX - 0.01, 0.16, 2.365), (-HX - 0.01, 0.16, 2.465), 0.04, "Lens")
    box("Placard", (-HX + 0.045, -0.80, 1.35), (-HX + 0.055, -0.20, 1.65), "Plate")
    box("FirstAid", (-HX + 0.05, 0.40, 1.25), (-HX + 0.20, 0.75, 1.55), "Lens")
    box("FirstAidCross", (-HX + 0.195, 0.555, 1.32), (-HX + 0.205, 0.595, 1.48), "Plate")
    box("FirstAidCross2", (-HX + 0.188, 0.505, 1.38), (-HX + 0.21, 0.645, 1.42), "Plate")
    for sx in (-1, 1):
        for sy in (-1, 1):
            ring(f"DRing{sx}{sy}", Vector((sx * (HX - 0.45), sy * 0.20, DECK + 0.025)), 0.035, 0.008, "x", "Rigging")


def build_doors():
    """Double doors, built CLOSED in place (so the coplanar check sees them); each leaf's pivot is its hinge."""
    w = DOOR - 0.02
    for side, s in (("doorL", -1), ("doorR", 1)):
        hy = s * (DOOR - 0.01)            # hinge line
        fy = hy - s * w                   # free edge
        def span(a, b):
            return sorted((a, b))
        y0, y1 = span(hy, hy - s * 0.05)
        box(f"{side}StileH", (HX - 0.025, y0, 0.27), (HX + 0.025, y1, 2.20), "Frame", side)
        y0, y1 = span(fy, fy + s * 0.05)
        box(f"{side}StileF", (HX - 0.025, y0, 0.27), (HX + 0.025, y1, 2.20), "Frame", side)
        y0, y1 = span(hy - s * 0.04, fy + s * 0.04)
        for z in (0.28, 1.10, 2.14):
            box(f"{side}Rail{z}", (HX - 0.019, y0, z), (HX + 0.019, y1, z + 0.05), "Frame", side)
        for i in range(4):
            yy = hy - s * (0.13 + i * 0.13)
            rod(f"{side}Bar{i}", (HX, yy, 0.32), (HX, yy, 2.15), 0.011, "Bars", side, seg=8)
        y0, y1 = span(fy + s * 0.01, fy + s * 0.09)
        box(f"{side}Latch", (HX + 0.012, y0, 1.06), (HX + 0.07, y1, 1.14), "Safety", side)


def vol_centroid(o):
    me = o.data
    me.calc_loop_triangles()
    v, c = 0.0, Vector()
    for t in me.loop_triangles:
        a, b, d = (me.vertices[i].co for i in t.vertices)
        dv = a.dot(b.cross(d)) / 6
        v += dv
        c += dv * (a + b + d) / 4
    assert v > 0, f"{o.name}: inside-out or empty"
    return v, c / v


def mass_props(objs):
    m, mc = 0.0, Vector()
    for o in objs:
        v, c = vol_centroid(o)
        k = v * DENSITY[o.data.materials[0].name]
        m += k
        mc += k * c
    return m, mc / m


def build_bridle(cx, cy):
    rz = TOP + RING_UP
    top = Vector((cx, cy, rz - 0.28))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = Vector((sx * HX, sy * HY, 2.40))
            q = top + Vector((sx * 0.03, sy * 0.03, 0.03))
            rod(f"Sling{sx}{sy}", p, q, 0.014, "Rigging", seg=8)
            ring(f"Thimble{sx}{sy}", p + (q - p).normalized() * 0.06, 0.045, 0.012, "x" if sx * sy > 0 else "y", "Rigging")
    box("SlingFerrule", (cx - 0.06, cy - 0.06, rz - 0.30), (cx + 0.06, cy + 0.06, rz - 0.20), "Rigging")
    ring("MasterLink", Vector((cx, cy, rz - 0.10)), 0.10, 0.02, "y", "Rigging")
    ring("LiftRing", Vector((cx, cy, rz + 0.08)), 0.13, 0.026, "x", "Safety")
    return rz + 0.08


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = o.data.name = name
    return o


def coplanar_check():
    bad = []
    for i, (na, la, ha) in enumerate(BOXES):
        for nb, lb, hb in BOXES[i + 1:]:
            for ax in range(3):
                o = [k for k in range(3) if k != ax]
                if not all(min(ha[k], hb[k]) - max(la[k], lb[k]) > 1e-6 for k in o):
                    continue
                for fa in (la[ax], ha[ax]):
                    for fb in (lb[ax], hb[ax]):
                        if abs(fa - fb) < 0.004:
                            bad.append((na, nb, "xyz"[ax], round(fa, 4)))
    assert not bad, f"{len(bad)} coplanar overlaps, e.g. {bad[:6]}"
    print(f"coplanar check: {len(BOXES)} boxes, none")


def ucx(name, boxes):
    out = []
    for i, (lo, hi) in enumerate(boxes):
        o = box(f"UCX_{name}_{i:02d}", lo, hi, None, None, False)
        o.display_type = "WIRE"
        out.append(o)
    return out


def figure(name, at, sit=False, yaw=0):
    """Stand-in person (render only), the capsule's height."""
    parts = []
    def add(bm):
        parts.append(obj(name + str(len(parts)), bm, "Plate", None, False))
    hip = 0.60 if sit else DECK + 0.90
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.11)
    bmesh.ops.translate(bm, vec=(0, 0, hip + 0.72), verts=bm.verts); add(bm)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.16, radius2=0.19, depth=0.58)
    bmesh.ops.translate(bm, vec=(0, 0, hip + 0.31), verts=bm.verts); add(bm)
    for s in (-1, 1):
        if sit:
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.06, radius2=0.07, depth=0.44)
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
            bmesh.ops.translate(bm, vec=(0.20, s * 0.09, hip), verts=bm.verts); add(bm)
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.05, radius2=0.06, depth=hip - DECK)
            bmesh.ops.translate(bm, vec=(0.42, s * 0.09, (hip + DECK) / 2), verts=bm.verts); add(bm)
        else:
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.06, radius2=0.07, depth=hip - DECK)
            bmesh.ops.translate(bm, vec=(0, s * 0.09, (hip + DECK) / 2), verts=bm.verts); add(bm)
    for p in parts:
        p.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, "Z") @ p.matrix_world
    return parts


def people():
    out = []
    for i, (k, x, y) in enumerate(occupants()):
        if k == "sit":
            yy = math.copysign(HY - 0.30, y)   # hips on the pan, feet toward the aisle
            out += figure(f"P{i}", Vector((x, yy, 0)), True, -math.pi / 2 if y > 0 else math.pi / 2)
        else:
            out += figure(f"P{i}", Vector((x, y, 0)), False, 0)
    return out


def render(body, doors, ringz):
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1100
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.55, 0.65, 0.78, 1); bg.inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.35, 0.33, 0.30, 1)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40)
    g = bpy.data.objects.new("Ground", bpy.data.meshes.new("Ground")); bm.to_mesh(g.data); bm.free()
    g.data.materials.append(gm); sc.collection.objects.link(g)
    for o in sc.objects:
        if o.name.startswith("UCX_"):
            o.hide_render = True
    ppl = people()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam

    def shot(tag, loc, look, lens=35):
        cam.location = loc
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.filepath = f"{DL}/BT_cage_{tag}.png"
        bpy.ops.render.render(write_still=True)
        print("wrote", sc.render.filepath)

    def doors_open(deg):
        for o, s in doors:
            o.matrix_world = Matrix.Translation((HX, s * (DOOR - 0.01), 0)) @ Matrix.Rotation(math.radians(s * deg), 4, "Z")

    doors_open(100)
    shot("front34", (7.5, 5.2, 3.4), (0, 0, 1.6))
    shot("back34", (-6.6, -5.6, 4.0), (0, 0, 1.6))
    shot("gate_inside", (3.6, 0.0, 1.75), (-1.0, 0, 0.9), 24)
    shot("top", (0.01, 0.0, 11.0), (0, 0, 0), 55)
    # top8: the 8 capsules as discs (cyan standing, blue seated zone) and the free aisle in green
    marks = []
    for k, x, y in occupants():
        if k == "stand":
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=CAP_R, radius2=CAP_R, depth=0.01)
            bmesh.ops.translate(bm, vec=(x, y, DECK + 0.02), verts=bm.verts)
            marks.append(obj(f"Mark{x}{y}", bm, "Lens", None, False))
    for o in marks:
        o.data.materials[0] = bpy.data.materials.new("Cyan")
        o.data.materials[0].use_nodes = True
        next(n for n in o.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.1, 0.8, 0.9, 1)
    aisle = box("AisleMark", (-XIN + 0.02, -AISLE, DECK + 0.015), (XIN + 0.15, AISLE, DECK + 0.02), "Safety", None, False)
    am = bpy.data.materials.new("Green"); am.use_nodes = True
    next(n for n in am.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.1, 0.75, 0.2, 1)
    aisle.data.materials[0] = am
    shot("top8", (0.01, 0.0, 11.0), (0, 0, 0), 55)
    for o in marks + [aisle]:
        o.hide_render = True
    for p in ppl:
        p.hide_render = True
    shot("rigging", (3.0, 2.2, ringz + 0.6), (0, 0, ringz - 0.9), 50)
    doors_open(0)
    lift = Matrix.Translation((0, 0, 6.0))
    for o in [body] + [d for d, _ in doors] + ppl:
        o.matrix_world = lift @ o.matrix_world
    for p in ppl:
        p.hide_render = False
    rod("Cable", (0, 0, ringz + 6.1), (0, 0, 40), 0.012, "Rigging", None, 8)
    shot("hanging", (12.0, 8.0, 5.0), (0, 0, 8.4), 32)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    occupancy_check()
    build_body()
    build_doors()
    coplanar_check()
    m0, c0 = mass_props(PARTS["body"] + PARTS["doorL"] + PARTS["doorR"])
    ringz = build_bridle(c0.x, c0.y)
    m, c = mass_props(PARTS["body"] + PARTS["doorL"] + PARTS["doorR"])
    assert math.hypot(c.x - c0.x, c.y - c0.y) < 0.02, "ring not over the centre of mass"
    load = [(x, y, 0.75 if k == "sit" else DECK + 0.95) for k, x, y in occupants()]
    ml = m + 80 * len(load)
    cl = (c * m + sum((Vector(p) * 80 for p in load), Vector())) / ml
    lever_y = SKID_Y + 0.05
    tilt = math.degrees(math.atan2(math.hypot(cl.x - c0.x, cl.y - c0.y), ringz - cl.z))
    print(f"mass {m:.0f} kg empty, centre of mass ({c.x:+.3f}, {c.y:+.3f}, {c.z:.2f}) m; ring at ({c0.x:+.3f}, {c0.y:+.3f}, {ringz:.2f})")
    print(f"loaded (8 x 80 kg) {ml:.0f} kg, centre ({cl.x:+.3f}, {cl.y:+.3f}, {cl.z:.2f}); hangs tilted {tilt:.1f} deg")
    print(f"tip-over sideways: {math.degrees(math.atan2(lever_y, c.z)):.0f} deg empty, {math.degrees(math.atan2(lever_y, cl.z)):.0f} deg loaded; "
          f"lengthwise {math.degrees(math.atan2(HX + 0.12, cl.z)):.0f} deg loaded")

    body = join(PARTS["body"], "SM_RescueCage")
    doors = []
    for side, s in (("doorL", -1), ("doorR", 1)):
        d = join(PARTS[side], "SM_RescueCage_Door" + side[-1])
        d.data.transform(Matrix.Translation((-HX, -s * (DOOR - 0.01), 0)))   # pivot on the hinge
        d.matrix_world = Matrix.Translation((HX, s * (DOOR - 0.01), 0))
        closed(d)
        doors.append((d, s))
    closed(body)
    cols = ucx(body.name, [((-HX - 0.04, -HY - 0.04, 0.0), (HX + 0.04, HY + 0.04, DECK)),
                           ((-HX - 0.04, -HY - 0.04, DECK), (-HX + 0.04, HY + 0.04, TOP)),
                           ((-HX - 0.04, -HY - 0.04, DECK), (HX + 0.04, -HY + 0.04, TOP)),
                           ((-HX - 0.04, HY - 0.04, DECK), (HX + 0.04, HY + 0.04, TOP)),
                           ((HX - 0.04, -HY - 0.04, DECK), (HX + 0.04, -DOOR, TOP)),
                           ((HX - 0.04, DOOR, DECK), (HX + 0.04, HY + 0.04, TOP)),
                           ((HX - 0.04, -DOOR, 2.255), (HX + 0.04, DOOR, TOP)),
                           ((c0.x - 0.18, c0.y - 0.18, ringz - 0.40), (c0.x + 0.18, c0.y + 0.18, ringz + 0.20))])
    cols += [box(f"UCX_{body.name}_{len(cols):02d}", (-HX - 0.04, -HY - 0.04, 2.275), (HX + 0.04, HY + 0.04, TOP), None, None, False)]   # 29 Dec: the roof bars (nobody fits between them), above the 2.05 m of head room
    for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):   # 29 Dec 2026 (user: "you can just go through the top"): the four slings are solid too
        o = rod(f"UCX_{body.name}_{len(cols):02d}", (sx * HX, sy * HY, TOP), (c0.x + sx * 0.03, c0.y + sy * 0.03, ringz - 0.30), 0.05, "Rigging", None, 8)
        o.display_type = "WIRE"
        cols.append(o)
    dcols = {}
    for d, s in doors:   # leaf collision in the leaf's own (hinge) frame
        y0, y1 = sorted((0.0, -s * (DOOR - 0.02)))
        dcols[d.name] = ucx(d.name, [((-0.03, y0, 0.27), (0.03, y1, 2.20))])
        for o in dcols[d.name]:
            o.matrix_world = d.matrix_world.copy()
    tris = sum(len(p.vertices) - 2 for o in [body] + [d for d, _ in doors] for p in o.data.polygons)
    print(f"cage: {tris} triangles, {len(cols)} body UCX + 1 per door leaf")
    if "--fbx" in ARGS:
        os.makedirs(f"{HERE}/fbx", exist_ok=True)
        for f in ("SM_RescueCage_Gate.fbx",):   # round 1's single gate
            if os.path.exists(f"{HERE}/fbx/{f}"):
                os.remove(f"{HERE}/fbx/{f}")
        sets = [([body] + cols, body.name)] + [([d] + dcols[d.name], d.name) for d, _ in doors]
        for objs, fn in sets:
            keep = {o: o.matrix_world.copy() for o in objs}
            if fn != body.name:
                for o in objs:
                    o.matrix_world = Matrix()
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.ops.export_scene.fbx(filepath=f"{HERE}/fbx/{fn}.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
                                     add_leaf_bones=False, colors_type="LINEAR")   # prep_export's settings (import scale 1.0)
            for o, mw in keep.items():
                o.matrix_world = mw
    bpy.ops.wm.save_as_mainfile(filepath=f"{HERE}/cage.blend")
    if "--render" in ARGS:
        render(body, doors, ringz)


main()
