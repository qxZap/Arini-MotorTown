"""blender -b -P stills.py: Workbench stills, before/after per site and the picture boards -> _*.png here; sheet.py joins them."""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector
H = os.path.dirname(os.path.abspath(__file__)); DC = os.path.dirname(os.path.dirname(H)); MET = DC + "/metropolis"; CZ = 5.06
sys.path[:0] = [H]; L = json.load(open(MET + "/layout.json")); LOTS = json.load(open(H + "/lots.json")); PLAN = json.load(open(MET + "/level_merge/level_merge_grounds29.json"))["levels"]; Z = np.load(H + "/grounds.npz")
sys.path.insert(0, MET); import design
_W = lambda a, b: np.array([float(k) * 100 for k in design.to_world(a, b)])
_A = _W(0, 0); _I = np.linalg.inv(np.array([_W(1, 0) - _A, _W(0, 1) - _A]) / 1000)
def uv(X, Y): return (np.array([X - 512003.0, Y + 123148.0]) - _A) @ _I
def frame(site):                                      # as grounds.frame, without shapely
    if site == "Police": S = json.load(open(DC + "/police/police.json"))["site"]; q = math.radians(S["yaw"]); c, s = math.cos(q), math.sin(q); a, b = S["building_at"]; f = lambda x, d: (S["corner_uv"][0] + (a - x) * c - (b - d) * s, S["corner_uv"][1] + (a - x) * s + (b - d) * c); i = 11
    else: S = json.load(open(DC + f"/dealership/dealership_bays{'_eu' if site == 'EU' else ''}.json", encoding="utf8"))["site"]; q = math.radians(S["yaw"]); c, s = math.cos(q), math.sin(q); a, b = S["offset"]; f = lambda x, d: (S["corner_uv"][0] + (a + x) * c - (b + d) * s, S["corner_uv"][1] + (a + x) * s + (b + d) * c); i = S["lot"]
    o = np.array(f(0, 0)); M = np.array([np.array(f(1, 0)) - o, np.array(f(0, 1)) - o]); return i, o, np.linalg.inv(M)
def soup(n, P, C):
    P = np.asarray(P, "f4") * (1, -1, 1); k = len(P); me = bpy.data.meshes.new(n); me.from_pydata(P.reshape(-1, 3).tolist(), [], np.arange(k * 3).reshape(-1, 3).tolist()); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); C = np.c_[C, np.ones(k)]; ca.data.foreach_set("color_srgb", np.repeat(C.astype("f4"), 3, 0).ravel()); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
def street(site, f):
    i, o, I = frame(site); z = np.load(MET + "/" + f); p = np.array(L["parking"][i]["poly"]); lo, hi = p.min(0) - 60, p.max(0) + 60; P, C = [], []
    for k in z.files:
        if k[0] != "V": continue
        T = z[k][z["T" + k[1:]]]; m = (T[..., 0].max(1) > lo[0]) & (T[..., 0].min(1) < hi[0]) & (T[..., 1].max(1) > lo[1]) & (T[..., 1].min(1) < hi[1]) & (T[..., 2].max(1) > 4.9)
        if m.any(): P.append(T[m]); C.append(z["C" + k[1:]][m])
    P, C = np.concatenate(P).astype(float), np.concatenate(C)[:, :3]; q = (P[..., :2] - o) @ I; return np.concatenate([q, P[..., 2:] - CZ], -1), C
def cam(e, t, lens, wh):
    s = bpy.context.scene; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); c.location = (e[0], -e[1], e[2]); c.rotation_euler = (Vector((t[0], -t[1], t[2])) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = lens; c.data.clip_end = 2000; s.camera = c; s.render.resolution_x, s.render.resolution_y = wh
def shoot(out, color):
    s = bpy.context.scene; s.render.engine = "BLENDER_WORKBENCH"; d = s.display.shading; d.light = "STUDIO"; d.color_type = color; d.show_shadows = color == "VERTEX"; d.show_cavity = False; s.view_settings.view_transform = "Standard"; s.world = bpy.data.worlds.new("w"); d.background_type = "VIEWPORT"; d.background_color = (.62, .72, .82); s.render.filepath = f"{H}/_{out}.png"; bpy.ops.render.render(write_still=True)
def fbx(p):
    a = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p)
    for o in set(bpy.data.objects) - a:
        if o.type == "MESH":
            me = o.data; ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); me.color_attributes.active_color = ca; c = np.ones((len(me.loops), 4), "f4")
            for q in me.polygons:
                m = me.materials[q.material_index]; b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None; col = list(b.inputs["Base Color"].default_value)[:3] if b else list(m.diffuse_color)[:3]
                for li in q.loop_indices: c[li, :3] = col
            ca.data.foreach_set("color", c.ravel())
