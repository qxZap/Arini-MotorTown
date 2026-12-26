"""render_items.py (22 Dec 2026, AP): the three net items side by side -- Fishing Net Crane, Big Trawler Net Crane (x2.5,
x4 bundle) and Roll Net -- folded as sold, EEVEE. Stills, or a turntable for the video.

blender -b --python dc_work/fishing/render_items.py -- <out dir> [frames]     frames 1 = one still, else a turntable
"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_models as fm
import sim_plugin as sp

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, NF = argv[0], int(argv[1]) if len(argv) > 1 else 1
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
Sm = Matrix.Diagonal((1, -1, 1, 1))
def ue(M): m = Matrix(M); m[0][3] /= 100; m[1][3] /= 100; m[2][3] /= 100; return Sm @ m @ Sm
def xf3(loc, P, Y, R):
    X, Yx, Z = sp.rot_axes(P, Y, R)
    return [[X[0], Yx[0], Z[0], loc[0]], [X[1], Yx[1], Z[1], loc[1]], [X[2], Yx[2], Z[2], loc[2]], [0, 0, 0, 1]]
def sc(M, k): return [[M[i][j] * (k if j < 3 else 1) for j in range(4)] for i in range(3)] + [M[3]]
root = bpy.data.objects.new("turn", None); bpy.context.scene.collection.objects.link(root)


def crane(at, CS, NS):
    parts = {"Base": fm.crane_base, "Slew": fm.crane_slew, "S1": fm.crane_s1, "S2": fm.crane_s2, "S3": fm.crane_s3,
             "Hook": lambda: fm.hook_block(ring=False), "Bag": fm.bag_stowed, "Gauge": fm.gauge_needle}
    o = {k: f().finish() for k, f in parts.items()}
    phi, psi = sp.P["FOLD"], 0
    base = sp.xf(at, 0, 0, (CS, CS, CS)); jp = [phi[0], phi[1] + 180 - phi[0], phi[2] - phi[1] - 180]
    slew = sp.mul(base, sp.xf((0, 0, 100), 0, psi))
    s1 = sp.mul(slew, sp.xf((0, 0, 25), -jp[0])); s2 = sp.mul(s1, sp.xf((0, 0, 220), -jp[1])); s3 = sp.mul(s2, sp.xf((0, 0, -200), -jp[2]))
    tip = sp.apply(s3, (0, 90, 171))
    M = {"Base": base, "Slew": slew, "S1": s1, "S2": s2, "S3": s3,
         "Hook": sc(xf3([tip[0], tip[1], tip[2] - 35 * CS], 0, 0, 0), CS),
         "Bag": sc(xf3([tip[0], tip[1], tip[2] - 115 * CS], 0, 0, 0), NS),
         "Gauge": sp.mul(base, xf3([c * 100 for c in fm.GAUGE_C], 0, 0, fm.gauge_angle(0.62)))}
    for k, ob in o.items(): ob.matrix_world = ue(M[k]); ob.parent = root; ob.matrix_parent_inverse = root.matrix_world.inverted()


def roll(at, S):
    d, w, n = fm.roll_drum().finish(), fm.roll_wrap().finish(), fm.gauge_needle().finish()
    B = sp.xf(at, 0, 0, (S, S, S))
    for ob, M in ((d, B), (w, B), (n, sp.mul(B, xf3([c * 100 for c in fm.ROLL_GAUGE], 0, 0, fm.gauge_angle(0.62))))):
        ob.matrix_world = ue(M); ob.parent = root; ob.matrix_parent_inverse = root.matrix_world.inverted()


crane((0, -1000, 0), 1.0, 1.0)
crane((0, 0, 0), 2.5, 4.0)
roll((0, 1000, 0), 1.0)
floor = bpy.data.objects.new("floor", bpy.data.meshes.new("floor")); bpy.context.scene.collection.objects.link(floor)
import bmesh
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40); bm.to_mesh(floor.data); bm.free()
fmat = bpy.data.materials.new("floor"); fmat.diffuse_color = (0.25, 0.28, 0.32, 1); floor.data.materials.append(fmat)
for m in bpy.data.materials:
    m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
    if not b: continue
    b.inputs["Base Color"].default_value = m.diffuse_color; b.inputs["Roughness"].default_value = 0.6
    if m.name.startswith("Glow"): b.inputs["Emission Color"].default_value = m.diffuse_color; b.inputs["Emission Strength"].default_value = 1.2
s = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: s.render.engine = eng; break
    except TypeError: pass
s.view_settings.view_transform = "Standard"
s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.82, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.0
sun.rotation_euler = (math.radians(45), 0, math.radians(35)); s.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam
eye, tgt = Vector((30.0, 4.0, 9.0)), Vector((0, 0, 4.0))
cam.location = eye; cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 40
s.render.resolution_x, s.render.resolution_y = 1600, 900
for f in range(NF):
    root.rotation_euler = (0, 0, 2 * math.pi * f / max(1, NF) - 0.5)
    s.render.filepath = os.path.join(OUT, f"items_{f:03d}.png"); bpy.ops.render.render(write_still=True)
print("ITEMSRENDER", NF)
