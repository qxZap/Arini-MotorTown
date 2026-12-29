"""Arini wildlife: procedural low-poly animals (25 Dec 2026). Nothing usable shipped with the game or the Synty packs the user
owns (dc_work/wildlife/WILDLIFE_DESIGN.md, "Assets"), so the animals are built here, in the faceted Synty look of the island.

Each species = one skeletal mesh, skinned to 14 bones (skin: models.py; 29 Dec 2026), vertex colours, one material, plus three
in-place actions (Walk, Run, Idle) whose stride matches the speed the plugin plays them at (SPECIES[k]["walk"/"run"] cm/s at
rate 1). Built facing +X, metres (UE import: uniform scale 100, like the suits).

  blender -b -P dc_work/wildlife/animals.py -- fbx              -> dc_work/wildlife/fbx/SK_WL_<Name>.fbx (+ actions)
  blender -b -P dc_work/wildlife/animals.py -- render <out_dir> -> wildlife_lineup.png, wildlife_forest.png, wildlife_wetland.png
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); import models
FPS = 30

# L body length, H shoulder height, W body half-width, bh body half-height (m); neck length/angle; head size; colours
SPECIES = {
    "Wolf":  dict(L=1.10, H=0.78, W=0.17, bh=0.20, neck=0.30, nang=30, head=(0.20, 0.10, 0.11), snout=0.16, ears="point", tail=("bushy", 0.45, -50),
                  c=(0.50, 0.50, 0.52), belly=(0.72, 0.70, 0.66), leg=(0.42, 0.42, 0.43), walk=130, run=650, gait_walk=1.0, gait_run=0.55),
    "Fox":   dict(L=0.62, H=0.40, W=0.10, bh=0.11, neck=0.17, nang=35, head=(0.12, 0.065, 0.07), snout=0.11, ears="big", tail=("bushy", 0.42, -30),
                  c=(0.82, 0.38, 0.10), belly=(0.92, 0.88, 0.82), leg=(0.12, 0.08, 0.06), tip=(0.95, 0.95, 0.93), walk=100, run=550, gait_walk=0.8, gait_run=0.4),
    "Bear":  dict(L=1.55, H=1.05, W=0.36, bh=0.36, neck=0.25, nang=10, head=(0.25, 0.17, 0.17), snout=0.14, ears="round", tail=("stub", 0.08, -20),
                  c=(0.40, 0.26, 0.15), belly=(0.32, 0.20, 0.12), leg=(0.29, 0.19, 0.11), muz=(0.56, 0.42, 0.28), walk=110, run=500, gait_walk=1.3, gait_run=0.7, thick=1.6),
    "Deer":  dict(L=1.20, H=1.05, W=0.17, bh=0.20, neck=0.45, nang=55, head=(0.19, 0.08, 0.09), snout=0.12, ears="long", tail=("short", 0.12, -60),
                  c=(0.55, 0.37, 0.21), belly=(0.85, 0.80, 0.72), leg=(0.45, 0.30, 0.17), antlers=True, walk=120, run=900, gait_walk=1.1, gait_run=0.5, thick=0.9),
    "Horse": dict(L=1.70, H=1.55, W=0.27, bh=0.32, neck=0.70, nang=50, head=(0.32, 0.11, 0.14), snout=0.18, ears="long", tail=("long", 0.65, -75),
                  c=(0.45, 0.24, 0.11), belly=(0.42, 0.22, 0.10), leg=(0.18, 0.11, 0.06), mane=(0.10, 0.07, 0.05), walk=160, run=1100, gait_walk=1.2, gait_run=0.6, thick=0.85),
    "Tiger": dict(L=1.70, H=0.95, W=0.24, bh=0.24, neck=0.28, nang=15, head=(0.22, 0.14, 0.14), snout=0.11, ears="round", tail=("long", 0.85, -35),
                  c=(0.88, 0.45, 0.10), belly=(0.95, 0.92, 0.85), leg=(0.86, 0.44, 0.12), stripes=(0.06, 0.05, 0.04), walk=120, run=800, gait_walk=1.3, gait_run=0.55, thick=1.3),
    "Boar":  dict(L=1.10, H=0.75, W=0.22, bh=0.26, neck=0.12, nang=-5, head=(0.24, 0.12, 0.14), snout=0.14, ears="point", tail=("stub", 0.10, -70),
                  c=(0.37, 0.29, 0.23), belly=(0.44, 0.36, 0.29), leg=(0.22, 0.17, 0.14), tusks=True, walk=110, run=600, gait_walk=0.9, gait_run=0.45, thick=1.3),
}

# ---------------------------------------------------------------------------------------------- bones (unchanged since 25 Dec: the clips and the plugin's gait table hang on them); the skin itself is models.py
def build(name, coat=""):
    S = SPECIES[name]; L, H, W, bh = S["L"], S["H"], S["W"], S["bh"]
    zc = H - bh * 0.85                                           # body centre
    bones = {"root": ((0, 0, 0), (0.3, 0, 0), None), "spine": ((-L * 0.45, 0, zc), (L * 0.45, 0, zc), "root")}
    na = math.radians(S["nang"]); n0 = Vector((L * 0.40, 0, zc + bh * 0.35)); n1 = n0 + Vector((math.cos(na), 0, math.sin(na))) * S["neck"]
    hd = Vector((math.cos(na * 0.2 - 0.25), 0, math.sin(na * 0.2 - 0.25)))   # head points forward and a bit down
    if name == "Horse": hd = Vector((0.55, 0, -0.83))
    bones["neck"] = (tuple(n0), tuple(n1), "spine"); bones["head"] = (tuple(n1), tuple(n1 + hd * (S["head"][0] + S["snout"])), "neck")
    tl, ta = S["tail"][1], math.radians(S["tail"][2]); t0 = Vector((-L * 0.47, 0, zc + bh * 0.45))
    bones["tail"] = (tuple(t0), tuple(t0 + Vector((-math.cos(ta), 0, math.sin(ta))) * tl), "spine")
    for fb, x in (("F", L * 0.33), ("B", -L * 0.33)):            # upper (hip/shoulder -> knee) and lower (knee -> foot) per corner
        for side, y in (("L", W * 0.62), ("R", -W * 0.62)):
            k = f"leg_{fb}{side}"; knee = (x + (0.03 if fb == "F" else -0.05) * H, y, H * 0.42)
            bones[k + "_up"] = ((x, y, zc - bh * 0.15), knee, "spine"); bones[k + "_lo"] = (knee, (x, y, 0.0), k + "_up")
    return models.skin(name, S, bones, coat), bones

# ---------------------------------------------------------------------------------------------- objects, rig, actions
def make_object(name):
    B, bones = build(name)
    me = bpy.data.meshes.new(f"SK_WL_{name}")
    B.bm.to_mesh(me); B.bm.free()
    ob = bpy.data.objects.new(f"SK_WL_{name}", me); bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set("use_smooth", [0] * len(me.polygons))
    names = list(bones)
    for n in names: ob.vertex_groups.new(name=n)
    assert len(B.w) == len(me.vertices); ob["marks"] = {k: list(v) for k, v in B.marks.items()}
    for i, w in enumerate(B.w):   # one bone, or two sharing a joint; vertex order is creation order in to_mesh
        assert abs(sum(w.values()) - 1) < 1e-6
        for bone, v in w.items(): ob.vertex_groups[bone].add([i], v, "REPLACE")
    mat = bpy.data.materials.new(f"M_WL_{name}"); mat.use_nodes = True
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.85
    me.materials.append(mat)
    arm = bpy.data.armatures.new(f"SKEL_WL_{name}"); ao = bpy.data.objects.new(f"Armature_{name}", arm)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT")
    for n in names:
        h, t, p = bones[n]; eb = arm.edit_bones.new(n); eb.head, eb.tail = h, t
        if p: eb.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.parent = ao; md = ob.modifiers.new("Armature", "ARMATURE"); md.object = ao
    return ao, ob, bones

def recolour(ob, coat):
    """the horse in another coat: colours only, the mesh and its weights stay"""
    B, _ = build("Horse", coat); me = bpy.data.meshes.new("coat"); B.bm.to_mesh(me); B.bm.free()
    assert [tuple(p.vertices) for p in me.polygons] == [tuple(p.vertices) for p in ob.data.polygons]
    for a, b in zip(ob.data.color_attributes["Col"].data, me.color_attributes["Col"].data): a.color = b.color
    bpy.data.meshes.remove(me)

def axis_rot(pb, world_axis, deg):
    ax = (pb.bone.matrix_local.to_3x3().inverted() @ Vector(world_axis)).normalized()
    return Quaternion(ax, math.radians(deg))

# natural speeds (m/s) each gait is tuned to; the period follows from the stride the legs can reach (gait() below)
TARGET = {"Wolf": (1.0, 7.0), "Fox": (0.7, 6.0), "Bear": (0.9, 5.0), "Deer": (1.0, 9.0), "Horse": (1.4, 10.0),
          "Tiger": (1.0, 8.0), "Boar": (0.8, 5.0)}
DUTY = {"Walk": 0.62, "Run": 0.32}                 # share of the cycle a foot is on the ground (walk > 0.5, gallop < 0.5)
PHASE = {"Walk": dict(BL=0.0, FL=0.25, BR=0.5, FR=0.75),   # lateral-sequence walk
         "Run": dict(BL=0.0, BR=0.12, FR=0.45, FL=0.57)}   # rotary gallop, one flight per cycle
GAIT = {}                                          # name -> kind -> (period s, ground speed cm/s); the plugin's table

def phi(d):   # angle of an XZ direction from straight down, positive = rotated by +deg about world Y (down -> -X)
    return math.atan2(-d.x, -d.z)

def leg_rest(ao, k):
    up, lo = ao.data.bones[f"leg_{k}_up"], ao.data.bones[f"leg_{k}_lo"]
    return Vector(up.head_local), Vector(up.tail_local), Vector(lo.tail_local)

def ik(hip, foot, L1, L2, front):
    """planar two-bone IK in XZ; returns (phi upper, phi lower). Knees keep their rest side (front ahead, hind behind)."""
    d = Vector((foot.x - hip.x, 0, foot.z - hip.z)); dl = max(abs(L1 - L2) + 1e-4, min(d.length, (L1 + L2) * 0.999))
    A = math.acos(max(-1.0, min(1.0, (L1 * L1 + dl * dl - L2 * L2) / (2 * L1 * dl))))
    pu = phi(d) + (-A if front else A)
    knee = hip + Vector((-math.sin(pu), 0, -math.cos(pu))) * L1
    return pu, phi(Vector((foot.x - knee.x, 0, foot.z - knee.z)))

def gait(ao, name, kind):
    """stride the legs can reach with a small crouch, then the period that gives TARGET speed at that stride"""
    S = SPECIES[name]; tightest = 1e9
    for k in ("FL", "BL"):
        hip, knee, foot = leg_rest(ao, k)
        Lt = (knee - hip).length + (foot - knee).length
        crouch, bob = (0.10, 0.012) if kind == "Walk" else (0.13, 0.04)
        h = hip.z - (crouch + bob) * S["H"]
        reach = math.sqrt(max(0.0, (0.97 * Lt) ** 2 - h * h)) - abs(foot.x - hip.x)
        tightest = min(tightest, reach)
    stride = 2 * tightest * 0.95
    v = TARGET[name][0 if kind == "Walk" else 1]
    T = stride / (DUTY[kind] * v)
    T = max(0.45, min(1.6, T)) if kind == "Walk" else max(0.30, min(0.85, T))
    return stride, T, stride / (DUTY[kind] * T)

def add_action(ao, name, kind):
    S = SPECIES[name]
    act = bpy.data.actions.new(f"A_WL_{name}_{kind}"); ao.animation_data_create(); ao.animation_data.action = act
    pbs = ao.pose.bones
    for pb in pbs: pb.rotation_mode = "QUATERNION"
    if kind == "Idle":
        period = 3.0; n = round(period * FPS)
        for fr in range(n + 1):
            t = fr / n; w = 2 * math.pi * t
            for k in ("FL", "FR", "BL", "BR"):   # legs keyed straight, so nothing left over from another clip shows
                for part in ("up", "lo"):
                    pb = pbs[f"leg_{k}_{part}"]; pb.rotation_quaternion = Quaternion(); pb.keyframe_insert("rotation_quaternion", frame=fr + 1)
            sp, hd, nk, tl = pbs["spine"], pbs["head"], pbs["neck"], pbs["tail"]
            graze = name in ("Deer", "Horse", "Boar")
            nk.rotation_quaternion = axis_rot(nk, (0, 1, 0), (35 if graze else 8) * (0.5 - 0.5 * math.cos(w)))
            hd.rotation_quaternion = axis_rot(hd, (0, 0, 1), 18 * math.sin(w * 2))
            sp.rotation_quaternion = Quaternion()
            sp.location = sp.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 0.004 * S["H"] * math.sin(w * 2)))   # breathing
            tl.rotation_quaternion = axis_rot(tl, (0, 0, 1), 15 * math.sin(w * 4))
            for pb in (sp, hd, nk, tl):
                pb.keyframe_insert("rotation_quaternion", frame=fr + 1); pb.keyframe_insert("location", frame=fr + 1)
        GAIT.setdefault(name, {})[kind] = (period, 0.0)
        return act
    stride, period, v = gait(ao, name, kind)
    n = max(10, round(period * FPS)); period = n / FPS; v = stride / (DUTY[kind] * period)
    GAIT.setdefault(name, {})[kind] = (period, v * 100)
    D = DUTY[kind]; run = kind == "Run"
    crouch = (0.10 if not run else 0.13) * S["H"]
    lift = (0.10 if not run else 0.22) * S["H"]
    spine_head = Vector(ao.data.bones["spine"].head_local)
    rest = {k: leg_rest(ao, k) for k in PHASE[kind]}
    for fr in range(n + 1):
        t = fr / n; w = 2 * math.pi * t
        # body: walk bobs twice a cycle; the gallop rises in its flight (after the front pair) and flexes the spine
        bob = -crouch + (0.012 * S["H"] * math.cos(2 * w) if not run else 0.04 * S["H"] * math.sin(w - 2 * math.pi * 0.75))
        psi = 0.0 if not run else math.radians(5) * math.sin(w - 2 * math.pi * 0.3)
        sp = pbs["spine"]
        sp.location = sp.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, bob))
        sp.rotation_quaternion = axis_rot(sp, (0, 1, 0), math.degrees(psi))
        for k, p in PHASE[kind].items():
            hip0, knee0, foot0 = rest[k]
            L1, L2 = (knee0 - hip0).length, (foot0 - knee0).length
            r = hip0 - spine_head   # the hip turns with the spine's pitch about its head, then bobs
            hip = spine_head + Vector((r.x * math.cos(psi) + r.z * math.sin(psi), r.y, -r.x * math.sin(psi) + r.z * math.cos(psi))) + Vector((0, 0, bob))
            u = (t - p) % 1.0
            cx = foot0.x
            if u < D:      # stance: the foot slides back along the ground at the ground speed (in-place clip)
                fx, fz = cx + stride / 2 - stride * (u / D), foot0.z
            else:          # swing: up and forward in an arc
                q = (u - D) / (1 - D)
                fx, fz = cx - stride / 2 + stride * (1 - math.cos(math.pi * q)) / 2, foot0.z + lift * math.sin(math.pi * q)
            pu, pl = ik(hip, Vector((fx, 0, fz)), L1, L2, k[0] == "F")
            pu0, pl0 = phi(knee0 - hip0), phi(foot0 - knee0)
            up, lo = pbs[f"leg_{k}_up"], pbs[f"leg_{k}_lo"]
            du = pu - pu0 - psi      # the upper bone's rotation relative to the (pitched) spine
            up.rotation_quaternion = axis_rot(up, (0, 1, 0), math.degrees(du))
            lo.rotation_quaternion = axis_rot(lo, (0, 1, 0), math.degrees((pl - pl0) - (pu - pu0)))
            up.keyframe_insert("rotation_quaternion", frame=fr + 1); lo.keyframe_insert("rotation_quaternion", frame=fr + 1)
        nk, hd, tl = pbs["neck"], pbs["head"], pbs["tail"]
        nk.rotation_quaternion = axis_rot(nk, (0, 1, 0), (3 if not run else 7) * math.sin(2 * w + 1) - math.degrees(psi))
        hd.rotation_quaternion = axis_rot(hd, (0, 1, 0), (2 if not run else 4) * math.sin(2 * w + 2))
        tl.rotation_quaternion = axis_rot(tl, (0, 0, 1), (10 if not run else 6) * math.sin(w)) @ axis_rot(tl, (0, 1, 0), (0 if not run else -12))
        for pb in (sp, hd, nk, tl):
            pb.keyframe_insert("rotation_quaternion", frame=fr + 1); pb.keyframe_insert("location", frame=fr + 1)
    return act

def write_gait_inc(path):
    """the plugin's clip speeds (cm/s at rate 1) and periods, from the clips just built"""
    rows = [f'    {{"{nm}", {g["Walk"][1]:.1f}f, {g["Run"][1]:.1f}f}},' for nm, g in GAIT.items()]
    open(path, "w").write("// generated by dc_work/wildlife/animals.py -- clip ground speed (cm/s at rate 1): walk, run\n"
                          "struct GaitRow { const char* key; float walk, run; };\nstatic const GaitRow kGait[] = {\n" + "\n".join(rows) + "\n};\n")

