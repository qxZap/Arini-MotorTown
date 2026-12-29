"""blender -b -P holes.py -- jobs.json outdir : see-through spots of every car. Flat render, back faces culled, wheels in; magenta that no path joins to the picture's edge = a hole.
jobs: [[name, [[fbx, hinge, deg]...], info.json]]"""
import bpy, json, sys, math, os, numpy as np
sys.argv, A = [sys.argv[0], "--", "none.json"], sys.argv[sys.argv.index("--") + 1:]
src = open("shot.py").read().split("cache = {}")[0]; exec(src)
S = 640; H = 427; sc.render.resolution_x, sc.render.resolution_y = S, H; sh.light = "FLAT"; sh.show_cavity = False; sc.display.render_aa = "OFF"; cam.data.type = "ORTHO"
TMP = os.path.abspath(f"out/h{os.getpid()}.png"); R = {}
os.makedirs(A[1], exist_ok=True)
for name, F, info in json.load(open(A[0])):
    for o in list(bpy.data.objects):
        if o != cam: bpy.data.objects.remove(o)
    for f, off, rot in F:
        a = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f)
        for o in set(bpy.data.objects) - a:
            if o.type != "MESH" or o.name.startswith("UCX"): bpy.data.objects.remove(o); continue
            for m in o.data.materials: m.diffuse_color = (.2, .2, .2, 1)
            o.matrix_world = Matrix.Translation(U(off)) @ Matrix.Rotation(math.radians(rot), 4, "Y") @ Matrix.Translation(-U(off)) @ o.matrix_world
    i = json.load(open(info)); W = list(i["wheels"].values())
    for x, y, z, D, B in [w[:5] for w in W] + [[*p, *W[2][3:5]] for p in i.get("wheels_extra", [])]: bpy.ops.mesh.primitive_cylinder_add(radius=D / 200, depth=B / 100, location=U((x, y, z)), rotation=(math.pi / 2, 0, 0), vertices=32); bpy.context.object.color = (.2, .2, .2, 1)
    lo, hi = i["body_min"], i["body_max"]; at = U([(a + b) / 2 for a, b in zip(lo, hi)]); L = (hi[0] - lo[0]) / 100 * 1.12; M, V = [], []
    for el in (4, 22, 45):
        for az in range(0, 360, 20):
            d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); cam.location = at + d * 15; q = (-d).to_track_quat("-Z", "Y"); cam.rotation_euler = q.to_euler(); cam.data.ortho_scale = L
            sc.render.filepath = TMP; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(TMP, check_existing=False); px = np.array(im.pixels[:]).reshape(H, S, 4); bpy.data.images.remove(im)
            M.append(np.packbits((px[..., 0] > .7) & (px[..., 1] < .3))); V.append([el, az, *at, *q, L])
    np.savez_compressed(f"{A[1]}/{name}.npz", M=M, V=V); print(name, flush=True)
os.remove(TMP)
