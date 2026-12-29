"""shops.py (24 Dec 2026): Boater Town's two port shops as closed-solid static meshes + look renders.

    "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b -P dc_work/shops/shops.py -- [dive|fishing ...] [--norender]

Per shop, written to dc_work/shops/:
    SM_BT_<Dive|Fishing>Shop.fbx   the building + fixtures, one mesh, one material slot per colour (walk collision = this mesh,
                                   complex-as-simple at import)
    SM_BT_DiveShop_Mannequins.fbx  the five posed suits on the mannequin row (static, the suits' own material; game later)
    shop_<kind>.blend, shop_<kind>_report.json
and four 1600x1000 stills in ~/Downloads/shop_<kind>_<exterior|front|interior|closeup>.png.

Units: metres in Blender (FBX exports as cm), game scale (~1.2x real): doorways >= 1.10 m. The shop front faces +X, +Z up,
origin at the middle of the back wall's foot. Every piece is a closed solid (asserted: every edge has exactly two faces,
positive volume); pieces that meet are sunk >= 1 cm into each other, never face to face; no two faces of different pieces lie
within 5 mm of one plane while overlapping (asserted, triangle SAT). The vendor, the 1.8 m scale figure, the quay and the sea
are render-only.
"""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix
from collections import defaultdict

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SUITS = os.path.join(ROOT, "dc_work", "suits")
CHARS = os.path.join(ROOT, "dc_work", "packs", "ProRacer", "chars", "out")
REN = os.path.join(os.path.expanduser("~"), "Downloads")
KINDS = [a for a in ARGS if a in ("dive", "fishing")] or ["dive", "fishing"]
RENDER = "--norender" not in ARGS
DOOR_MIN = 1.10          # 90 cm real x 1.2
sys.path.insert(0, SUITS)
_argv = sys.argv; sys.argv = [sys.argv[0]]      # suit_models reads its own args after "--"
import suit_models as SM                         # noqa: E402  (suit_material, the game's suit look in Blender)
sys.argv = _argv

SOLIDS = []      # every exported piece (one closed solid each)
MATS = {}