def build_all(names=None):
    out = {}
    for nm in names or SPECIES:
        ao, ob, bones = make_object(nm)
        acts = {k: add_action(ao, nm, k) for k in ("Walk", "Run", "Idle")}
        out[nm] = (ao, ob, acts)
    return out

def export_fbx(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    GAIT.clear()
    bpy.context.scene.render.fps = FPS
    built = build_all()
    for nm, (ao, ob, acts) in built.items():
        for o in bpy.context.scene.objects: o.select_set(False)
        ao.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ao
        ao.animation_data.action = acts["Walk"]
        bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, f"SK_WL_{nm}.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                                 add_leaf_bones=False, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", colors_type="SRGB",
                                 bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True)
        if nm == "Horse":   # the other coats: the same mesh and bones, other colours
            keep = [tuple(c.color) for c in ob.data.color_attributes["Col"].data]
            for coat in filter(None, models.COATS):
                recolour(ob, coat)
                bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, f"SK_WL_Horse_{coat}.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                                         apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", colors_type="SRGB", bake_anim=False)
            for c, v in zip(ob.data.color_attributes["Col"].data, keep): c.color = v
        for k, a in acts.items():   # one FBX per action too: UE imports each as an AnimSequence on the mesh's skeleton
            ao.animation_data.action = a
            sc = bpy.context.scene   # the export takes the SCENE's range: Blender's default 1-250 at 24 fps gave 10.4 s clips
            sc.render.fps = FPS; sc.frame_start, sc.frame_end = int(a.frame_range[0]), int(a.frame_range[1])
            bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, f"A_WL_{nm}_{k}.fbx"), use_selection=True, object_types={"ARMATURE"},
                                     add_leaf_bones=False, apply_scale_options="FBX_SCALE_UNITS", bake_anim=True,
                                     bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        print(f"{nm}: {tris} tris, {len(ao.data.bones)} bones")
    inc = os.path.join(os.path.dirname(os.path.dirname(HERE)), "mt_loader", "plugins", "wildlife_gait.inc")
    write_gait_inc(inc)
    for nm, g in GAIT.items():
        print(f"GAIT {nm}: walk {g['Walk'][1]:.0f} cm/s every {g['Walk'][0]:.2f} s, run {g['Run'][1]:.0f} cm/s every {g['Run'][0]:.2f} s")