VIEW = {"EU": ((120, 120, 75), (40, 22, 0)), "US": ((-75, 95, 70), (28, 22, 0)), "Police": ((-95, 105, 75), (-8, 30, 0))}
MESH = {"EU": [f"{DC}/dealership/out/EU/SM_DLR_EU_{k}.fbx" for k in ("Building", "Lot")], "US": [f"{DC}/dealership/out/US/SM_DLR_US_{k}.fbx" for k in ("Building", "Lot")], "Police": [f"{DC}/police/out/SM_POL_{k}.fbx" for k in ("Building", "Lot")]}
G = (.22, .40, .13)
def tree(P, C, x, d, h, r, col):
    a = np.arange(10) * math.pi / 5; ring = [(x + r * math.cos(t), d + r * math.sin(t), h * .28) for t in a]
    for k in range(10): P.append([ring[k], ring[(k + 1) % 10], (x, d, h)]); C.append(col)
for s in VIEW if "boards" not in sys.argv else ():
    for w, f in (("before", "surface_mesh.npz.bak_2026-12-29_grounds"), ("after", "surface_mesh.npz")):
        bpy.ops.wm.read_factory_settings(use_empty=True); P, C = street(s, f); soup("street", P, C); [fbx(p) for p in MESH[s]]; i, o, I = frame(s); P, C = [], []
        if w == "after":
            V, T, c = Z["V_" + s], Z["T_" + s], Z["C_" + s].copy(); g = np.all(abs(c - np.array([.24, .40, .16], "f4")) < 1e-4, 1); soup("ground", V[T], c)
            for r in [r for e in PLAN.values() for r in e["add"]]:
                if f"Mangalia_{'PoliceGround' if s == 'Police' else s + 'DealerGround'}_" not in r["actor_label"]: continue
                x, d = (np.array(uv(r["X"], r["Y"])) - o) @ I
                if "Tree" in r["actor_label"]: tree(P, C, x, d, 8 * r["ScaleX"], 2.4 * r["ScaleX"], (.16, .34, .12))
                elif "Bush" in r["actor_label"]: tree(P, C, x, d, 1.2, .9, (.20, .42, .16))
                else: tree(P, C, x, d, 9, .25, (.4, .4, .4))
        else:
            for r in LOTS:
                if r["lot"] == i and r["key"] in ("ParkingSmall", "EVCharger"): x, d = (np.array([r["u"], r["v"]]) - o) @ I; b = [(x - 1.2, d - 2.3, .06), (x + 1.2, d - 2.3, .06), (x + 1.2, d + 2.3, .06), (x - 1.2, d + 2.3, .06)]; P += [[b[0], b[1], b[2]], [b[0], b[2], b[3]]]; C += [(.1, .45, .95)] * 2
        soup("things", P, C); cam(*VIEW[s], 30, (1280, 760)); shoot(f"{s}_{w}", "VERTEX"); print("STILL", s, w)
for i, views in (("EU", {"wall": ((9.0, 20.8, 1.9), (.4, 20.8, 2.2), 24), "posters": ((36.4, 7.0, 1.9), (36.4, 16, 2.3), 22), "rally": ((63.5, 6, 1.9), (66, 16, 2.2), 24)}), ("US", {"wall": ((13.6, 6.0, 1.9), (13.6, 17, 3.6), 24), "tv": ((32, 6.5, 1.8), (32, 14, 2.2), 24)})):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f"{DC}/dealership/out/{i}/SM_DLR_{i}_Interior.fbx"); INFO = json.load(open(f"{DC}/dealership/out/{i}/dealer.json"))["mats"]
    for m in bpy.data.materials:
        n = m.name; m.use_nodes = True; m.diffuse_color = (*INFO[n]["c"], 1)
        if n.startswith("M_BT_Print_"):
            t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{DC}/dealership/out/prints/T_DLR_P_{i}_{n[11:]}.png"); m.node_tree.nodes.active = t; m.node_tree.links.new(t.outputs[0], next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        else: m.node_tree.nodes.active = None
    for k, (e, t, l) in views.items(): cam(e, t, l, (960, 600)); shoot(f"board_{i}_{k}", "TEXTURE"); print("STILL", i, k)
