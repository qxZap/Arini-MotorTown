"""export_sites.py (27 Dec 2026): the generated mines, the submarine and the shared pieces -> FBX for Unreal (metres, y mirrored, faces re-wound).
    blender -b -P export_sites.py -- shells     decimate the rock shells -> work/gen/<id>_low.npz, and test the way through them
    python holes.py                             the real hills with the doors cut in -> work/gen/hill_*.npz
    blender -b -P export_sites.py -- [tun] fbx  everything (tun: the mountain tunnels, work/tun) -> work/fbx/*.fbx + manifest.json"""
import bpy, bmesh, os, sys, json, glob
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); W = H + "/work" + ("/tun" if "tun" in sys.argv else "/pool" if "pool" in sys.argv else "/rock" if "rock" in sys.argv else ""); G = W + "/gen"; F = W + "/fbx"; os.makedirs(F, exist_ok=True); MODE = sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {n: bpy.data.materials.new(n) for n in ("Rock", "Kit", "Porch", "Glow", "Water", "Hill", "Stone", "Steel", "Mud")}
def mesh(name, v, t, c=None, slots=("Rock",), slot=None, n=None, uv=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, float) * [1, -1, 1]; t = np.asarray(t)[:, ::-1]; me.from_pydata(v.tolist(), [], t.tolist()); assert len(me.polygons) == len(t), name; [me.materials.append(MATS[s]) for s in slots]
    if slot is not None: me.polygons.foreach_set("material_index", np.asarray(slot, np.int32))
    if c is not None: a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.repeat(np.c_[np.clip(c, 0, 1) ** 2.2, np.ones(len(t))], 3, 0).astype(np.float32).ravel())
    u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", (np.asarray(uv)[t.ravel()] * [1, -1] + [0, 1] if uv is not None else v[t.ravel()][:, :2] / 4 + v[t.ravel()][:, 2:] / 5).astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", np.full(len(t), n is not None)); me.update()
    if n is not None: me.normals_split_custom_set((np.asarray(n)[t.ravel()] * [1, -1, 1]).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def fbx(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; smooth = o.data.polygons[0].use_smooth
    bpy.ops.export_scene.fbx(filepath=f"{F}/{o.name}.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="OFF" if smooth else "FACE", colors_type="LINEAR", use_mesh_modifiers=False, add_leaf_bones=False)
    V = np.array([q.co for q in o.data.vertices]) * [100, -100, 100]; r = dict(tris=len(o.data.polygons), lo=V.min(0).round(1).tolist(), hi=V.max(0).round(1).tolist(), slots=[m.name for m in o.data.materials]); print("FBX", o.name, r["tris"]); return r
def back(o): me = o.data; v = np.array([q.co for q in me.vertices]) * [1, -1, 1]; t = np.array([p.vertices[:] for p in me.polygons])[:, ::-1]; return v, t
if MODE == "shells":
    from mathutils.kdtree import KDTree
    for p in sorted([f for f in glob.glob(G + "/*.json") if os.path.basename(f) not in ("nocol.json", "hides.json")]):
        L = json.load(open(p)); i = L["spec"]["id"]; D = np.load(f"{G}/{i}.npz"); o = mesh(i, D["v"], D["t"]); bpy.context.view_layer.objects.active = o; m = o.modifiers.new("d", "DECIMATE"); m.ratio = .42; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); v, t = back(o)
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); k, c = np.unique(e, axis=0, return_counts=True); rim = k[c == 1].tolist(); assert (c <= 2).all(), i; nx = {}
        for a, b in rim: nx.setdefault(a, []).append(b); nx.setdefault(b, []).append(a)
        loop = [rim[0][0], nx[rim[0][0]][0]]
        while True:
            a = [q for q in nx[loop[-1]] if q != loop[-2]][0]
            if a == loop[0]: break
            loop.append(a)
        assert len(loop) == len(nx), (i, "the shell has more than one hole"); kd = KDTree(len(D["t"])); [kd.insert(q, j) for j, q in enumerate(D["v"][D["t"]].mean(1))]; kd.balance(); col = D["c"][[kd.find(q)[1] for q in v[t].mean(1)]]
        # a player's body along every way in, against the rock that ships and the solid pieces
        rock = BVHTree.FromPolygons(v.tolist(), t.tolist()); pv, pt = D["pv"], D["pt"]; things = BVHTree.FromPolygons(pv.tolist(), pt.tolist()); bad = []; UP, DN = Vector((0, 0, 1)), Vector((0, 0, -1))
        for x, y, z, wet in D["path"]:
            if x < v[loop][:, 0].max() + .6: continue   # still in the porch (porch.py checks that)
            f = rock.ray_cast((x, y, z + .8), DN, 2); h = rock.ray_cast((x, y, z + .5), UP, 9); q = Vector((x, y, z + 1.)); a = rock.find_nearest(q)[3]; b = things.find_nearest(q)[3]
            if f[0] is None or (h[0] is not None and h[3] < (.9 if wet else 1.4)) or a < .33 or (b or 9) < .2: bad.append((round(x, 1), round(y, 1), round(z, 1), None if f[0] is None else round(f[3], 2), None if h[0] is None else round(h[3], 2), round(a, 2), round(b or 9, 2)))
        print("SHELL", i, len(D["t"]), "->", len(t), "tris; way in:", len(D["path"]), "points,", len(bad), "tight", bad[:4]); assert len(bad) < .02 * len(D["path"]), i
        np.savez_compressed(f"{G}/low_{i}.npz", v=v, t=t, c=col, rim=v[loop])
else:
    man = {}
    for p in sorted(glob.glob(G + "/out_*.npz")):
        D = dict(np.load(p)); man[os.path.basename(p)[4:-4]] = fbx(mesh(os.path.basename(p)[4:-4], D["v"], D["t"], D.get("c"), [str(q) for q in D["slots"]], D.get("slot"), D.get("n"), D.get("uv")))
    json.dump(man, open(F + "/manifest.json", "w"), indent=1); print("FBX", len(man), "meshes", sum(m["tris"] for m in man.values()), "triangles")