# ---------------------------------------------------------------------------------------------- preview scenes
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

def flat_mat(name, rgb, rough=0.9, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m

def lowpoly(kind, loc, scale, mat, rot=0, seed=0, **kw):
    bm = bmesh.new()
    if kind == "cone": bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get("seg", 7), radius1=1, radius2=kw.get("r2", 0), depth=1)
    elif kind == "ico": bmesh.ops.create_icosphere(bm, subdivisions=kw.get("sub", 1), radius=1)
    elif kind == "cyl": bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get("seg", 6), radius1=1, radius2=kw.get("r2", 0.8), depth=1)
    rnd = random.Random(seed)
    for v in bm.verts: v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * kw.get("j", 0.06)
    me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(kind, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.scale = scale; o.rotation_euler = (0, 0, rot); me.materials.append(mat)
    return o

def ground_h(x, y):
    return 0.6 * math.sin(x * 0.09) * math.cos(y * 0.07) + 0.3 * math.sin(x * 0.23 + y * 0.17)

def terrain(size, mat, pond=None):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=size)
    g = bpy.context.active_object
    for v in g.data.vertices:
        z = ground_h(v.co.x, v.co.y)
        if pond:
            d = math.hypot(v.co.x - pond[0], v.co.y - pond[1]) / pond[2]
            if d < 1.3: z = z * min(1, max(0, d - 0.3)) - 0.6 * max(0, 1 - d)
        v.co.z = z
    g.data.materials.append(mat)
    return g

