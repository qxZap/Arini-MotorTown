"""Shared Blender helpers for the 26 Dec 2026 rig detail pass (rig frame: metres, z 0 = sea, x/y as in the FBX)."""
import bpy, bmesh
from mathutils import Vector
RIG = r"D:/MTLiveMap/dc_work/rig/SM_BT_OilRig.fbx"
def load_rig():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=RIG)
    o = next(o for o in bpy.data.objects if o.type == "MESH")
    for ob in list(bpy.data.objects):
        if ob is not o: bpy.data.objects.remove(ob)
    o.data.transform(o.matrix_world); o.matrix_world.identity(); return o
def shoot(path, eye, at, lens=35, res=(1280, 800), color="TEXTURE"):
    sc = bpy.context.scene
    cam = sc.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if not sc.camera: bpy.context.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens; cam.data.clip_end = 3000; cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
