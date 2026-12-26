"""Game export of the fishing assets (20 Dec 2026, after the user's OK on showreel v5).

blender -b --python fish_export.py -- <out dir>
  <out>/SM_BT_*.fbx          static meshes, per-face colours baked into vertex colours (material slot = role), UVs
  <out>/SK_BT_TrawlNet.fbx   the skinned net the plugin poses bone by bone (fishing.hpp netShow)
  <out>/export.json          sizes / tris / bones

SK_BT_TrawlNet: origin = the headline's middle (on the surface), rest pose = the spread net (fish_models arc, doors,
cod end). Bones: H0..H12 headline (floats 100% on theirs, rope between them), F0..F12 footrope (+ rubber discs),
D0/D1 doors, W0 the warps' top at the hook, C0..C3 the cod end; every vertex weighted only to these (the plugin poses
all of them, so nothing is left behind at the actor). Every piece a closed solid (asserted).
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fish_models as fm

OUT = sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
U = fm.U
SPREAD_W, SPREAD_FWD, FOOT_Z = 7.2, 1.6, -2.3
NH = 13
DOORS = [(4.4, -3.9, -1.4), (4.4, 3.9, -1.4)]
HOOK = (10.0, 0.0, 4.0)                      # W0's rest: roughly where the hook block is when the net is out
CT = [0.55, 0.70, 0.85, 1.0]
info = {}


def arc(u):
    a = math.pi * (u - 0.5)
    return SPREAD_FWD * (1 - math.cos(a)), (SPREAD_W / 2) * math.sin(a)


def bone_pos():
    b = {}
    for i in range(NH):
        x, y = arc(i / (NH - 1))
        b[f"H{i}"] = (x, y, 0.0)
        b[f"F{i}"] = (0.85 * x, 0.85 * y, FOOT_Z)
    b["D0"], b["D1"], b["W0"] = DOORS[0], DOORS[1], HOOK
    for i, t in enumerate(CT):
        b[f"C{i}"] = (-7.0 * t, 0.0, -1.1 - 1.6 * t)
    return b


BONES = bone_pos()


class Skin:
    """Vertices with bone weights, faces with a material, built piece by piece (each piece closed)."""
    def __init__(self):
        self.v, self.w, self.f, self.fm, self.uv = [], [], [], [], []
        self.mats = []

    def mat(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def add_v(self, p, weights, uv=(0, 0)):
        self.v.append(Vector(p)); self.w.append(weights); self.uv.append(uv)
        return len(self.v) - 1

    def face(self, idx, m):
        self.f.append(tuple(idx)); self.fm.append(self.mat(m))

    def tube(self, pts, wts, r, m, seg=8):
        """a closed tube through pts (UE metres), each ring weighted wts[i]."""
        rings = []
        for i, p in enumerate(pts):
            d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            q = d.to_track_quat("Z", "Y")
            rings.append([self.add_v(Vector(p) + q @ Vector((math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r, 0)),
                                     wts[i]) for k in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for k in range(seg):
                self.face((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]), m)
        self.face(rings[0][::-1], m); self.face(rings[-1], m)

    def blob(self, c, s, weights, m, seg=10):
        """a closed ellipsoid at c (UE metres), half sizes s."""
        rings = []
        top = self.add_v((c[0], c[1], c[2] + s[2]), weights); bot = self.add_v((c[0], c[1], c[2] - s[2]), weights)
        nr = seg // 2
        for j in range(1, nr):
            th = math.pi * j / nr
            rings.append([self.add_v((c[0] + s[0] * math.sin(th) * math.cos(2 * math.pi * k / seg),
                                      c[1] + s[1] * math.sin(th) * math.sin(2 * math.pi * k / seg),
                                      c[2] + s[2] * math.cos(th)), weights) for k in range(seg)])
        for k in range(seg):
            self.face((top, rings[0][k], rings[0][(k + 1) % seg]), m)
            self.face((bot, rings[-1][(k + 1) % seg], rings[-1][k]), m)
        for a, b in zip(rings, rings[1:]):
            for k in range(seg):
                self.face((a[k], b[k], b[(k + 1) % seg], a[(k + 1) % seg]), m)

    def box(self, c, s, weights, m, yaw=0.0):
        R = Matrix.Rotation(yaw, 3, "Z")
        idx = [self.add_v(Vector(c) + R @ Vector((sx * s[0] / 2, sy * s[1] / 2, sz * s[2] / 2)), weights)
               for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([idx[i] for i in q], m)


def edge_bones(u, top):
    fu = u * (NH - 1); i0 = min(NH - 2, int(fu)); t = fu - i0
    p = "H" if top else "F"
    return {f"{p}{i0}": 1 - t, f"{p}{i0 + 1}": t}


def cod_bones(t):
    c = max(0.0, min(3.0, (t - CT[0]) / (CT[1] - CT[0])))
    i0 = min(2, int(c)); f = c - i0
    return {f"C{i0}": 1 - f, f"C{i0 + 1}": f}


def mix(a, wa, b, wb):
    out = {}
    for d, k in ((a, wa), (b, wb)):
        for n, w in d.items():
            if w * k > 1e-4: out[n] = out.get(n, 0) + w * k
    s = sum(out.values()); return {n: w / s for n, w in out.items()}


def netting(sk, seg=32, nr=22, thick=0.03):
    """the netting: one closed thin shell from the spread edge (ring 0) back to the closed cod end."""
    rings = []
    for skin in (0, 1):
        R = []
        for j in range(nr):
            t = j / (nr - 1)
            x, ry, rz, cz = fm.net_ring(t)
            we = (1 - t / 0.35) ** 2 if t < 0.35 else 0.0
            ring = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                top = math.sin(a) >= 0
                u = 0.5 - 0.5 * math.cos(a)
                ex, ey = arc(u)
                e = Vector((ex, ey, 0.0)) if top else Vector((0.85 * ex, 0.85 * ey, FOOT_Z))
                e.x -= 7.0 * t
                fpt = Vector((x, math.cos(a) * ry, cz + math.sin(a) * rz))
                p = fpt.lerp(e, we)
                if skin:                                          # the inner skin, thick inward toward the axis
                    axis = Vector((p.x, 0, cz))
                    p = p + (axis - p).normalized() * thick
                w = mix(edge_bones(u, top), we, cod_bones(t), 1 - we)
                ring.append(sk.add_v(U(*p), w, (a * 1.9 / 0.25, x / 0.25)))
            R.append(ring)
        rings.append(R)
    out, inn = rings
    for R, flip in ((out, False), (inn, True)):
        for a, b in zip(R, R[1:]):
            for k in range(seg):
                q = (a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])
                sk.face(q[::-1] if flip else q, "Net")
    for k in range(seg):                                          # the mouth's lip joins outer and inner
        sk.face((out[0][(k + 1) % seg], out[0][k], inn[0][k], inn[0][(k + 1) % seg]), "Net")
    sk.face(out[-1], "Net"); sk.face(inn[-1][::-1], "Net")       # cod end caps


def build_net():
    sk = Skin()
    netting(sk)
    B = {n: U(*p) for n, p in BONES.items()}
    for i in range(NH):                                           # floats on the headline
        sk.blob(B[f"H{i}"], (0.12, 0.12, 0.10), {f"H{i}": 1.0}, "Float")
    def rope(prefix, r, m, sub=4):
        pts, wts = [], []
        for i in range(NH - 1):
            for s in range(sub):
                t = s / sub
                pts.append(B[f"{prefix}{i}"].lerp(B[f"{prefix}{i + 1}"], t)); wts.append({f"{prefix}{i}": 1 - t, f"{prefix}{i + 1}": t})
        pts.append(B[f"{prefix}{NH - 1}"]); wts.append({f"{prefix}{NH - 1}": 1.0})
        sk.tube(pts, wts, r, m)
    rope("H", 0.014, "Steel"); rope("F", 0.045, "Rubber")
    for i in range(NH):                                           # rubber discs on the footrope
        sk.box(B[f"F{i}"], (0.10, 0.24, 0.24), {f"F{i}": 1.0}, "Rubber")
    def line(a, b, r, n=8):
        pts = [B[a].lerp(B[b], k / n) for k in range(n + 1)]
        sk.tube(pts, [{a: 1 - k / n, b: k / n} for k in range(n + 1)], r, "Steel", seg=6)
    for d, h, f in (("D0", "H0", "F0"), ("D1", f"H{NH - 1}", f"F{NH - 1}")):
        sk.box(B[d], (0.9, 0.10, 0.65), {d: 1.0}, "Rubber", yaw=math.radians(18 if d == "D0" else -18))
        line(d, h, 0.016); line(d, f, 0.016); line("W0", d, 0.022, n=12)
    return sk


def make_skinned(sk, name):
    arm_data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    root = arm_data.edit_bones.new("Root"); root.head = (0, 0, 0); root.tail = (0, 0, 0.3)
    for n, p in BONES.items():
        b = arm_data.edit_bones.new(n); b.head = U(*p); b.tail = U(*p) + Vector((0, 0, 0.2)); b.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in sk.v], [], sk.f)
    for m in sk.mats:
        me.materials.append(fm.mat(m) if m in fm.COLORS else bpy.data.materials.new(m))
    for p, mi in zip(me.polygons, sk.fm): p.material_index = mi
    uvl = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li, vi in zip(p.loop_indices, p.vertices): uvl.data[li].uv = sk.uv[vi]
    bm = bmesh.new(); bm.from_mesh(me)
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    assert not bad, f"{name}: {len(bad)} open edges"
    bm.free()
    for p in me.polygons: p.use_smooth = False
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    groups = {}
    for vi, w in enumerate(sk.w):
        for n, x in w.items():
            g = groups.get(n) or o.vertex_groups.new(name=n); groups[n] = g
            g.add([vi], x, "REPLACE")
    assert all(any(True for _ in [0]) for _ in sk.w) and all(sk.w), "a vertex without weights"
    o.parent = arm
    mod = o.modifiers.new("Armature", "ARMATURE"); mod.object = arm
    bake_colours(o)
    return arm, o


def bake_colours(o):
    """per-face material colour -> a vertex-colour layer (the game material reads vertex colour); fish stay white."""
    me = o.data
    ca = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    for p in me.polygons:
        m = me.materials[p.material_index]
        c = fm.COLORS.get(m.name.split(".")[0], (1, 1, 1, 1)) if m else (1, 1, 1, 1)
        for li in p.loop_indices: ca.data[li].color = c


def uv_all(o, net_scale=0.6):   # 21 Dec AC: 30 cm meshes (was 12 cm: sub-pixel twine at 10 m)
    """box-projected UVs for every face but the pack fish (they keep their palette UVs); the Net faces tile the mask
    every net_scale m."""
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    fish = {i for i, m in enumerate(o.data.materials) if m and m.name.startswith("FishPalette")}
    for p in o.data.polygons: p.select = p.material_index not in fish
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.uv.cube_project(cube_size=net_scale, correct_aspect=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def export(objs, name, armature=False):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
                             object_types={"ARMATURE", "MESH"} if armature else {"MESH"},
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="NULL",
                             use_armature_deform_only=False)


if __name__ == "__main__" and "bpy" in sys.modules and bpy.app.background:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    statics = [f().finish() for f in (fm.crane_base, fm.crane_slew, fm.crane_s1, fm.crane_s2, fm.crane_s3,
                                      fm.bag_stowed, fm.hook_block, fm.net_float, fm.wire, fm.net_deployed,
                                      fm.hoist_wire, fm.gauge_needle, fm.roll_drum, fm.roll_wrap)]
    statics += [fm.sack_cargo(r) for r in fm.REGIONS]
    import crane_big                      # 23 Dec c: the big crane's own arm (SM_BT_NetCrane*Big)
    statics += crane_big.parts(fm)
    for o in statics:
        if not o.data.color_attributes: bake_colours(o)
        uv_all(o)
        export([o], o.name)
        info[o.name] = fm.stats(o)
        print("FISHEXPORT", o.name, info[o.name])
    arm, net = make_skinned(build_net(), "SK_BT_TrawlNet")
    export([arm, net], "SK_BT_TrawlNet", armature=True)
    info["SK_BT_TrawlNet"] = {"tris": sum(len(p.vertices) - 2 for p in net.data.polygons), "bones": ["Root"] + list(BONES),
                              "materials": [m.name for m in net.data.materials]}
    print("FISHEXPORT SK_BT_TrawlNet", info["SK_BT_TrawlNet"]["tris"], "tris", len(BONES) + 1, "bones")
    json.dump(info, open(os.path.join(OUT, "export.json"), "w"), indent=1)
