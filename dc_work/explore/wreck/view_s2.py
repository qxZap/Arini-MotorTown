"""view.py: a quick look at every wreck from outside (Workbench, vertex colours) -> work/view_<id>.png    blender -b -P view.py"""
import bpy, json, os, numpy as np, math; from mathutils import Vector
W = os.path.dirname(os.path.abspath(__file__)) + "/work_s2"; S = json.load(open(W + "/sites.json")); sc = bpy.context.scene
for s in [q for q in S if q["id"] == "submarine"]:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    parts = [("SM_EX_Wreck_" + s["name"] + p, (0, 0, 0)) for p in s["parts"]]
    if s["hall"]: h = s["cfg"]["hall"]; parts.append(("SM_EX_Wreck_" + s["hall"], (s["cfg"]["x0"] + (h[2] + h[3] + 1) / 2 * 6, 0, s["cfg"]["z"][h[0]])))
    for n, at in parts:
        d = np.load(f"{W}/out_{n}.npz"); me = bpy.data.meshes.new(n); v = (d["v"] + at) * [1, -1, 1]; t = d["t"][:, ::-1]; me.from_pydata(v.tolist(), [], t.tolist()); a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.repeat(np.c_[d["c"] ** 1.6, np.ones(len(t))], 3, 0).astype(np.float32).ravel()); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o)
    if s["sea"] is not None: me = bpy.data.meshes.new("sea"); me.from_pydata([(x, y, s["sea"]) for x, y in ((-900, -900), (900, -900), (900, 900), (-900, 900))], [], [(0, 1, 2, 3)]); a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", [.03, .1, .13, 1] * 4); sc.collection.objects.link(bpy.data.objects.new("sea", me))
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; L = s["L"]; x0, x1 = s["cfg"]["x0"], s["cfg"]["x0"] + s["cfg"]["nx"] * 6; mid = Vector(((x0 + x1) / 2, 0, s["DT"] / 2)); c.location = mid + Vector((L * .45, -L * .95, L * .38)) if s["sea"] is not None else mid + Vector((L * .55 * (1 if x1 < 40 else -1), -L * .85, L * .45)); c.rotation_euler = (mid - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = 34; c.data.clip_end = 3000
    r = sc.render; r.engine = "BLENDER_WORKBENCH"; h = sc.display.shading; h.color_type = "VERTEX"; h.light = "STUDIO"; h.show_cavity = True; h.show_shadows = True; h.show_backface_culling = True; r.resolution_x, r.resolution_y = 960, 540
    for k, (a, b) in enumerate((((-70, -95, 45), (5, 0, 8)), ((-8, -34, 12), (8, 0, 8)), ((-7, 0, 14), (8, 0, 9)), ((29, -32, 14), (29, -8, 9)), ((46, -9, 29), (53, 0, 20)), ((-6, -8, 12), (-16, 0, 9)))): c.location = a; c.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler(); c.data.lens = 24; r.filepath = f"{W}/silent_{k}.png"; bpy.ops.render.render(write_still=True)
