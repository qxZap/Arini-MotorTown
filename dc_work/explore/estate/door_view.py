"""door_view.py: pictures of a rack door in a drawn cellar. python door_view.py -> work/door/*.npz ; blender -b -P door_view.py -- : renders them (a torch at the eye) -> work/door/*.png"""
import sys, os, json, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); D = H + "/work/door"; os.makedirs(D, exist_ok=True)
STATES = [("old", 0), ("new", 0), ("new", .35), ("new", .7), ("new", 1)]
if "--" not in sys.argv:
    sys.path[:0] = [H, H + "/../sites2", H + "/../sites"]; import estate; from kit import rot; U = list(estate.SC); m = [json.loads(l[7:]) for l in open(H + "/work/pieces.txt") if l.startswith("PIECES")][0]; R = [q for q in m["list"] if U[q[0]] == "RackDoor"]; r = R[len(R) // 2]; print("rack", r, "of", len(R)); x0, y0, w0 = r[1] / 100, r[2] / 100, r[3]
    for tag, u in STATES:
        V, T, C, n = [], [], [], 0
        for k, x, y, w, _ in m["list"]:
            x, y = x / 100, y / 100; name = U[k]
            if max(abs(x - x0), abs(y - y0)) > 8.2 or (tag == "old" and name == "ArchRack" and False): continue
            f = f"{H}/work_old/out_SM_EX_Estate_{'Arch' if name == 'ArchRack' else name}.npz"
            if tag == "old" and os.path.exists(f): q = np.load(f); v, t, c = q["v"], q["t"], q["c"]
            else: v, t, c, _k = estate.M[name]
            if tag == "new" and name == "RackDoor": s = estate.SLIDE * u if [x, y] == [x0, y0] else 0; v = v + [0, s, 0]
            v = (v @ rot(w).T + [x - x0, y - y0, 0]) @ rot(-w0).T; V.append(v); T.append(t + n); C.append(np.broadcast_to(c, (len(t), 3)) if len(c) != len(v) or len(c) == len(t) else c[t].mean(1)); n += len(v)
        np.savez(f"{D}/{tag}_{round(u * 100):03d}.npz", v=np.concatenate(V), t=np.concatenate(T), c=np.concatenate(C))
else:
    import bpy, glob; from mathutils import Vector
    CAM = {"front": ((-2.3, -.5, 1.65), (0, .25, 1.25), 18), "back": ((2.3, .6, 1.65), (0, .3, 1.2), 18), "edge": ((-1.15, .15, 1.6), (.0, 1.05, 1.75), 24), "low": ((-1.3, .2, 1.0), (0, 1.0, .1), 22)}
    for f in sorted(glob.glob(D + "/*.npz")):
        bpy.ops.wm.read_factory_settings(use_empty=True); q = np.load(f); me = bpy.data.meshes.new("m"); me.from_pydata(q["v"].tolist(), [], q["t"].tolist()); a = me.color_attributes.new("c", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.c_[np.repeat(q["c"], 3, 0), np.ones(len(q["t"]) * 3)].ravel().astype(np.float32)); ob = bpy.data.objects.new("m", me); S = bpy.context.scene; S.collection.objects.link(ob)
        mt = bpy.data.materials.new("m"); mt.use_nodes = True; nt = mt.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "c"; nt.links.new(v.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .8; me.materials.append(mt)
        S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.threads_mode = "FIXED"; S.render.threads = 5; S.render.resolution_x, S.render.resolution_y = 620, 420; S.view_settings.exposure = .6
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; l = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT")); l.data.energy = 90; l.data.color = (1, .78, .5); l.data.shadow_soft_size = .1; S.collection.objects.link(l)
        for n, (p, t, lens) in CAM.items(): cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); l.location = Vector(p) + Vector((0, -.25, .25)); S.render.filepath = f[:-4] + "_" + n + ".png"; bpy.ops.render.render(write_still=True)
