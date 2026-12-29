"""light on the ground and a wall at night, before / after, from the config's own lights: spot cones as in the game (high beam: cone x1.2). blender -b -P nightj.py -- job.json : [[out, body fbx, [[x,y,z,pitch,yaw,cone,colour,power]], cam, at, lens]]"""
import bpy, json, sys, math, os
from mathutils import Vector
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.threads_mode = "FIXED"; sc.render.threads = 4; sc.render.resolution_x, sc.render.resolution_y = 800, 450; sc.view_settings.view_transform = "Standard"
U = lambda p: Vector((p[0] / 100, -p[1] / 100, p[2] / 100))
def mat(n, c):
    m = bpy.data.materials.new(n); m.use_nodes = True; next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs[0].default_value = (*c, 1); return m
for out, fs, L, cam, at, lens, wall in json.load(open(sys.argv[sys.argv.index("--") + 1])):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for f in fs:
        a = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f)
        for o in set(bpy.data.objects) - a:
            if o.type != "MESH" or o.name.startswith("UCX"): bpy.data.objects.remove(o); continue
            o.data.materials.clear(); o.data.materials.append(mat("car", (.2, .25, .3)))
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0)); bpy.context.object.data.materials.append(mat("g", (.35, .35, .35)))
    if wall:
        for h in range(0, 12): bpy.ops.mesh.primitive_cube_add(size=1, location=(wall, 0, h + .5)); q = bpy.context.object; q.scale = (.1, 24, 1); q.data.materials.append(mat("w", (.5, .5, .5) if h % 2 else (.3, .3, .3)))
    for x, y, z, p, w, c, col, e in L:
        d = bpy.data.lights.new("s", "SPOT"); d.energy = e; d.color = col; d.spot_size = math.radians(2 * c); d.spot_blend = .5; d.shadow_soft_size = .03; o = bpy.data.objects.new("s", d); sc.collection.objects.link(o); p, w = math.radians(p), math.radians(w); o.location = U((x, y, z)); o.rotation_euler = Vector((math.cos(p) * math.cos(w), -math.cos(p) * math.sin(w), math.sin(p))).to_track_quat("-Z", "Y").to_euler()
    W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True; b = next(x for x in W.node_tree.nodes if x.type == "BACKGROUND"); b.inputs[0].default_value = (.5, .6, 1, 1); b.inputs[1].default_value = .02
    k = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(k); sc.camera = k; k.data.lens = lens; k.location = U(cam); k.rotation_euler = (U(at) - U(cam)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); print("done", out, flush=True)
