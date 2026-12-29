"""rock_view.py <door>:<code> ...: drawn mines seen from inside, six places each, with the miners' lamps and a head lamp -> work/rock/view_<door>_<code>.png
    python rock_view.py 0:alpha 5:beta 12:c12      (writes the scenes, then Blender EEVEE, one job, below normal)"""
import os, sys, json
W = os.path.dirname(os.path.abspath(__file__)) + "/work/rock/"
if "bpy" not in sys.modules and "-b" not in sys.argv:
    import subprocess, glob, numpy as np, parts, rock, rock_check as R; from kit import rot; jobs = []
    for a in sys.argv[1:]:
        door, code = a.split(":"); m = R.draw(door, code); V, T, Cc, n = [], [], [], 0
        for q in m["put"]:
            v, t = R.put(q); c = np.concatenate(parts.PARTS[q[0]].c) if q[0] in parts.PARTS else np.load(W + "low_" + q[0] + ".npz")["c"]; c = c if len(c) == len(t) else c[t[:, 0]]; V.append(v); T.append(t + n); Cc.append(c[:, :3]); n += len(v)
        cams, have = [], set(); P = [q for q in m["put"] if q[0] in rock.PIECE and q[0] != "Cap"]
        for want in (["Hall1", "Hall2"], ["Pit1", "Pit2"], ["Slope1", "Slope2", "Slope3"], ["Cross2", "Turn3", "Way5", "Way4", "Tee2"], ["Tee3", "Tee1", "Cross1"], ["End4", "End5"], ["Turn1", "Turn2", "Turn4", "Way1", "Way2", "Way6"], ["End1", "End2", "End3"]):
            for q in P:
                if q[0] in want and len(cams) < 6:
                    p = rock.PIECE[q[0]]; r = rot(q[4]); o = np.array(q[1:4]) / 100; side, i, j, k = p["mouths"][0]; d = np.r_[rock.DIR[side], 0]; b = np.array([12. * i, 12. * j, -5.5 * k]) + d * 6; to = np.array([6, 6, 1.5]) if p["size"] > 1 else np.array([0, 0, -2.6 if not p["flat"] else 1.2]); cams.append(((o + r @ (b - d * 1.7 + [0, .5, 1.65])).tolist(), (o + r @ to).tolist(), q[0])); break
        f = W + "scene_%s_%s.npz" % (door, code); np.savez(f, v=np.concatenate(V), t=np.concatenate(T), c=np.concatenate(Cc), lamp=np.array([[l[0] / 100, l[1] / 100, l[2] / 100, l[3]] for l in m["lamp"]]), cam=json.dumps(cams), water=m["level"] / 100 if m["water"] else -1e9); jobs.append(f); print(a, len(m["put"]), "pieces", [c[2] for c in cams])
    exe = sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe"))[-1]; subprocess.run([exe, "-b", "--factory-startup", "-t", "3", "-P", os.path.abspath(__file__), "--", *jobs], creationflags=0x4000, stdout=open(W + "view.log", "w"), check=True)
    from PIL import Image
    for f in jobs:
        s = f.replace("scene", "view")[:-4]; I = [Image.open(q) for q in sorted(glob.glob(s + "_?.png"))]; o = Image.new("RGB", (640 * 3, 360 * 2)); [o.paste(q, (640 * (k % 3), 360 * (k // 3))) for k, q in enumerate(I)]; o.save(s + ".jpg", quality=88); print(s + ".jpg")
else:
    import bpy, numpy as np; from mathutils import Vector
    for f in sys.argv[sys.argv.index("--") + 1:]:
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; d = np.load(f); me = bpy.data.meshes.new("m"); me.from_pydata((d["v"] * [1, -1, 1]).tolist(), [], d["t"][:, ::-1].tolist()); a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.repeat(np.c_[d["c"] ** 2.2, np.ones(len(d["t"]))], 3, 0).astype(np.float32).ravel()); o = bpy.data.objects.new("m", me); sc.collection.objects.link(o)
        mt = bpy.data.materials.new("m"); mt.use_nodes = True; nt = mt.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .9; ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"; nt.links.new(ca.outputs[0], b.inputs["Base Color"]); mt.use_backface_culling = True; me.materials.append(mt)
        if d["water"] > -1e8: wm = bpy.data.meshes.new("w"); z = float(d["water"]); wm.from_pydata([(-20, -120, z), (150, -120, z), (150, 120, z), (-20, 120, z)], [], [(0, 1, 2, 3)]); w = bpy.data.materials.new("w"); w.use_nodes = True; q = next(n for n in w.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); q.inputs["Base Color"].default_value = (.01, .05, .05, 1); q.inputs["Roughness"].default_value = .08; wm.materials.append(w); sc.collection.objects.link(bpy.data.objects.new("w", wm))
        def light(at, p, col): l = bpy.data.lights.new("l", "POINT"); l.energy = p; l.color = col; l.shadow_soft_size = .1; q = bpy.data.objects.new("l", l); q.location = at; sc.collection.objects.link(q); return q
        L = [(x, -y, z, p) for x, y, z, p in d["lamp"]]; head = light((0, 0, 0), 420, (1, .95, .85)); c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 18; sc.world = bpy.data.worlds.new("w"); sc.world.color = (.002,) * 3; r = sc.render; r.resolution_x, r.resolution_y = 640, 360
        for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try: r.engine = e; break
            except TypeError: pass
        for k, (at, to, n) in enumerate(json.loads(str(d["cam"]))):
            at, to = [Vector((q[0], -q[1], q[2])) for q in (at, to)]; c.location = at; c.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler(); head.location = at + Vector((0, 0, .15)); tmp = [light(q[:3], 700 * q[3], (1, .62, .28)) for q in L if (Vector(q[:3]) - at).length < 26]
            r.filepath = f.replace("scene", "view")[:-4] + "_%d.png" % k; bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(q) for q in tmp]
