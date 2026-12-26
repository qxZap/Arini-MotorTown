"""render_gauge.py (21 Dec 2026, AL; 22 Dec AP: the instrument): stills of the crane's load gauge at empty, half and
full -- EEVEE, the face and scale backlit (emissive, like M_BT_Glow in game), seen a little from the side to show the
recess. The needle is turned exactly as the plugin turns it: roll = gauge_angle(fill).

blender -b --python dc_work/fishing/render_gauge.py -- <out.png>      writes <out>_0/_50/_100.png
"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_models as fm
import sim_plugin as sp

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
fm.crane_base().finish()
Sm = Matrix.Diagonal((1, -1, 1, 1))
c = Vector((fm.GAUGE_C[0], -fm.GAUGE_C[1], fm.GAUGE_C[2]))            # UE -> Blender (Y flips)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.08, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 1.5
sun.rotation_euler = (math.radians(50), 0, math.radians(60)); sc.collection.objects.link(sun)


def shade():
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
        if not b: continue
        b.inputs["Base Color"].default_value = m.diffuse_color
        b.inputs["Roughness"].default_value = 0.5
        if m.name.startswith("Glow"):
            b.inputs["Emission Color"].default_value = m.diffuse_color
            b.inputs["Emission Strength"].default_value = 1.6 if m.name != "GlowFace" else 0.5


cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
eye = c + Vector((0.62, 0.22, 0.12))                                   # in front of the +X face, a little to the side and above
cam.location = eye; cam.rotation_euler = (c - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 85
sc.render.resolution_x = sc.render.resolution_y = 700
sc.view_settings.view_transform = "Standard"
frames = []
for f in (0.0, 0.5, 1.0):
    n = fm.gauge_needle().finish()
    X, Y, Z = sp.rot_axes(0, 0, fm.gauge_angle(f))                      # the plugin's roll for that fill
    m = Matrix([[X[0], Y[0], Z[0], fm.GAUGE_C[0]], [X[1], Y[1], Z[1], fm.GAUGE_C[1]], [X[2], Y[2], Z[2], fm.GAUGE_C[2]], [0, 0, 0, 1]])
    n.matrix_world = Sm @ m @ Sm
    shade()
    p = out.replace(".png", f"_{int(f * 100)}.png"); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); frames.append(p)
    bpy.data.objects.remove(n)
print("GAUGERENDER", frames)
