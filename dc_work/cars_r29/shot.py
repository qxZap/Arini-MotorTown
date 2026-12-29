"""blender -b --factory-startup -P shot.py -- jobs.json : Workbench, back faces culled as in game. job: {"out":png,"f":[[fbx,[x,y,z] offset cm,[pitch deg about the hinge]]...],"cam":[..],"at":[..],"lens":35,"ortho":0,"hide":[slots],"wheels":info.json,"dz":cm}"""
import bpy, json, sys, math, os
from mathutils import Vector, Matrix
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x, sc.render.resolution_y = 900, 600; sc.render.threads_mode = "FIXED"; sc.render.threads = 4
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_backface_culling = True; sh.show_cavity = True; sh.show_shadows = False
sc.world = bpy.data.worlds.new("w"); sc.world.color = (1, 0, 1); sh.background_type = "WORLD"; sc.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .01
U = lambda p: Vector((p[0] / 100, -p[1] / 100, p[2] / 100))
def COL(n):
    n = n.split(".")[0]
    for q, c in (("Signal", (1, .5, 0)), ("Reverse", (1, 1, 1)), ("TailLight", (.7, 0, 0)), ("Brake", (1, .1, .1)), ("HighBeam", (1, 1, .5)), ("HeadL", (1, 1, .85)), ("SideM", (.9, .9, .7)), ("Body_0", (.25, .45, .7)), ("Body_1", (.3, .3, .34)), ("BodySteel", (.6, .62, .65)), ("Wind", (.3, .5, .5)), ("Glass", (.3, .5, .5)), ("Seat", (.45, .3, .2)), ("Alu", (.65, .65, .68)), ("Chrome", (.75, .75, .78)), ("Tyre", (.04, .04, .04))):
        if q in n: return c
    return (.1, .1, .11)
cache = {}
for J in json.load(open(sys.argv[sys.argv.index("--") + 1])):
    for o in list(bpy.data.objects):
        if o != cam: bpy.data.objects.remove(o)
    for f, off, rot in J["f"]:
        a = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f)
        for o in set(bpy.data.objects) - a:
            if o.type != "MESH" or o.name.startswith("UCX"): bpy.data.objects.remove(o); continue
            for m in o.data.materials: m.diffuse_color = (*COL(m.name), 1)
            o.matrix_world = Matrix.Translation(U(off)) @ Matrix.Rotation(math.radians(rot), 4, "Y") @ Matrix.Translation(-U(off)) @ o.matrix_world
            for q in J.get("hide", []):
                import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[x for x in b.faces if o.data.materials and o.data.materials[x.material_index].name.startswith(q)], context="FACES"); b.to_mesh(o.data)
    if J.get("wheels"):
        i = json.load(open(J["wheels"])); W = list(i["wheels"].values())
        for x, y, z, D, B in [w[:5] for w in W] + [[*p, *W[2][3:5]] for p in i.get("wheels_extra", [])]:
            bpy.ops.mesh.primitive_cylinder_add(radius=D / 200, depth=B / 100, location=U((x, y, z + J.get("dz", [0, 0])[x < 0])), rotation=(math.pi / 2, 0, 0), vertices=48); m = bpy.data.materials.new("Tyre"); m.diffuse_color = (.05, .05, .05, 1); bpy.context.object.data.materials.append(m)
    cam.location = U(J["cam"]); cam.rotation_euler = (U(J["at"]) - U(J["cam"])).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = J.get("lens", 35); cam.data.type = "ORTHO" if J.get("ortho") else "PERSP"; cam.data.ortho_scale = J.get("ortho") or 1
    sc.render.filepath = os.path.abspath(J["out"]); bpy.ops.render.render(write_still=True); print("done", J["out"], flush=True)