CAMS = ((-6, -10), (-16, -14))   # the forest and wetland camera spots: no tree right in front of the lens
def tree(x, y, s, m_trunk, m_leaf, snow=False, seed=0):
    if any(math.hypot(x - cx, y - cy) < 7 for cx, cy in CAMS): return
    z = ground_h(x, y)
    lowpoly("cyl", (x, y, z + 1.2 * s), (0.18 * s, 0.18 * s, 2.6 * s), m_trunk, seed=seed, j=0.01)
    for k in range(3):
        lowpoly("cone", (x, y, z + (2.2 + k * 1.5) * s), ((1.9 - 0.5 * k) * s, (1.9 - 0.5 * k) * s, 2.4 * s), m_leaf, rot=seed + k, seed=seed * 7 + k, j=0.08)

def place(built, name, act, frame, x, y, yaw, scale=1.0):
    ao, ob, acts = built[name]
    # a copy per placement (the same species can appear several times)
    ao2 = ao.copy(); ao2.data = ao.data; bpy.context.scene.collection.objects.link(ao2)
    ob2 = ob.copy(); bpy.context.scene.collection.objects.link(ob2); ob2.parent = ao2; ob2.modifiers["Armature"].object = ao2
    ob2.hide_render = False   # the source is hidden
    ao2.animation_data_create(); ao2.animation_data.action = acts[act]
    ao2["frame"] = frame
    ao2.location = (x, y, ground_h(x, y)); ao2.rotation_euler = (0, 0, math.radians(yaw)); ao2.scale = (scale,) * 3
    return ao2