# ------------------------------------------------------------------------------------------------------------ materials
def mat(name, rgb, rough=0.75, metal=0.0, alpha=1.0, emit=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new("M_BT_" + name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = (*SM.srgb2lin(rgb), 1)
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = "BLENDED"
        except Exception: m.blend_method = "BLEND"
        m.use_backface_culling = False
    MATS[name] = m; return m


# ------------------------------------------------------------------------------------------------------------ solids
def finish(name, bm, m, export=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    if export: SOLIDS.append(o)
    return o


def box(name, m, lo, hi, rot=None, pivot=None, export=True):
    """Axis box lo..hi (world), optionally turned by rot (Matrix 3x3/4x4) about pivot (default its centre)."""
    lo, hi = Vector(lo), Vector(hi); c = (lo + hi) / 2
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    M = Matrix.Translation(c) @ Matrix.Diagonal((*(hi - lo), 1))
    if rot is not None:
        p = Vector(pivot) if pivot is not None else c
        M = Matrix.Translation(p) @ rot.to_4x4() @ Matrix.Translation(-p) @ M
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return finish(name, bm, m, export)


def cyl(name, m, c, r, h, axis="Z", seg=16, r2=None, export=True, M=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    rot = {"Z": Matrix(), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
    bmesh.ops.transform(bm, matrix=(M or Matrix()) @ Matrix.Translation(c) @ rot, verts=bm.verts)
    return finish(name, bm, m, export)


def sphere(name, m, c, r, scale=(1, 1, 1), seg=16, export=True, M=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    bmesh.ops.transform(bm, matrix=(M or Matrix()) @ Matrix.Translation(c) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    return finish(name, bm, m, export)


def torus(name, m, c, R, r, axis="Z", seg=24, rseg=8, export=True, M=None, phase=0):
    bm = bmesh.new(); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        q = [2 * math.pi * (k + 0.5 * phase) / rseg for k in range(rseg)]
        rings.append([bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))) for b in q])
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % seg]
        for k in range(rseg): bm.faces.new((A[k], B[k], B[(k + 1) % rseg], A[(k + 1) % rseg]))
    rot = {"Z": Matrix(), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
    bmesh.ops.transform(bm, matrix=(M or Matrix()) @ Matrix.Translation(c) @ rot, verts=bm.verts)
    return finish(name, bm, m, export)


def tube(name, m, pts, r, seg=8, export=True):
    pts = [Vector(p) for p in pts]; bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n = t.cross(Vector((0, 0, 1))); n = n.normalized() if n.length > 1e-3 else t.cross(Vector((1, 0, 0))).normalized()
        b = t.cross(n)
        rings.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for i in range(len(rings) - 1):
        A, C = rings[i], rings[i + 1]
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], C[(k + 1) % seg], C[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return finish(name, bm, m, export)


def prism(name, m, pts2d, depth, M, export=True):
    """Outline pts2d (in a local XY plane) extruded depth along local Z (centred), placed by matrix M. Caps ear-clipped."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, -depth / 2)) for x, y in pts2d]; hi = [bm.verts.new((x, y, depth / 2)) for x, y in pts2d]
    n = len(pts2d)
    f0 = bm.faces.new(list(reversed(lo))); f1 = bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.triangulate(bm, faces=[f0, f1], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return finish(name, bm, m, export)


def text(name, m, s, size, M, depth=0.03, export=True):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = s; cu.size = size; cu.extrude = depth / 2
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.fill_mode = "BOTH"; cu.resolution_u = 3
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return finish(name, bm, m, export)


def boolean(o, cutters, op="DIFFERENCE"):
    for i, c in enumerate(cutters):
        md = o.modifiers.new(f"b{i}", "BOOLEAN"); md.operation = op; md.object = c; md.solver = "EXACT"
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(c)
    return o


def paint_inside(o, lo, hi, m_in):
    """Faces whose centre lies inside the cavity box lo..hi get the interior material (slot 1)."""
    o.data.materials.append(m_in)
    for p in o.data.polygons:
        c = p.center
        if all(lo[k] - 0.002 <= c[k] <= hi[k] + 0.002 for k in range(3)): p.material_index = 1


def rotz(deg): return Matrix.Rotation(math.radians(deg), 3, "Z")
def rot(deg, ax): return Matrix.Rotation(math.radians(deg), 4, ax)
def T(x, y, z): return Matrix.Translation((x, y, z))


# ------------------------------------------------------------------------------------------------------------ checks
def check_closed(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    vol = bm.calc_volume(signed=True); bm.free()
    assert not bad, f"{o.name}: {len(bad)} boundary/non-manifold edges"
    assert vol > 1e-9, f"{o.name}: volume {vol} (inside out or flat)"
    return vol


def tris_world(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    out = [[o.matrix_world @ v.co for v in f.verts] for f in bm.faces if f.calc_area() > 1e-8]; bm.free(); return out


def _overlap2d(A, B, eps=1e-3):
    """Convex polygons A, B (2D) overlap with depth > eps along every separating axis."""
    for P in (A, B):
        for i in range(len(P)):
            e = P[(i + 1) % len(P)] - P[i]; n = Vector((-e.y, e.x))
            if n.length < 1e-9: continue
            n.normalize()
            a = [n.dot(p) for p in A]; b = [n.dot(p) for p in B]
            if min(max(a), max(b)) - max(min(a), min(b)) < eps: return False
    return True


def check_coplanar(objs, tol=0.005):
    """Faces of different pieces within tol of one plane (either facing) and overlapping in that plane."""
    buckets = defaultdict(list)
    for oi, o in enumerate(objs):
        for t in tris_world(o):
            n = (t[1] - t[0]).cross(t[2] - t[0]).normalized()
            if n.length < 0.5: continue
            k = max(range(3), key=lambda i: abs(n[i]))
            if n[k] < 0: n = -n                       # same plane either way round
            d = n.dot(t[0])
            key = (round(n.x, 2), round(n.y, 2), round(n.z, 2))
            buckets[key].append((d, oi, t, n))
    hits = []
    for key, L in buckets.items():
        L.sort(key=lambda x: x[0])
        for i in range(len(L)):
            d, oi, t, n = L[i]
            j = i + 1
            while j < len(L) and L[j][0] - d < tol:
                d2, oj, t2, _ = L[j]; j += 1
                if oj == oi: continue
                u = (t[1] - t[0]).normalized(); w = n.cross(u)
                A = [Vector((u.dot(p), w.dot(p))) for p in t]; B = [Vector((u.dot(p), w.dot(p))) for p in t2]
                if _overlap2d(A, B): hits.append((objs[oi].name, objs[oj].name, round(d, 4)))
    return hits


def _selftest():
    a = box("_ta", mat("t", (1, 1, 1)), (0, 0, 0), (1, 1, 1), export=False)
    b = box("_tb", mat("t", (1, 1, 1)), (0.5, 0.2, 0.2), (1.5, 0.8, 1.003), export=False)   # top within 3 mm of a's top
    c = box("_tc", mat("t", (1, 1, 1)), (0.5, 0.2, -0.01), (0.8, 0.8, 0.99), export=False)  # sunk 1 cm: clear
    check_closed(a)
    assert check_coplanar([a, b]), "selftest: coplanar overlap not caught"
    assert not check_coplanar([a, c]), "selftest: sunk piece flagged"
    for o in (a, b, c): bpy.data.objects.remove(o)


# ------------------------------------------------------------------------------------------------------------ characters
def import_fbx(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    new = set(bpy.data.objects) - before
    arm = next(o for o in new if o.type == "ARMATURE"); body = next(o for o in new if o.type == "MESH")
    for o in new: o.animation_data_clear()
    return arm, body


def arms_down(arm, bones, ang):
    """Swing each upper arm down by ang about its shoulder, measured on the elbow (the child bone's head): the bones'
    own axes differ between the rigs and sides."""
    bpy.context.view_layer.update()
    W = arm.matrix_world
    for bn in bones:
        pb = arm.pose.bones[bn]; ch = pb.children[0]
        Mw = W @ pb.matrix; head = Mw.translation.copy()
        elbow0 = W @ ch.head; d = (elbow0 - head).normalized()
        ax = d.cross(Vector((0, 0, -1)))
        if ax.length < 1e-3: continue
        for a in (ang, -ang):
            R = Matrix.Rotation(math.radians(a), 4, ax.normalized())
            pb.matrix = W.inverted() @ Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ Mw
            bpy.context.view_layer.update()
            if (W @ ch.head).z < elbow0.z - 0.05: break
        assert (W @ ch.head).z < elbow0.z - 0.05, f"{bn}: could not lower the arm"


def place_char(arm, loc, face_deg, z_feet=None):
    """Feet on z, facing face_deg (0 = +X). The FBX characters face -Y."""
    arm.rotation_euler.z = math.radians(face_deg + 90); bpy.context.view_layer.update()
    arm.location = Vector(loc); bpy.context.view_layer.update()


def suit_figure(tier, colour, loc, face_deg, mannequin=False, arms=72):
    arm, body = import_fbx(os.path.join(SM.OUT, f"SK_BT_{tier}.fbx"))
    body.data.materials.clear(); body.data.materials.append(SM.suit_material(tier, colour, f"M_{tier}_{colour}_{len(bpy.data.materials)}"))
    if mannequin:   # a featureless display form where the skin shows: head, neck, hands
        body.data.materials.append(mat("Mannequin", (0.86, 0.86, 0.84), 0.45))
        groups = {g.index for g in body.vertex_groups
                  if any(s in g.name.lower() for s in ("head", "neck", "eye", "jaw", "hand", "finger", "thumb"))}
        V = body.data.vertices
        for p in body.data.polygons:
            w = sum(sum(g.weight for g in V[i].groups if g.group in groups) for i in p.vertices) / len(p.vertices)
            if w > 0.5: p.material_index = 1
    arms_down(arm, [b.name for b in arm.data.bones if b.name.lower() in ("upperarm_l", "upperarm_r")], arms)
    place_char(arm, loc, face_deg); return arm, body


def pitcrew(loc, face_deg):
    arm, body = import_fbx(os.path.join(CHARS, "SK_Chr_PitCrew_01.fbx"))
    m = bpy.data.materials.new("M_PitCrew"); m.use_nodes = True; N = m.node_tree.nodes
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(CHARS, "T_ProRacerChars.png"), check_existing=True)
    m.node_tree.links.new(t.outputs[0], next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    body.data.materials.clear(); body.data.materials.append(m)
    arms_down(arm, ["Shoulder_L", "Shoulder_R"], 72); place_char(arm, loc, face_deg); return arm, body


def silhouette(loc, face_deg=180):
    """The 1.8 m scale figure (render only)."""
    m = mat("Silhouette", (0.10, 0.11, 0.13), 0.6); x, y, z = loc
    M = T(x, y, z) @ rot(face_deg, "Z")
    parts = [sphere("sil_head", m, (0, 0, 1.68), 0.11, (0.9, 1, 1.1), export=False, M=M),
             cyl("sil_torso", m, (0, 0, 1.25), 0.19, 0.55, export=False, M=M @ Matrix.Diagonal((0.65, 1, 1, 1))),
             cyl("sil_legL", m, (0, -0.1, 0.5), 0.075, 1.0, export=False, M=M),
             cyl("sil_legR", m, (0, 0.1, 0.5), 0.075, 1.0, export=False, M=M),
             cyl("sil_armL", m, (0, -0.25, 1.17), 0.05, 0.62, export=False, M=M),
             cyl("sil_armR", m, (0, 0.25, 1.17), 0.05, 0.62, export=False, M=M)]
    hi = max((p.matrix_world @ Vector(v)).z for p in parts for v in p.bound_box)
    assert abs(hi - z - 1.79) < 0.03, f"silhouette height {hi - z}"
    return parts


# ------------------------------------------------------------------------------------------------------------ shared props
def tank(name, x, y, z, colour, r=0.10, h=0.62, band=None):
    cyl(name, colour, (x, y, z + h / 2), r, h, seg=16)
    sphere(name + "_dome", colour, (x, y, z + h - 0.02), r * 0.98, (1, 1, 0.75), seg=16)
    cyl(name + "_valve", mat("Chrome", (0.75, 0.76, 0.78), 0.25, 1.0), (x, y, z + h + 0.07), 0.025, 0.08, seg=10)
    cyl(name + "_knob", mat("Black", (0.05, 0.05, 0.06), 0.6), (x, y + 0.05, z + h + 0.085), 0.03, 0.03, axis="Y", seg=10)
    if band: cyl(name + "_band", band, (x, y, z + h * 0.62), r + 0.006, 0.05, seg=16)


def coil(name, m, c, R, r=0.018, layers=4, axis="Z"):
    """A rope coil: stacked rings, each a little smaller (no two coplanar)."""
    x, y, z = c
    for k in range(layers):   # alternate the section's phase: even layers have flat tops, odd layers flat sides
        if axis == "Z": torus(f"{name}_{k}", m, (x, y, z + r + k * 1.6 * r), R - k * 0.012, r, seg=20 + k, rseg=6, phase=k % 2)
        else: torus(f"{name}_{k}", m, (x + (k * 1.6 * r if axis == "X" else 0), y + (k * 1.6 * r if axis == "Y" else 0), z),
                    R - k * 0.012, r, axis=axis, seg=20 + k, rseg=6, phase=k % 2)


def human_scale_ok(*doors):
    for name, w, h in doors:
        assert w >= DOOR_MIN, f"{name}: doorway {w:.2f} m < {DOOR_MIN} m"
        assert h >= 2.3, f"{name}: doorway height {h:.2f} m"


# ============================================================================================================ DIVE SHOP
def build_dive():
    X0, X1, Y0, Y1, H, WT = 0.0, 7.6, -4.5, 4.5, 4.0, 0.25
    IN_LO, IN_HI = Vector((X0 + WT, Y0 + WT, 0.0)), Vector((X1 - WT, Y1 - WT, 3.6))
    DOOR = (-1.1, 1.1, 2.6)
    human_scale_ok(("dive front door", DOOR[1] - DOOR[0], DOOR[2]))
    render_ = mat("WhiteRender", (0.90, 0.89, 0.85), 0.85); paint = mat("InteriorSand", (0.86, 0.83, 0.76), 0.9)
    teal = mat("Teal", (0.0, 0.52, 0.60), 0.6); navy = mat("Navy", (0.07, 0.12, 0.22), 0.6)
    glass = mat("Glass", (0.62, 0.80, 0.86), 0.05, 0.0, alpha=0.18); chrome = mat("Chrome", (0.75, 0.76, 0.78), 0.25, 1.0)
    wood = mat("WoodLight", (0.66, 0.50, 0.33), 0.7); black = mat("Black", (0.05, 0.05, 0.06), 0.6)
    yellow = mat("TankYellow", (0.95, 0.72, 0.05), 0.4, 0.2); floor = mat("FloorTile", (0.48, 0.52, 0.53), 0.55)
    orange = mat("Orange", (1.0, 0.42, 0.03), 0.55); red = mat("Red", (0.78, 0.07, 0.06), 0.55)
    grey = mat("SteelGrey", (0.45, 0.47, 0.50), 0.45, 0.6); lamp = mat("LampPanel", (1.0, 0.97, 0.9), 0.3, emit=1.0)
    rubber = mat("Rubber", (0.12, 0.12, 0.13), 0.8)

    # shell: one solid, floor slab + walls + roof slab, openings cut
    shell = box("Shell", render_, (X0, Y0, -0.15), (X1, Y1, H))
    cut = [box("c_room", render_, IN_LO, IN_HI, export=False),
           box("c_door", render_, (X1 - WT - 0.05, DOOR[0], 0.0), (X1 + 0.05, DOOR[1], DOOR[2]), export=False),
           box("c_winL", render_, (X1 - WT - 0.05, -4.05, 0.45), (X1 + 0.05, -1.45, 3.05), export=False),
           box("c_winR", render_, (X1 - WT - 0.05, 1.45, 0.45), (X1 + 0.05, 4.05, 3.05), export=False)]
    for k, xc in enumerate((1.6, 2.8)):   # portholes on the +Y side, over the compressor
        cut.append(cyl(f"c_port{k}", render_, (xc, Y1 - WT / 2, 2.9), 0.32, WT + 0.1, axis="Y", seg=20, export=False))
    boolean(shell, cut); paint_inside(shell, IN_LO, IN_HI, paint)
    box("FloorFinish", floor, (IN_LO.x + 0.01, IN_LO.y + 0.01, -0.02), (IN_HI.x - 0.01, IN_HI.y - 0.01, 0.012))
    box("RoofCap", navy, (X0 - 0.15, Y0 - 0.15, H - 0.04), (X1 + 0.15, Y1 + 0.15, H + 0.12))
    band = box("BaseBand", navy, (X0 - 0.012, Y0 - 0.012, -0.12), (X1 + 0.012, Y1 + 0.012, 0.40))   # plinth band round the walls
    boolean(band, [box("c_bi", navy, (X0 + 0.01, Y0 + 0.01, -0.2), (X1 - 0.01, Y1 - 0.01, 0.5), export=False),
                   box("c_bd", navy, (X1 - 0.3, DOOR[0] - 0.06, -0.2), (X1 + 0.1, DOOR[1] + 0.06, 0.5), export=False)])
    box("WaveBand", teal, (X1 - 0.01, Y0 - 0.006, 3.15), (X1 + 0.02, Y1 + 0.006, 3.30))
    # fascia + sign
    box("Fascia", navy, (X1 - 0.02, -3.6, 3.32), (X1 + 0.14, 3.6, 3.92))
    text("SignText", mat("SignWhite", (0.98, 0.98, 0.96), 0.4, emit=1.5), "DIVE SHOP", 0.42,
         T(X1 + 0.14, 0, 3.62) @ rot(90, "Z") @ rot(90, "X"), depth=0.03)
    # a round dive-flag board on the side (red with the white diagonal)
    cyl("FlagDisc", red, (X1 - 0.5, Y1 + 0.02, 3.05), 0.38, 0.06, axis="Y", seg=24)
    box("FlagBar", mat("SignWhite", (0.98, 0.98, 0.96)), (X1 - 0.5 - 0.06, Y1 + 0.04, 3.05 - 0.36), (X1 - 0.5 + 0.06, Y1 + 0.06, 3.05 + 0.36),
        rot=Matrix.Rotation(math.radians(45), 3, "Y"))
    # awning over the door
    box("Awning", teal, (X1 - 0.1, -1.6, 2.75), (X1 + 1.2, 1.6, 2.83), rot=Matrix.Rotation(math.radians(12), 3, "Y"),
        pivot=(X1, 0, 2.83))
    for s in (-1.45, 1.45):
        tube(f"AwningRod{s}", chrome, [(X1 - 0.05, s, 2.45), (X1 + 1.12, s, 2.62)], 0.015)
    # glazing: panes into the window openings (edges buried in the wall), mullions
    for nm, ya, yb in (("L", -4.05, -1.45), ("R", 1.45, 4.05)):
        box(f"Glass{nm}", glass, (X1 - 0.14, ya - 0.03, 0.42), (X1 - 0.12, yb + 0.03, 3.08))
        box(f"Mull{nm}", navy, (X1 - 0.16, (ya + yb) / 2 - 0.035, 0.43), (X1 - 0.06, (ya + yb) / 2 + 0.035, 3.10))
        box(f"Sill{nm}", navy, (X1 - 0.20, ya - 0.04, 0.41), (X1 + 0.08, yb + 0.04, 0.47))
    for s in (DOOR[0], DOOR[1]):   # door frame posts
        box(f"DoorPost{s}", navy, (X1 - 0.27, s - 0.05 if s < 0 else s - 0.03, -0.01), (X1 + 0.03, s + 0.03 if s < 0 else s + 0.05, 2.63))
    box("DoorHead", navy, (X1 - 0.28, DOOR[0] - 0.06, 2.58), (X1 + 0.04, DOOR[1] + 0.06, 2.66))
    for k, xc in enumerate((1.6, 2.8)):
        cyl(f"PortGlass{k}", glass, (xc, Y1 - WT / 2, 2.9), 0.33, 0.02, axis="Y", seg=20)
        torus(f"PortRing{k}", chrome, (xc, Y1 + 0.01, 2.9), 0.33, 0.035, axis="Y", seg=24)
    # ceiling lights
    for k, xc in enumerate((1.6, 3.8, 6.0)):
        for s in (-2.2, 2.2):
            box(f"Lamp{k}{s}", lamp, (xc - 0.6, s - 0.18, IN_HI.z - 0.06), (xc + 0.6, s + 0.18, IN_HI.z + 0.01))

    # back wall: feature panel + mannequin stage (five suits, set later)
    box("FeaturePanel", teal, (X0 + WT - 0.01, -3.95, 0.15), (X0 + WT + 0.03, 1.50, 3.3))
    text("FeatureText", mat("SignWhite", (0.98, 0.98, 0.96)), "EXPLORE BELOW", 0.30,
         T(X0 + WT + 0.03, -1.22, 2.95) @ rot(90, "Z") @ rot(90, "X"), depth=0.02)
    box("Stage", navy, (X0 + WT - 0.02, -4.0, -0.01), (X0 + 1.15, 1.55, 0.20))
    box("StageTop", wood, (X0 + WT - 0.03, -3.98, 0.19), (X0 + 1.16, 1.53, 0.23))
    stand = []
    for k in range(5):
        y = -3.35 + k * 1.12; stand.append((X0 + 0.75, y, 0.25))
        cyl(f"MqBase{k}", chrome, (X0 + 0.75, y, 0.235), 0.24, 0.03, seg=20)
    # tank rack on the back wall's right part: 2 rows of tanks in a frame
    rack_x = X0 + WT
    box("TankRackBase", grey, (rack_x - 0.01, 1.85, -0.01), (rack_x + 0.62, 4.05, 0.08))
    for k, z in enumerate((0.45, 0.85)):
        box(f"TankRackBar{k}", grey, (rack_x - 0.015, 1.85, z), (rack_x + 0.625, 4.05, z + 0.05))
    for k in range(4):
        y = 2.05 + k * 0.62
        box(f"TankRackPost{k}", grey, (rack_x - 0.03, y - 0.045, 0.02), (rack_x + 0.61, y - 0.015, 0.92))
    cols = [yellow, grey, yellow, red, grey, yellow]
    for k in range(6):
        y = 2.0 + 0.04 + k * 0.33 + (0.12 if k > 2 else 0)
        for row, xo in enumerate((0.16, 0.42)):
            if row == 1 and k % 2: continue
            tank(f"Tank{k}{row}", rack_x + xo, y, 0.07, cols[(k + row) % len(cols)], r=0.10, band=black if row == 0 else None)
    # compressor on the +Y wall, under the portholes
    cx0, cx1, cy0, cy1 = 1.25, 2.95, Y1 - WT - 0.75, Y1 - WT + 0.01
    box("CompFrame", grey, (cx0, cy0, -0.01), (cx1, cy1, 0.12))
    box("CompBody", mat("CompOrange", (0.92, 0.42, 0.08), 0.5), (cx0 + 0.05, cy0 + 0.05, 0.11), (cx1 - 0.6, cy1 - 0.05, 0.85))
    cyl("CompMotor", mat("CompBlue", (0.10, 0.25, 0.55), 0.5, 0.3), (cx1 - 0.32, (cy0 + cy1) / 2, 0.42), 0.2, 0.5, axis="X", seg=18)
    cyl("CompFly", black, (cx0 + 0.04, (cy0 + cy1) / 2, 0.55), 0.25, 0.06, axis="X", seg=24)
    box("CompGuard", grey, (cx0 + 0.02, cy0 + 0.08, 0.2), (cx0 + 0.12, cy1 - 0.08, 0.86))
    for k in range(3):
        cyl(f"CompFilter{k}", chrome, (cx0 + 0.35 + k * 0.22, cy0 + 0.2, 1.05), 0.06, 0.45, seg=12)
    box("CompPanel", mat("PanelWhite", (0.93, 0.93, 0.92), 0.5), (cx0 + 0.2, cy1 - 0.08, 0.95), (cx1 - 0.2, cy1 + 0.0, 1.55))
    for k in range(3):
        cyl(f"Gauge{k}", mat("GaugeFace", (0.97, 0.97, 0.95), 0.3), (cx0 + 0.45 + k * 0.4, cy1 - 0.085, 1.28), 0.08, 0.03, axis="Y", seg=16)
        torus(f"GaugeRim{k}", chrome, (cx0 + 0.45 + k * 0.4, cy1 - 0.104, 1.28), 0.08, 0.012, axis="Y", seg=16, rseg=6)
    for k in range(2):   # fill whips down to two tanks on the floor
        tube(f"Whip{k}", black, [(cx0 + 0.6 + k * 0.6, cy1 - 0.09, 1.0), (cx0 + 0.65 + k * 0.6, cy0 - 0.15, 0.95),
                                 (cx0 + 0.75 + k * 0.6, cy0 - 0.35, 0.82)], 0.012)
        tank(f"FillTank{k}", cx0 + 0.75 + k * 0.6, cy0 - 0.35, -0.01, yellow, r=0.10, h=0.68)
    # counter on the right, the vendor behind it
    kx0, kx1, ky0, ky1 = 3.4, 6.4, 2.35, 2.95
    box("CounterBody", navy, (kx0, ky0, -0.01), (kx1, ky1, 1.03))
    box("CounterTop", wood, (kx0 - 0.05, ky0 - 0.08, 1.02), (kx1 + 0.05, ky1 + 0.03, 1.08))
    box("CounterKick", black, (kx0 + 0.03, ky0 - 0.012, -0.035), (kx1 - 0.03, ky0 + 0.05, 0.10))
    box("CounterStripe", teal, (kx0 + 0.02, ky0 - 0.01, 0.55), (kx1 - 0.02, ky0 + 0.03, 0.65))
    box("Register", black, (5.6, 2.55, 1.07), (6.0, 2.85, 1.15))
    box("Screen", black, (5.65, 2.75, 1.14), (5.95, 2.78, 1.38), rot=Matrix.Rotation(math.radians(-12), 3, "X"), pivot=(5.8, 2.765, 1.14))
    # masks on the counter
    for k in range(3):
        x = 3.8 + k * 0.38
        box(f"CMask{k}", black, (x - 0.09, 2.5, 1.07), (x + 0.09, 2.58, 1.17))
        box(f"CMaskGlass{k}", glass, (x - 0.07, 2.485, 1.085), (x + 0.07, 2.495, 1.155))
    # shelves behind the vendor on the +Y wall: masks, fins, boxes
    sx0, sx1, sy0, sy1 = 3.35, 6.55, Y1 - WT - 0.42, Y1 - WT + 0.02
    for k, x in enumerate((sx0, (sx0 + sx1) / 2, sx1)):
        box(f"ShelfSide{k}", wood, (x - 0.025, sy0, -0.01), (x + 0.025, sy1, 2.6))
    for k, z in enumerate((0.35, 0.95, 1.55, 2.15)):
        box(f"Shelf{k}", wood, (sx0, sy0 + 0.008, z), (sx1, sy1 - 0.008, z + 0.03))
        for j in range(7):
            x = sx0 + 0.25 + j * 0.42
            if abs(x - (sx0 + sx1) / 2) < 0.08: continue
            if k == 0: box(f"Box{k}{j}", [teal, orange, navy][j % 3], (x - 0.15, sy0 + 0.06, z + 0.02), (x + 0.15, sy1 - 0.06, z + 0.30))
            elif k == 3:
                cyl(f"Bottle{k}{j}", [yellow, red][j % 2], (x, (sy0 + sy1) / 2, z + 0.17), 0.05, 0.30, seg=12)
            else:
                box(f"SMask{k}{j}", [black, teal, red][j % 3], (x - 0.1, sy0 + 0.1, z + 0.02), (x + 0.1, sy0 + 0.18, z + 0.14))
                box(f"SMaskG{k}{j}", glass, (x - 0.08, sy0 + 0.085, z + 0.04), (x + 0.08, sy0 + 0.095, z + 0.125))
                torus(f"SStrap{k}{j}", black, (x, sy0 + 0.22, z + 0.08), 0.08, 0.01, axis="Y", seg=14, rseg=5)
    # fins: a wall display on the -Y side near the front, pairs at an angle
    fin_cols = [black, teal, yellow, orange, red, navy]
    blade = [(0, 0), (0.09, 0.0), (0.11, 0.12), (0.13, 0.55), (0.0, 0.62), (-0.13, 0.55), (-0.11, 0.12), (-0.09, 0.0)]
    for k in range(6):
        for j in range(2):
            x = 5.0 + k * 0.32 + j * 0.13 - 0.3; z = 1.0 + (k % 2) * 0.75 + j * 0.05
            fy = Y0 + WT + 0.04 + j * 0.035
            prism(f"Fin{k}{j}", fin_cols[k], blade, 0.014, T(x, fy, z) @ rot(90, "X"))
            box(f"FinPocket{k}{j}", rubber, (x - 0.06, fy - 0.015, z - 0.02), (x + 0.06, fy + 0.015, z + 0.12))
        cyl(f"FinPeg{k}", chrome, (5.0 + k * 0.32 - 0.3 + 0.065, Y0 + WT + 0.0325, 1.0 + (k % 2) * 0.75 + 0.075), 0.012, 0.085, axis="Y", seg=8)
    # suit rail along the -Y wall: hanging suits side-on
    rail_y, rail_z = Y0 + WT + 0.32, 2.05
    tube("SuitRail", chrome, [(1.3, rail_y, rail_z), (4.6, rail_y, rail_z)], 0.02)
    for x in (1.35, 4.55):
        box(f"RailBracket{x}", chrome, (x - 0.02, Y0 + WT - 0.01, rail_z - 0.03), (x + 0.02, rail_y + 0.03, rail_z + 0.01))
    suit = [(-0.04, 0.0), (0.04, 0.0), (0.05, -0.04), (0.20, -0.08), (0.24, -0.62), (0.18, -0.64), (0.15, -0.20), (0.15, -0.70),
            (0.13, -1.38), (0.02, -1.38), (0.0, -0.78), (-0.02, -1.38), (-0.13, -1.38), (-0.15, -0.70), (-0.15, -0.20),
            (-0.18, -0.64), (-0.24, -0.62), (-0.20, -0.08), (-0.05, -0.04)]
    panel = [(-0.158, -0.20), (0.158, -0.20), (0.158, -0.42), (-0.158, -0.42)]
    accents = [teal, red, yellow, orange, teal, red, yellow, orange, teal, red]
    for k in range(10):
        x = 1.55 + k * 0.30
        tube(f"Hanger{k}", chrome, [(x, rail_y, rail_z + 0.06), (x, rail_y, rail_z - 0.09)], 0.006, seg=6)
        Ms = T(x, rail_y, rail_z - 0.07) @ rot(90, "Z") @ rot(90, "X")
        prism(f"HSuit{k}", black if k % 3 else navy, [(p[0], p[1]) for p in suit], 0.05, Ms)
        prism(f"HSuitPanel{k}", accents[k], panel, 0.062, Ms)
    # display table with masks and snorkels in the middle
    tx0, tx1, ty0, ty1 = 4.4, 5.6, -2.5, -1.4
    box("TableTop", wood, (tx0, ty0, 0.78), (tx1, ty1, 0.83))
    for k, (x, y) in enumerate(((tx0 + 0.08, ty0 + 0.08), (tx1 - 0.08, ty0 + 0.08), (tx0 + 0.08, ty1 - 0.08), (tx1 - 0.08, ty1 - 0.08))):
        box(f"TableLeg{k}", navy, (x - 0.03, y - 0.03, -0.01), (x + 0.03, y + 0.03, 0.79))
    for k in range(4):
        x = tx0 + 0.2 + k * 0.27
        box(f"TMask{k}", [teal, black, red, yellow][k], (x - 0.09, ty0 + 0.25, 0.82), (x + 0.09, ty0 + 0.35, 0.92))
        box(f"TMaskG{k}", glass, (x - 0.07, ty0 + 0.235, 0.835), (x + 0.07, ty0 + 0.245, 0.905))
        tube(f"Snorkel{k}", [yellow, orange, teal, red][k], [(x, ty1 - 0.25, 0.84), (x + 0.05, ty1 - 0.25, 0.86), (x + 0.32, ty1 - 0.22, 0.86)], 0.012)
    # a bench by the front window
    box("BenchTop", wood, (6.2, -3.9, 0.42), (7.1, -3.4, 0.47))
    for x in (6.3, 7.0):
        box(f"BenchLeg{x}", navy, (x - 0.03, -3.85, -0.01), (x + 0.03, -3.45, 0.43))
    return dict(size=(X1 - X0, Y1 - Y0, H), interior=(IN_LO, IN_HI), front=X1, door=DOOR, stands=stand)


# ============================================================================================================ FISHING
def anchor(name, iron, M, s=1.0):
    """Admiralty-style anchor. Local: shank up Z, arms curving up in the XZ plane, stock along Y; pivot under the crown."""
    def add(o): o.data.transform(M); return o
    add(box(name + "_shank", iron, (-0.05 * s, -0.04 * s, 0.12 * s), (0.05 * s, 0.04 * s, 1.30 * s)))
    for side in (-1, 1):
        R = Matrix.Rotation(math.radians(55 * side), 3, "Y")
        hy = (0.025 if side < 0 else 0.032) * s          # two widths: the arms cross at the crown, never face to face
        add(box(f"{name}_arm{side}", iron, (-0.045 * s, -hy, 0.16 * s), (0.045 * s, hy, 0.72 * s), rot=R, pivot=(0, 0, 0.16 * s)))
        tip = Vector((0, 0, 0.16 * s)) + R @ Vector((0, 0, 0.56 * s))
        palm = [(0.0, -0.10 * s), (0.15 * s, 0.02 * s), (0.0, 0.20 * s), (-0.15 * s, 0.02 * s)]
        prism(f"{name}_palm{side}", iron, palm, 0.03 * s, M @ Matrix.Translation(tip) @ R.to_4x4() @ rot(90, "X"))
    add(cyl(name + "_crown", iron, (0, 0, 0.16 * s), 0.08 * s, 0.11 * s, axis="Y", seg=12))
    add(cyl(name + "_stock", mat("Wood", (0.45, 0.30, 0.17), 0.8), (0, 0, 1.12 * s), 0.035 * s, 0.95 * s, axis="Y", seg=10))
    for side in (-1, 1):
        add(sphere(f"{name}_ball{side}", iron, (0, side * 0.48 * s, 1.12 * s), 0.045 * s, seg=10))
    add(torus(name + "_ring", iron, (0, 0, 1.42 * s), 0.12 * s, 0.022 * s, axis="Y", seg=18, rseg=6))


def net_sheet(name, m, p0, ex, ez, nx, nz, sag=0.25, wave=0.06):
    """A hanging net: strands along ex and ez, sagging toward the middle. Two radii so no two strands share a face."""
    p0, ex, ez = Vector(p0), Vector(ex), Vector(ez); depth = ex.cross(ez).normalized()
    def pt(u, v):
        return p0 + ex * u + ez * v + depth * (math.sin(u * math.pi) * sag * v + math.sin(v * 9 + u * 7) * wave)
    for i in range(nx + 1):
        u = i / nx; tube(f"{name}_v{i}", m, [pt(u, k / 16) for k in range(17)], 0.0055, seg=5)
    for j in range(1, nz + 1):
        v = j / nz; tube(f"{name}_h{j}", m, [pt(k / 20, v) for k in range(21)], 0.0042, seg=6)


def build_fishing():
    X0, X1, Y0, Y1, HW, HR, WT = 0.0, 8.4, -5.0, 5.0, 3.8, 5.4, 0.2
    IN_LO, IN_HI = Vector((X0 + WT, Y0 + WT, 0.0)), Vector((X1 - WT, Y1 - WT, HW))
    BAY = (-3.2, 0.8, 3.2)
    human_scale_ok(("chandlery front bay", BAY[1] - BAY[0], BAY[2]))
    plank = mat("PlankRed", (0.55, 0.16, 0.12), 0.85); plank_in = mat("PlankInside", (0.78, 0.66, 0.50), 0.85)
    trim = mat("TrimWhite", (0.92, 0.91, 0.87), 0.7); roof = mat("RoofSlate", (0.18, 0.24, 0.30), 0.7)
    wood = mat("Wood", (0.45, 0.30, 0.17), 0.8); woodl = mat("WoodLight", (0.66, 0.50, 0.33), 0.7)
    glass = mat("Glass", (0.62, 0.80, 0.86), 0.05, 0.0, alpha=0.18); iron = mat("Iron", (0.16, 0.16, 0.17), 0.55, 0.7)
    rope = mat("Rope", (0.76, 0.64, 0.40), 0.95); rope_b = mat("RopeBlue", (0.15, 0.30, 0.60), 0.9)
    netg = mat("NetGreen", (0.15, 0.40, 0.28), 0.9); neto = mat("NetOrange", (0.90, 0.40, 0.10), 0.9)
    orange = mat("Orange", (1.0, 0.42, 0.03), 0.5); red = mat("Red", (0.78, 0.07, 0.06), 0.5)
    white = mat("SignWhite", (0.98, 0.98, 0.96), 0.5); craneY = mat("CraneYellow", (0.95, 0.70, 0.05), 0.45, 0.2)
    grey = mat("SteelGrey", (0.45, 0.47, 0.50), 0.45, 0.6); chrome = mat("Chrome", (0.75, 0.76, 0.78), 0.25, 1.0)
    black = mat("Black", (0.05, 0.05, 0.06), 0.6); blue = mat("Navy", (0.07, 0.12, 0.22), 0.6)
    lamp = mat("LampWarm", (1.0, 0.85, 0.6), 0.3, emit=1.0); concrete = mat("FloorConcrete", (0.55, 0.54, 0.51), 0.85)

    def house(name, y0, y1, z0, zw, zr, x0, x1, export=True):   # pentagon profile in YZ, extruded along X
        return prism(name, plank, [(y0, z0), (y1, z0), (y1, zw), ((y0 + y1) / 2, zr), (y0, zw)], x1 - x0,
                     T((x0 + x1) / 2, 0, 0) @ rot(90, "Z") @ rot(90, "X"), export=export)
    shell = house("Shell", Y0, Y1, -0.15, HW, HR, X0, X1)
    cut = [house("c_room", Y0 + WT, Y1 - WT, 0.0, HW - 0.10, HR - 0.25, X0 + WT, X1 - WT, export=False),
           box("c_bay", plank, (X1 - WT - 0.05, BAY[0], 0.0), (X1 + 0.05, BAY[1], BAY[2]), export=False),
           box("c_win", plank, (X1 - WT - 0.05, 1.8, 1.0), (X1 + 0.05, 4.0, 2.4), export=False),
           box("c_winS", plank, (1.0, Y1 - WT - 0.05, 1.2), (2.6, Y1 + 0.05, 2.4), export=False)]
    boolean(shell, cut)
    paint_inside(shell, IN_LO, Vector((IN_HI.x, IN_HI.y, HR)), plank_in)
    box("FloorFinish", concrete, (IN_LO.x + 0.01, IN_LO.y + 0.01, -0.02), (IN_HI.x - 0.01, IN_HI.y - 0.01, 0.012))
    # roof: two slabs sunk 1 cm into the shell's slopes, overhanging, + ridge cap
    pitch = math.atan2(HR - HW, Y1); L = math.hypot(Y1, HR - HW)
    for side in (-1, 1):
        R = Matrix.Rotation(-side * pitch, 3, "X")
        ov = 0.35 if side > 0 else 0.365
        lo = Vector((X0 - ov, 0.0 if side > 0 else -L - 0.5, -0.01 - 0.10)); hi = Vector((X1 + ov, L + 0.5 if side > 0 else 0.0, -0.01))
        o = box(f"Roof{side}", roof, lo, hi); o.data.transform(T(0, 0, HR) @ R.to_4x4())
        for k in range(14):   # standing seams
            x = X0 - 0.3 + k * (X1 - X0 + 0.6) / 13
            o = box(f"Seam{side}{k}", roof, (x - 0.02, 0.05 if side > 0 else -L - 0.48, -0.02), (x + 0.02, L + 0.48 if side > 0 else -0.05, 0.035))
            o.data.transform(T(0, 0, HR) @ R.to_4x4())
    box("RidgeCap", trim, (X0 - 0.38, -0.12, HR - 0.04), (X1 + 0.38, 0.12, HR + 0.10))
    # battens on the outside walls (vertical boards), skipping openings
    def batten_ok(axis_v, z0, z1, openings):
        return all(not (a - 0.04 < axis_v < b + 0.04 and z0 < oz1 and z1 > oz0) for a, b, oz0, oz1 in openings)
    front_open = [(BAY[0], BAY[1], 0.0, BAY[2]), (1.8, 4.0, 1.0, 2.4)]
    k = 0
    y = Y0 + 0.15
    while y < Y1 - 0.1:
        ztop = HW + (HR - HW) * (1 - abs(y) / Y1) - 0.12
        near = [o for o in front_open if o[0] - 0.2 < y < o[1] + 0.2]
        if not near:
            box(f"BatF{k}", plank, (X1 - 0.01, y - 0.025, 0.05), (X1 + 0.02, y + 0.025, ztop)); k += 1
        else:   # above/below an opening only; none beside it, where the trim is
            for a, b, oz0, oz1 in near:
                if a + 0.04 < y < b - 0.04:
                    if oz1 + 0.1 < ztop: box(f"BatF{k}", plank, (X1 - 0.01, y - 0.025, oz1 + 0.06), (X1 + 0.02, y + 0.025, ztop)); k += 1
                    if oz0 > 0.3: box(f"BatF{k}", plank, (X1 - 0.01, y - 0.025, 0.05), (X1 + 0.02, y + 0.025, oz0 - 0.06)); k += 1
        y += 0.32
    side_open = [(1.0, 2.6, 1.2, 2.4)]
    for sy, sgn in ((Y1, 1), (Y0, -1)):
        x = X0 + 0.2
        while x < X1 - 0.1:
            if sgn < 0 or batten_ok(x, 0.0, HW, side_open):
                box(f"BatS{k}", plank, (x - 0.025, sy - 0.01 if sgn > 0 else sy - 0.02, 0.05), (x + 0.025, sy + 0.02 if sgn > 0 else sy + 0.01, HW - 0.1)); k += 1
            x += 0.32
    # corner trims, bay frame, window frames, sign boards
    for cx, cy in ((X1, Y0), (X1, Y1), (X0, Y0), (X0, Y1)):
        box(f"Corner{cx}{cy}", trim, (cx - 0.08, cy - 0.08, -0.05), (cx + 0.08, cy + 0.08, HW + 0.02))
    box("BayHead", trim, (X1 - 0.03, BAY[0] - 0.15, BAY[2] - 0.02), (X1 + 0.06, BAY[1] + 0.15, BAY[2] + 0.14))
    for s in BAY[:2]:
        box(f"BayPost{s}", trim, (X1 - 0.02, s - 0.14 if s < 0 else s - 0.03, -0.01), (X1 + 0.05, s + 0.03 if s < 0 else s + 0.14, BAY[2] - 0.01))
    box("RollerBox", grey, (X1 - 0.25, BAY[0] + 0.02, BAY[2] - 0.02 - 0.02), (X1 - 0.045, BAY[1] - 0.02, BAY[2] + 0.30))
    box("WinGlass", glass, (X1 - 0.11, 1.77, 0.97), (X1 - 0.09, 4.03, 2.43))
    box("WinGlassS", glass, (0.97, Y1 - 0.11, 1.17), (2.63, Y1 - 0.09, 2.43))
    box("WinMull", trim, (X1 - 0.13, 2.86, 0.95), (X1 + 0.03, 2.94, 2.45))
    box("WinSill", trim, (X1 - 0.22, 1.72, 0.90), (X1 + 0.10, 4.08, 0.985))
    box("WinFrameS", trim, (0.92, Y1 - 0.13, 2.42), (2.68, Y1 + 0.04, 2.5))
    box("WinSillS", trim, (0.92, Y1 - 0.22, 1.10), (2.68, Y1 + 0.10, 1.185))
    box("SignBoard", blue, (X1 + 0.008, -2.6, 3.62), (X1 + 0.11, 2.6, 4.32))
    text("SignText", white, "CHANDLERY", 0.48, T(X1 + 0.11, 0, 3.97) @ rot(90, "Z") @ rot(90, "X"), depth=0.03)
    box("SignBoard2", trim, (X1 + 0.008, 1.75, 2.62), (X1 + 0.08, 4.05, 3.02))
    text("SignText2", blue, "NETS  ROPE  ANCHORS", 0.15, T(X1 + 0.08, 2.9, 2.82) @ rot(90, "Z") @ rot(90, "X"), depth=0.02)
    # roof timbers inside: tie beams + ridge beam
    for k, x in enumerate((1.3, 3.0, 4.7, 6.4)):
        box(f"TieBeam{k}", wood, (x - 0.09, IN_LO.y - 0.01, 3.45), (x + 0.09, IN_HI.y + 0.01, 3.65))
        box(f"KingPost{k}", wood, (x - 0.06, -0.06, 3.64), (x + 0.06, 0.06, HR - 0.40))
        cyl(f"Lantern{k}", lamp, (x, 2.4 if k % 2 else -2.4, 3.2), 0.12, 0.25, seg=12)
        tube(f"LanternChain{k}", iron, [(x, 2.4 if k % 2 else -2.4, 3.46), (x, 2.4 if k % 2 else -2.4, 3.30)], 0.008, seg=6)
    box("RidgeBeam", wood, (IN_LO.x - 0.01, -0.07, HR - 0.45), (IN_HI.x + 0.01, 0.07, HR - 0.30))

    # --- nets: two hanging along the -Y wall from the tie beams, one draped big piece in the back corner
    net_sheet("NetA", netg, (1.2, IN_LO.y + 0.25, 3.46), (2.0, 0, 0), (0, 0, -2.4), 13, 16, sag=0.18)
    net_sheet("NetB", neto, (3.4, IN_LO.y + 0.35, 3.46), (1.2, 0, 0), (0, 0, -2.0), 10, 13, sag=0.14)
    tube("NetFloatLine", rope, [(1.25, IN_LO.y + 0.25, 3.46), (3.05, IN_LO.y + 0.25, 3.46)], 0.012)
    for k in range(7):   # floats on the head rope
        sphere(f"NetFloat{k}", orange, (1.3 + k * 0.28, IN_LO.y + 0.25, 3.40), 0.05, (1.4, 1, 1), seg=10)
    sphere("NetPile", netg, (1.0, -3.6, 0.16), 0.75, (1.3, 1.0, 0.55), seg=14)
    sphere("NetPile2", neto, (1.7, -4.0, 0.12), 0.5, (1.2, 0.9, 0.5), seg=12)
    # --- net crane parts along the back wall: boom sections on trestles, a power block on a hook, rams, a net drum
    for k, y in enumerate((-1.4, 2.0)):
        for dy in (-0.5, 0.5):
            box(f"Trestle{k}{dy}", wood, (0.5, y + dy - 0.05, -0.01), (1.1, y + dy + 0.05, 0.62))
    box("BoomA", craneY, (0.62, -2.2, 0.60), (0.98, 0.0, 0.95))
    box("BoomB", craneY, (0.66, 1.0, 0.60), (0.94, 3.2, 0.90))
    for k, y in enumerate((-2.1, 3.1)):
        cyl(f"BoomPin{k}", grey, (0.8, y, 0.78), 0.06, 0.52, axis="X", seg=12)
    cyl("Ram", chrome, (0.85, 0.5, 0.86), 0.05, 1.6, axis="Y", seg=12)
    cyl("RamBody", craneY, (0.85, -0.05, 0.86), 0.08, 0.9, axis="Y", seg=12)
    # power block hanging from tie beam 1 near the back
    px, py = 1.3, 1.2
    tube("BlockChain", iron, [(px, py, 3.46), (px, py, 2.638)], 0.012, seg=6)
    torus("BlockHook", iron, (px, py, 2.56), 0.07, 0.015, axis="X", seg=14, rseg=6)
    box("BlockFrameL", craneY, (px - 0.30, py - 0.20, 1.80), (px + 0.30, py - 0.14, 2.50))
    box("BlockFrameR", craneY, (px - 0.30, py + 0.14, 1.80), (px + 0.30, py + 0.20, 2.50))
    box("BlockYoke", craneY, (px - 0.10, py - 0.22, 2.46), (px + 0.10, py + 0.22, 2.58))
    cyl("BlockSheave", black, (px, py, 2.05), 0.28, 0.24, axis="Y", seg=20)
    cyl("BlockAxle", grey, (px, py, 2.05), 0.05, 0.46, axis="Y", seg=10)
    # net drum on a stand, back-left
    dx, dy = 2.6, -3.7
    for s in (-0.55, 0.55):
        box(f"DrumStand{s}", grey, (dx - 0.35, dy + s - 0.05, -0.01), (dx + 0.35, dy + s + 0.05, 0.75))
        cyl(f"DrumFlange{s}", craneY, (dx, dy + s * 0.88, 0.75), 0.52, 0.05, axis="Y", seg=24)
    cyl("DrumCore", grey, (dx, dy, 0.75), 0.2, 0.98, axis="Y", seg=16)
    cyl("DrumNet", netg, (dx, dy, 0.75), 0.42, 0.88, axis="Y", seg=20)
    cyl("DrumAxle", grey, (dx, dy, 0.75), 0.05, 1.22, axis="Y", seg=10)
    # --- anchors: two on the inside +Y wall... one big outside by the door
    anchor("AnchorBig", iron, T(X1 + 1.2, 2.6, -0.08 * 1.4 - 0.01) @ rot(90, "Z"), s=1.4)
    anchor("AnchorShop", iron, T(1.15, 4.1, -0.08 * 0.9 - 0.005), s=0.9)
    # --- ropes: coils on a pallet + hung on pegs
    box("Pallet", woodl, (6.2, -4.1, -0.01), (7.4, -3.1, 0.14))
    for k, (x, y, R, m) in enumerate(((6.5, -3.6, 0.26, rope), (7.1, -3.6, 0.24, rope_b))):
        coil(f"Coil{k}", m, (x, y, 0.13), R, layers=5 + k)
    for k in range(4):
        x = 5.4 + k * 0.55
        cyl(f"Peg{k}", wood, (x, IN_LO.y + 0.10, 2.0), 0.03, 0.22, axis="Y", seg=8)
        coil(f"WallCoil{k}", [rope, rope_b][k % 2], (x, IN_LO.y + 0.16, 1.72), 0.26, r=0.016, layers=3, axis="Y")
    # --- buoys hanging from tie beam 4 near the entrance, fenders on the wall
    for k in range(6):
        y = -3.9 + k * 0.36; z = 2.35 + (k % 3) * 0.25
        tube(f"BuoyLine{k}", rope, [(4.7, y, 3.46), (4.7, y, z + 0.16)], 0.008, seg=6)
        sphere(f"Buoy{k}", [orange, red, white][k % 3], (4.7, y, z), 0.17, seg=14)
    for k in range(5):
        x = 4.7 + k * 0.32
        for part in (0,):
            cyl(f"Fender{k}", [blue, white][k % 2], (x, IN_LO.y + 0.10, 1.05), 0.11, 0.45, seg=14)
            sphere(f"FenderT{k}", [blue, white][k % 2], (x, IN_LO.y + 0.10, 1.27), 0.105, seg=12)
            sphere(f"FenderB{k}", [blue, white][k % 2], (x, IN_LO.y + 0.10, 0.83), 0.105, seg=12)
    # --- counter + shelves on the +Y side
    kx0, kx1, ky0, ky1 = 3.8, 6.8, 2.7, 3.3
    box("CounterBody", wood, (kx0, ky0, -0.01), (kx1, ky1, 1.03))
    box("CounterTop", woodl, (kx0 - 0.05, ky0 - 0.08, 1.02), (kx1 + 0.05, ky1 + 0.03, 1.08))
    box("CounterKick", black, (kx0 + 0.03, ky0 - 0.012, -0.035), (kx1 - 0.03, ky0 + 0.05, 0.10))
    box("Register", black, (6.0, 2.9, 1.07), (6.4, 3.2, 1.15))
    box("Scale", grey, (4.2, 2.85, 1.07), (4.6, 3.2, 1.12))
    coil("CounterCoil", rope_b, (5.0, 3.0, 1.07), 0.14, r=0.012, layers=3)
    sx0, sx1, sy0, sy1 = 3.6, 7.2, IN_HI.y - 0.45, IN_HI.y + 0.02
    for k, x in enumerate((sx0, (sx0 + sx1) / 2, sx1)):
        box(f"ShelfSide{k}", woodl, (x - 0.025, sy0, -0.01), (x + 0.025, sy1, 2.4))
    for k, z in enumerate((0.4, 1.0, 1.6, 2.2)):
        box(f"Shelf{k}", woodl, (sx0, sy0 + 0.008, z), (sx1, sy1 - 0.008, z + 0.03))
        for j in range(8):
            x = sx0 + 0.22 + j * 0.44
            if abs(x - (sx0 + sx1) / 2) < 0.07: continue
            if k == 1: cyl(f"Tin{k}{j}", [red, blue, grey][j % 3], (x, (sy0 + sy1) / 2, z + 0.13), 0.07, 0.22, seg=12)
            elif k == 2: coil(f"ShelfCoil{k}{j}", [rope, rope_b][j % 2], (x, (sy0 + sy1) / 2, z + 0.02), 0.15, r=0.012, layers=3)
            elif k == 3: box(f"SBox{k}{j}", [orange, woodl, blue][j % 3], (x - 0.16, sy0 + 0.06, z + 0.02), (x + 0.16, sy1 - 0.06, z + 0.28))
            else: cyl(f"Shackle{k}{j}", iron, (x, (sy0 + sy1) / 2, z + 0.09), 0.08, 0.16, seg=10)
    # --- outside: lobster pots, a crate, a bollard-type post
    for k, (x, y, z) in enumerate(((X1 + 0.8, -4.3, -0.01), (X1 + 0.8, -3.6, -0.01), (X1 + 0.8, -3.95, 0.40))):
        box(f"PotBase{k}", woodl, (x - 0.32, y - 0.32, z), (x + 0.32, y + 0.32, z + 0.05))
        for j in range(5):
            a = j / 4
            tube(f"PotHoop{k}{j}", rope_b, [(x - 0.30 + 0.6 * a, y - 0.31, z + 0.04), (x - 0.30 + 0.6 * a, y - 0.2, z + 0.38),
                                            (x - 0.30 + 0.6 * a, y + 0.2, z + 0.38), (x - 0.30 + 0.6 * a, y + 0.31, z + 0.04)], 0.012, seg=5)
        tube(f"PotRidge{k}", rope_b, [(x - 0.33, y, z + 0.405), (x + 0.33, y, z + 0.405)], 0.009, seg=6)
    box("Crate", woodl, (X1 + 0.5, 3.8, -0.01), (X1 + 1.1, 4.6, 0.55))
    return dict(size=(X1 - X0, Y1 - Y0, HR), interior=(IN_LO, IN_HI), front=X1, door=BAY)


# ============================================================================================================ scene / render
def scene_base():
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try: sc.render.engine = eng; break
        except TypeError: pass
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.50, 0.66, 0.86, 1); bg.inputs[1].default_value = 1.0
    L = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); L.data.energy = 4.0; L.data.angle = math.radians(3)
    L.rotation_euler = (math.radians(50), 0, math.radians(125)); sc.collection.objects.link(L)
    try: sc.eevee.use_shadows = True; sc.eevee.use_raytracing = True
    except Exception: pass
    # quay and sea (render only)
    q = box("Quay", mat("Quay", (0.58, 0.57, 0.54), 0.9), (-6, -12, -0.6), (14, 12, -0.008), export=False)
    box("QuayEdge", mat("QuayEdge", (0.42, 0.41, 0.39), 0.9), (13.6, -12, -0.6), (14.1, 12, 0.08), export=False)
    sea = box("Sea", mat("Sea", (0.05, 0.25, 0.32), 0.15), (14.1, -60, -1.8), (80, 60, -1.2), export=False)
    for k, y in enumerate((-8, 8)):
        cyl(f"Bollard{k}", mat("Iron", (0.16, 0.16, 0.17), 0.55, 0.7), (13.3, y, 0.15), 0.18, 0.6, seg=14, export=False)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam


def interior_lights(lo, hi, energy):
    for x in (lo.x + 1.4, (lo.x + hi.x) / 2, hi.x - 1.4):
        for y in (lo.y + 1.8, hi.y - 1.8):
            L = bpy.data.objects.new("pl", bpy.data.lights.new("pl", "POINT")); L.data.energy = energy; L.data.shadow_soft_size = 0.4
            L.location = (x, y, hi.z - 0.35); bpy.context.scene.collection.objects.link(L)


def shoot(sc, cam, path, loc, at, lens, exposure=0.0):
    sc.view_settings.exposure = exposure
    cam.location = Vector(loc); cam.data.lens = lens; cam.data.clip_start = 0.05
    cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); return path


def export(kind, objs, extra=None):
    """Join the pieces into one mesh (materials merged by name) and write the FBX; the pieces stay for the .blend."""
    copies = []
    for o in objs:
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); copies.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies: c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = f"SM_BT_{kind.capitalize()}Shop"
    # one slot per material
    uniq = []
    for m in j.data.materials:
        if m not in uniq: uniq.append(m)
    remap = [uniq.index(m) for m in j.data.materials]
    idx = [remap[p.material_index] for p in j.data.polygons]
    j.data.materials.clear()     # resets every face's material_index to 0: put the remapped ones back after (24 Dec 2026 bug)
    for m in uniq: j.data.materials.append(m)
    j.data.polygons.foreach_set("material_index", idx)
    assert len(set(idx)) == len(uniq), f"{kind}: {len(set(idx))} slots used of {len(uniq)}"
    bpy.ops.object.select_all(action="DESELECT"); j.select_set(True)
    path = os.path.join(HERE, f"SM_BT_{kind.capitalize()}Shop.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS",
                             mesh_smooth_type="FACE", add_leaf_bones=False)
    tris = sum(len(p.vertices) - 2 for p in j.data.polygons)
    j.hide_render = True; j.hide_set(True)
    return path, tris, [m.name for m in uniq]


def export_mannequins(figs):
    """The posed suits as one static mesh (armature applied), the suits' own materials."""
    bpy.ops.object.select_all(action="DESELECT"); outs = []
    dg = bpy.context.evaluated_depsgraph_get()
    for arm, body in figs:
        me = bpy.data.meshes.new_from_object(body.evaluated_get(dg)); o = bpy.data.objects.new("mq", me)
        o.matrix_world = body.matrix_world.copy(); bpy.context.scene.collection.objects.link(o); outs.append(o)
    for o in outs: o.select_set(True)
    bpy.context.view_layer.objects.active = outs[0]; bpy.ops.object.join(); j = bpy.context.view_layer.objects.active
    j.name = "SM_BT_DiveShop_Mannequins"; bpy.ops.object.select_all(action="DESELECT"); j.select_set(True)
    path = os.path.join(HERE, "SM_BT_DiveShop_Mannequins.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS",
                             mesh_smooth_type="FACE", add_leaf_bones=False)
    tris = sum(len(p.vertices) - 2 for p in j.data.polygons); j.hide_render = True; j.hide_set(True)
    return path, tris


def run(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True); SOLIDS.clear(); MATS.clear()
    _selftest()
    sc, cam = scene_base()
    info = build_dive() if kind == "dive" else build_fishing()
    vols = [check_closed(o) for o in SOLIDS]
    hits = check_coplanar(SOLIDS)
    if hits:
        print("COPLANAR", len(hits)); [print("  ", h) for h in sorted(set(hits))]
    assert not hits, f"{kind}: {len(hits)} coplanar overlapping face pairs"
    lo, hi = info["interior"]; X1 = info["front"]
    rep = dict(kind=kind, pieces=len(SOLIDS), size_m=info["size"], interior_m=[tuple(lo), tuple(hi)], doorway_m=info["door"],
               coplanar_pairs=0, closed=True)
    figs = []
    if kind == "dive":
        tiers = [("Wetsuit", "Teal"), ("Freediver", "Red"), ("Scuba", "Yellow"), ("TechDiver", "Orange"), ("Rebreather", "Teal")]
        for (t, c), s in zip(tiers, info["stands"]):
            figs.append(suit_figure(t, c, s, 0, mannequin=True, arms=74))
        vendor = suit_figure("Wetsuit", "Orange", (4.9, 3.5, 0.0), -90)
    else:
        vendor = pitcrew((5.3, 3.85, 0.0), -90)
    # the shop mesh
    path, tris, mats = export(kind, SOLIDS); rep.update(fbx=path, triangles=tris, materials=mats)
    if figs:
        p2, t2 = export_mannequins(figs); rep.update(mannequins_fbx=p2, mannequins_triangles=t2)
    interior_lights(lo, hi, 90 if kind == "dive" else 110)
    shots = []
    if RENDER:
        cx = info["size"][0] / 2
        sil = silhouette((X1 + 1.6, -2.2 if kind == "dive" else -4.0, 0.0), 180)
        shots.append(shoot(sc, cam, os.path.join(REN, f"shop_{kind}_exterior.png"), (X1 + 11.5, 10.5, 3.6), (cx + 0.5, 0, 1.9), 28))
        shots.append(shoot(sc, cam, os.path.join(REN, f"shop_{kind}_front.png"), (X1 + 14.0, 0.0, 2.2), (X1, 0, 2.2), 30))
        for p in sil: bpy.data.objects.remove(p)
        sil = silhouette((3.3, -0.8, 0.0), 160) if kind == "dive" else silhouette((2.2, -0.6, 0.0), 30)
        door_y = (info["door"][0] + info["door"][1]) / 2
        if kind == "dive":
            shots.append(shoot(sc, cam, os.path.join(REN, "shop_dive_interior.png"), (X1 - 0.15, door_y - 0.8, 1.65), (0.0, door_y + 1.6, 1.35), 16, -0.5))
        else:
            shots.append(shoot(sc, cam, os.path.join(REN, "shop_fishing_interior.png"), (X1 - 0.15, info["door"][0] + 0.4, 1.65), (0.6, 1.4, 1.3), 16, -0.5))
        for p in sil: bpy.data.objects.remove(p)
        if kind == "dive":
            sil = silhouette((1.5, -1.72, 0.0), 20)
            shots.append(shoot(sc, cam, os.path.join(REN, "shop_dive_closeup.png"), (4.4, -0.6, 1.55), (0.7, -1.2, 1.15), 24, -0.4))
        else:
            sil = silhouette((3.1, -2.7, 0.0), 60)
            shots.append(shoot(sc, cam, os.path.join(REN, "shop_fishing_closeup.png"), (5.3, -0.9, 1.75), (3.9, -4.6, 1.35), 20, -0.4))
        rep["renders"] = shots
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f"shop_{kind}.blend"))
    with open(os.path.join(HERE, f"shop_{kind}_report.json"), "w") as f: json.dump(rep, f, indent=1)
    print("REPORT", json.dumps(rep))


if __name__ == "__main__":
    for k in KINDS: run(k)
