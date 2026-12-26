"""render_ac.py (21 Dec 2026): the trawler with its net crane, every piece placed by the transforms the plugin computes
(sim_plugin.py -> render_ac/transforms.json, UE space), so this is what fishing.hpp v7 puts in the game.

    python dc_work/fishing/sim_plugin.py
    blender -b --python dc_work/fishing/render_ac.py -- <boat fbx> <key, e.g. "C0712 trawler|0"> <out prefix>

UE -> Blender: y mirrored, cm -> m (the FBX meshes are in metres, as UE imported them at scale 1).
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
BOAT, KEY, OUT = args[0], args[1], args[2]
T = json.load(open(os.path.join(HERE, "render_ac", "transforms.json")))[KEY]
FBX = os.path.join(HERE, "fbx_game")
S = Matrix.Diagonal((1, -1, 1, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def ue(M):
    m = Matrix(M); m[0][3] /= 100; m[1][3] /= 100; m[2][3] /= 100
    return S @ m @ S


def load(path, name=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH" and not o.name.startswith("UCX_")]
    for o in new:
        if o.name.startswith("UCX_"): bpy.data.objects.remove(o)
    for o in meshes: o.parent = None; o.matrix_world = Matrix()
    return meshes


def place(path, M, label):
    ms = load(path)
    for o in ms: o.matrix_world = ue(M); o.name = label
    return ms


def mat(name, rgba, alpha_tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = 0.7
    if alpha_tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(alpha_tex)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Alpha"])
        m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
        try: m.surface_render_method = "DITHERED"
        except Exception: pass
        m.use_backface_culling = False
    return m


# the boat (actor origin = FBX origin), level, at the origin
hull = load(BOAT)
bb = [Vector(c) for o in hull for c in [o.matrix_world @ Vector(v) for v in o.bound_box]]
print("RENDERAC hull x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (min(v.x for v in bb), max(v.x for v in bb), min(v.y for v in bb),
      max(v.y for v in bb), min(v.z for v in bb), max(v.z for v in bb)))
grey = mat("Hull", (0.75, 0.75, 0.72, 1))
for o in hull: o.data.materials.clear(); o.data.materials.append(grey)

# the crane: base at the actor, slew turned psi, the sections pitched as pose() does (kPitchSign -1)
crane = T["crane"]
def chain(M, loc, P=0.0, Y=0.0):
    p, y = math.radians(P), math.radians(Y)
    X = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
    Yx = (-math.sin(y), math.cos(y), 0)
    Z = (-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p))
    R = [[X[0], Yx[0], Z[0], loc[0]], [X[1], Yx[1], Z[1], loc[1]], [X[2], Yx[2], Z[2], loc[2]], [0, 0, 0, 1]]
    return [[sum(M[i][k] * R[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
place(f"{FBX}/SM_BT_NetCraneBase.fbx", crane, "Base")
slew = chain(crane, (0, 0, 100), 0, T["psi"]); place(f"{FBX}/SM_BT_NetCraneSlew.fbx", slew, "Slew")
s1 = chain(slew, (0, 0, 25), -T["joint_pitch"][0]); place(f"{FBX}/SM_BT_NetCraneS1.fbx", s1, "S1")
s2 = chain(s1, (0, 0, 220), -T["joint_pitch"][1]); place(f"{FBX}/SM_BT_NetCraneS2.fbx", s2, "S2")
s3 = chain(s2, (0, 0, -200), -T["joint_pitch"][2]); place(f"{FBX}/SM_BT_NetCraneS3.fbx", s3, "S3")
tip_bl = ue(s3) @ Vector((0, -0.90, 1.71))           # S3's side sheave: (0, 90, 171) cm in UE, y mirrored in Blender
tip_ue = Vector((T["tip_w"][0] / 100, -T["tip_w"][1] / 100, T["tip_w"][2] / 100))
print("RENDERAC tip from the arm vs the plugin's tip: %.3f m" % (tip_bl - tip_ue).length)
assert (tip_bl - tip_ue).length < 0.05, "the arm's real tip and the plugin's tip disagree"
place(f"{FBX}/SM_BT_HoistWire.fbx", T["wire"], "Wire")
place(f"{FBX}/SM_BT_NetHook.fbx", T["hook"], "Hook")
place(f"{FBX}/SM_BT_TrawlNet.fbx", T["net"], "Net")
for i, W in enumerate(T["warps"]): place(f"{FBX}/SM_BT_WireRope.fbx", W, f"Warp{i}")
for i, Fm in enumerate(T["floats"]): place(f"{FBX}/SM_BT_NetFloat.fbx", Fm, f"Float{i}")

netm = mat("NetMat", (0.12, 0.35, 0.22, 1), f"{FBX}/T_BT_NetMask.png")
for o in sc.objects:
    if o.type != "MESH": continue
    for i, s_ in enumerate(o.data.materials):
        if s_ and s_.name.startswith("Net") and o.name.startswith("Net"): o.data.materials[i] = netm

# the sea: a translucent sheet at the waterline
bpy.ops.mesh.primitive_plane_add(size=200, location=(-20, 0, T["water"] / 100))
sea = bpy.context.object; sm = mat("Sea", (0.1, 0.3, 0.45, 0.35)); sm.use_nodes = True
sm.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35
try: sm.surface_render_method = "BLENDED"
except Exception: sm.blend_method = "BLEND"
sea.data.materials.append(sm)

sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.7, 0.85, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sun.data.energy = 3
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 28
tx, ty, tz = T["throat_w"][0] / 100, -T["throat_w"][1] / 100, T["throat_w"][2] / 100
rx = T["root_w"][0] / 100
views = {"side": ((tx - 3, -22, 4), (tx - 4, 0, 0)), "aft_quarter": ((rx - 14, -12, 9), (tx - 2, 0, 0)),
         "top": ((tx - 5, 0, 30), (tx - 5, 0, 0)), "under": ((rx - 4, -6, T["water"] / 100 - 3.0), (rx + 3, 0, T["water"] / 100 - 1)),
         "hook": ((tx + 2.5, -3.5, tz - 0.5), (tx, 0, tz - 0.6))}
for n, (eye, at) in views.items():
    cam.location = eye
    d = Vector(at) - Vector(eye); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sea.hide_render = n == "under"
    sc.render.filepath = f"{OUT}_{n}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERAC wrote", sc.render.filepath)
