"""crane2 round 3 preview: the crane meshes before / after removing the hose runs, clamps and column hoses.
blender -b --python crane_preview.py -- <png dir>   -> BT_crane_before.png, BT_crane_after.png (small + big arm side by side)"""
import bpy, sys, os, math, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = sys.argv[-1]

def load(path, name):
    from importlib.machinery import SourceFileLoader; spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, path)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def build(fm, cb, dx):
    objs = []
    ang = fm.joint_angles(fm.POSES["lift"])
    def place(o, x, z, pitch):
        o.location = (x + dx, 0, z); o.rotation_euler = (0, math.radians(pitch), 0); objs.append(o)
    small = [fm.crane_base(), fm.crane_slew(), fm.crane_s1(), fm.crane_s2(), fm.crane_s3()]
    big = [f() for f in cb.build_fns(fm)]
    for k, parts in enumerate((small, big)):
        ox = k * 3.2
        o = [p.finish() for p in parts]
        place(o[0], ox, 0, 0); place(o[1], ox, fm.SLEW_Z, 0)
        # S1..S3 laid out flat beside each other so every face of every section shows
        for i in range(3): place(o[2 + i], ox + 0.9 + 0.55 * i, 0.4, 0)
    return objs

def scene(objs, name):
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-40)); sun.data.energy = 3.5
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.70, 1)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1800, 900
    for view, eye in (("", Vector((2.6, -6.5, 2.4))), ("_back", Vector((2.6, 6.5, 2.4)))):
        at = Vector((2.6, 0, 1.0)); cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 30
        sc.render.filepath = os.path.join(OUT, f"BT_crane_{name}{view}.png"); bpy.ops.render.render(write_still=True)

for name, fmp, cbp in (("before", "fish_models.py.bak_2026-12-24_crane3", "crane_big.py.bak_2026-12-24_crane3"), ("after", "fish_models.py", "crane_big.py")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fm = load(os.path.join(HERE, fmp), "fish_models"); sys.modules["fish_models"] = fm
    cb = load(os.path.join(HERE, cbp), "crane_big")
    scene(build(fm, cb, 0), name)
print("CRANEPREVIEW done")
