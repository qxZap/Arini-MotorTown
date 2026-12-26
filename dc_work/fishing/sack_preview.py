"""25 Dec 2026: the catch sack before / after the rope structure. blender -b --python sack_preview.py -- <png dir>"""
import bpy, sys, os, math, importlib.util
from importlib.machinery import SourceFileLoader
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = sys.argv[-1]
def load(path):
    spec = importlib.util.spec_from_loader("fish_models", SourceFileLoader("fish_models", path)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
for name, f in (("before", "fish_models.py.bak_2026-12-25_crane5"), ("after", "fish_models.py")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fm = load(os.path.join(HERE, f)); sys.modules["fish_models"] = fm
    o = fm.sack_cargo("Coastal")
    for pl in o.data.polygons: pass
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sun.data.energy = 3.5
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.70, 1)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
    eye, at = Vector((2.2, -2.6, 1.6)), Vector((0, 0, 0.7))
    cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 50
    sc.render.filepath = os.path.join(OUT, f"BT_sack_{name}.png"); bpy.ops.render.render(write_still=True)
print("SACKPREVIEW done")
