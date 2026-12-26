"""render_swing.py (26 Dec 2026): the trawler's raise with a 62 % catch, before (the 25 Dec DLL) and after, from swing_test's poses.

    swing_test.exe poses.json;  blender -b --python dc_work/fishing/render_swing.py -- poses.json <png dir>"""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
PJ, OUT = sys.argv[-2:]; HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(PJ)); Sm = Matrix.Diagonal((1, -1, 1, 1))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.color_type = "MATERIAL"; sh.show_backface_culling = True; sh.show_cavity = True; sh.background_type = "WORLD"
sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); w.color = (.75, .84, .9); sc.world = w
sc.render.resolution_x, sc.render.resolution_y = 420, 620
def mat(n, c): m = bpy.data.materials.new(n); m.diffuse_color = c; return m
def load(f, c):
    b = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f); n = [o for o in bpy.data.objects if o not in b and o.type == "MESH" and not o.name.startswith("UCX")][0]
    n.data.materials.clear(); n.data.materials.append(mat(f, c)); n.data.polygons.foreach_set("material_index", [0] * len(n.data.polygons)); n["base"] = 1; return n, n.matrix_world.copy()
sack, sm = load(HERE + "/fbx_game/SM_BT_FishSack_Coastal.fbx", (.75, .5, .25, 1)); bag, bm = load(HERE + "/fbx_game/SM_BT_NetBagStowed.fbx", (.1, .4, .25, 1))
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -6)); sea = bpy.context.object; sea.scale = (60, .02, 12); sea.location = (0, 6, -6); sea.data.materials.append(mat("sea", (.25, .5, .65, 1)))
bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=1); rope = bpy.context.object; rope.data.materials.append(mat("rope", (.1, .1, .1, 1)))
bpy.ops.mesh.primitive_cube_add(size=1); arm = bpy.context.object; arm.scale = (6, .3, .3); arm.data.materials.append(mat("arm", (.08, .08, .09, 1)))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = 17; cam.location = (0, -60, 4.6); cam.rotation_euler = (math.pi / 2, 0, 0)
def xf(at, r, s):
    k = math.pi / 180; SP, CP, SY, CY, SR, CR = math.sin(r[0] * k), math.cos(r[0] * k), math.sin(r[1] * k), math.cos(r[1] * k), math.sin(r[2] * k), math.cos(r[2] * k)
    X, Y, Z = (CP * CY, CP * SY, SP), (SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP), (-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP)
    return Sm @ Matrix([[X[i] * s[0], Y[i] * s[1], Z[i] * s[2], at[i] / 100] for i in range(3)] + [[0, 0, 0, 1]]) @ Sm
sm5 = lambda t: t * t * t * (t * (6 * t - 15) + 10)
start = next(p for p in P if p["open"] <= 0); times = [start["t"] - 1.5, start["t"]] + [p["t"] for h in (.02, .3, .5, .7, .999) for p in [next(q for q in P if q["hang"] >= h)]] + [P[-1]["t"]]
size, F_s, fill = 4.0, 2.5, .62
for row in ("before", "after"):
    for i, t in enumerate(times):
        p = min(P, key=lambda q: abs(q["t"] - t)); np = Vector(p["np"]); hang, home = sm5(p["hang"]), 1 - sm5(p["low"]) if p["open"] <= 0 else 0
        last = i == len(times) - 1
        if row == "after" or last: sack.matrix_world = xf(p["at"], p["rot"], p["sc"]) @ sm
        else:                                           # 25 Dec: lying in the rig frame until the hook, then the sack at once
            q = P[0]; o = p["open"]; g = .25 + .95 * fill
            s = lambda a, b: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (o - a) / (b - a)))); gr = (.15 + .85 * s(0, .25)) * size
            k = math.pi / 180; NX = Vector((math.cos(4 * k) * math.cos(10 * k), math.cos(4 * k) * math.sin(10 * k), math.sin(4 * k)))
            at = np + NX * (-700 * (.08 + .92 * s(0, .7)) * gr) + Vector((0, 0, 1)) * (-30 * (.25 + .75 * s(.1, .85)) * gr - 60 * g * size)
            sack.matrix_world = xf(at, q["rot"], (g * 1.5 * size, g * 1.5 * size, g * 1.1 * size)) @ sm
        b = (size + (F_s - size) * home) * (1 - .95 * hang) if row == "after" else size
        bag.hide_render = p["open"] >= .25 or last or (row == "after" and p["hang"] >= 1)
        bag.matrix_world = xf(np, (0, 180, 0), (b, b, b)) @ bm
        T = Vector(p["tip"]); d = np - T; rope.matrix_world = Matrix.Translation((T + np) / 200) @ Matrix.Diagonal((1, 1, d.length / 100, 1)); arm.location = (T.x / 100 + 2.9, 0, T.z / 100)
        sc.render.filepath = f"{OUT}/sw_{row}_{i}.png"; bpy.ops.render.render(write_still=True)
json.dump([round(t - start["t"], 1) for t in times], open(f"{OUT}/sw_t.json", "w"))