def pose_still(ao2):
    """freeze ao2's action at its own frame (so several copies show different phases in one render)"""
    act = ao2.animation_data.action; f = ao2["frame"]
    for pb in ao2.pose.bones:
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
        for i in range(4):
            fc = act.fcurves.find(f'pose.bones["{pb.name}"].rotation_quaternion', index=i)
            if fc: pb.rotation_quaternion[i] = fc.evaluate(f)
        for i in range(3):
            fc = act.fcurves.find(f'pose.bones["{pb.name}"].location', index=i)
            if fc: pb.location[i] = fc.evaluate(f)
    ao2.animation_data.action = None

def setup_render(path, cam_loc, cam_look, lens=35, mist=0.0, sun=(50, 0, 35), res=(1920, 1080)):
    sc = bpy.context.scene
    try: sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        try: sc.render.engine = "BLENDER_EEVEE"
        except TypeError: sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path
    if not sc.world: sc.world = bpy.data.worlds.new("W")
    w = sc.world; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (0.55, 0.68, 0.85, 1); bg.inputs[1].default_value = 0.8
    if mist > 0:   # ground mist: a volume box hugging the ground
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.0)); box = bpy.context.active_object; box.scale = (120, 120, 2.4)
        m = bpy.data.materials.new("Mist"); m.use_nodes = True; nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
        v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = mist; v.inputs["Color"].default_value = (0.9, 0.93, 0.95, 1)
        nt.links.new(v.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Volume"]); box.data.materials.append(m)
    sd = bpy.data.lights.new("Sun", "SUN"); sd.energy = 3.5; so = bpy.data.objects.new("Sun", sd); sc.collection.objects.link(so)
    so.rotation_euler = tuple(math.radians(a) for a in sun)
    cd = bpy.data.cameras.new("Cam"); cd.lens = lens; co = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(co)
    co.location = cam_loc; d = Vector(cam_look) - Vector(cam_loc); co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    try: sc.view_settings.view_transform = "AgX"
    except TypeError: pass

def render_scenes(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    rnd = random.Random(7)
    def fresh():
        clear()
        for d in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.actions, bpy.data.lights, bpy.data.cameras):
            for x in list(d): d.remove(x)
        return build_all()
    # 1) lineup on a forest clearing, every species walking side by side
    built = fresh()
    mg, mt, ml = flat_mat("G", (0.20, 0.32, 0.10)), flat_mat("T", (0.22, 0.14, 0.08)), flat_mat("L", (0.10, 0.28, 0.10))
    for nm, (ao, ob, a) in built.items(): ao.location.z = -100; ob.hide_render = True   # sources hidden
    terrain(140, mg)
    names = list(SPECIES); xs = 0.0; copies = []
    for i, nm in enumerate(["Fox", "Wolf", "Boar", "Deer", "Tiger", "Bear", "Horse"]):
        xs += 0.7
        xs += SPECIES[nm]["L"] * 0.6
        copies.append(place(built, nm, "Walk", 1 + i * 3, xs, 0, 0)); xs += SPECIES[nm]["L"] * 0.6
    for k in range(60):
        x, y = rnd.uniform(-35, 35), rnd.uniform(-30, 45)
        if -4 < x < 18 and -14 < y < 6: continue
        tree(x, y, rnd.uniform(0.8, 1.4), mt, ml, seed=k)
    for c in copies: pose_still(c)
    setup_render(os.path.join(out_dir, "wildlife_lineup.png"), (xs / 2, -13.5, 1.6), (xs / 2, 0, 0.8), lens=26)
    bpy.ops.render.render(write_still=True)
    # 2) forest: a wolf pack stalking a deer herd, a bear by the trees
    built = fresh()
    mg, mt, ml = flat_mat("G", (0.17, 0.28, 0.09)), flat_mat("T", (0.2, 0.12, 0.07)), flat_mat("L", (0.08, 0.24, 0.09))
    for nm, (ao, ob, a) in built.items(): ao.location.z = -100; ob.hide_render = True
    terrain(160, mg); copies = []
    for k, (x, y, yw) in enumerate(((2, -3, 20), (3.5, -1.2, 15), (1.2, -0.5, 30), (4.8, -3.8, 10))):
        copies.append(place(built, "Wolf", "Walk", 1 + 7 * k, x, y, yw))
    for k, (x, y, yw) in enumerate(((12, 2, 200), (13.5, 4, 190), (11.2, 5.2, 230), (14, 0.5, 170))):
        copies.append(place(built, "Deer", "Idle" if k % 2 else "Walk", 1 + 20 * k, x, y, yw))
    copies.append(place(built, "Bear", "Walk", 9, 6, 9, 250)); copies.append(place(built, "Fox", "Idle", 30, -1, 4, 70))
    for k in range(140):
        x, y = rnd.uniform(-40, 50), rnd.uniform(-40, 50)
        if -4 < x < 17 and -6 < y < 7: continue
        tree(x, y, rnd.uniform(0.9, 1.6), mt, ml, seed=100 + k)
    for c in copies: pose_still(c)
    setup_render(os.path.join(out_dir, "wildlife_forest.png"), (-6, -10, 2.2), (8, 2, 0.8), lens=26, mist=0.03, sun=(55, 0, 140))
    bpy.ops.render.render(write_still=True)
    # 3) wetland: pond with reeds and mist; horses grazing, a tiger at the edge, boars in the mud
    built = fresh()
    mg, mt, ml = flat_mat("G", (0.24, 0.32, 0.12)), flat_mat("T", (0.2, 0.12, 0.07)), flat_mat("L", (0.12, 0.30, 0.10))
    mw, mr, mm = flat_mat("Water", (0.08, 0.16, 0.18), rough=0.05), flat_mat("Reed", (0.45, 0.48, 0.20)), flat_mat("Mud", (0.18, 0.13, 0.08))
    for nm, (ao, ob, a) in built.items(): ao.location.z = -100; ob.hide_render = True
    terrain(160, mg, pond=(6, 3, 9))
    bpy.ops.mesh.primitive_circle_add(vertices=24, radius=8.6, fill_type="NGON", location=(6, 3, -0.25)); bpy.context.active_object.data.materials.append(mw)
    for k in range(260):   # reeds round the waterline
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(7.0, 10.2)
        x, y = 6 + r * math.cos(a), 3 + r * math.sin(a)
        lowpoly("cone", (x, y, ground_h(x, y) * 0.3 - 0.1), (0.07, 0.07, rnd.uniform(1.0, 1.8)), mr, seed=k, j=0.01, seg=4)
    for k in range(8):
        x, y = rnd.uniform(-8, 0), rnd.uniform(-8, -2); lowpoly("ico", (x, y, ground_h(x, y) - 0.15), (1.4, 1.0, 0.2), mm, seed=k)
    copies = [place(built, "Horse", "Idle", 1 + 30 * k, x, y, yw) for k, (x, y, yw) in enumerate(((-6, 10, 300), (-3.5, 12, 280), (-8, 13.5, 320)))]
    copies += [place(built, "Boar", "Idle" if k else "Walk", 10 + 25 * k, x, y, yw) for k, (x, y, yw) in enumerate(((-4, -5, 40), (-2.5, -6.5, 80), (-5.6, -3.4, 10)))]
    copies.append(place(built, "Tiger", "Walk", 12, 17, -4, 140)); copies.append(place(built, "Fox", "Walk", 4, 0, 5, 30))
    for k in range(90):
        x, y = rnd.uniform(-40, 50), rnd.uniform(-35, 50)
        if math.hypot(x - 6, y - 3) < 16 or (-12 < x < 0 and -10 < y < 16): continue
        tree(x, y, rnd.uniform(0.9, 1.5), mt, ml, seed=300 + k)
    for c in copies: pose_still(c)
    setup_render(os.path.join(out_dir, "wildlife_wetland.png"), (-16, -14, 3.0), (4, 3, 0.2), lens=24, mist=0.035, sun=(70, 0, 200))
    bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    clear()
    if argv and argv[0] == "fbx": export_fbx(os.path.join(HERE, "fbx"))
    elif argv and argv[0] == "render": render_scenes(argv[1] if len(argv) > 1 else os.path.join(HERE, "renders"))
    else: print(__doc__)
