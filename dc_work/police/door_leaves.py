"""29 Dec 2026 (user: "the doors have no glass as part of the door, the front door is hard to aim at"): the glazed police doors as ONE leaf each: the game's
leaf + a pane in every opening (03: its hatch too) + one solid box over the whole leaf. The game's own leaves are only solid along the frame (door 06: an 11 cm edge), so F found nothing in the middle.
04 (bars) and 05 (solid) already have a full box and no opening: they stay the game's. -> out/leaves/SM_POL_Door_NN.fbx + leaves.json + the before/after picture.
    python dc_work/police/run.py -P dc_work/police/door_leaves.py"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import police as M
bpy, np = M.bpy, M.np; bpy.ops.wm.read_factory_settings(use_empty=True); M.mats(); O = HERE + "/out/leaves"; os.makedirs(O, exist_ok=True); out = {}; G = lambda n: np.load(f"{HERE}/geom/{n}.npz")["v"]
# openings measured with a 5 mm ray grid through the leaf (cm: x0 x1 z0 z1), the middle of the frame round them (y), the body of the leaf (= the outline of the game's own hulls)
LEAF = {"01": ([(30, 70, 107.5, 175)], 0, (0, -3.8, 0, 100, 3.9, 196.7)), "02": ([(58.5, 74.2, 104, 174.5)], 0, (0, -3.8, 0, 100, 3.9, 196.7)),
        "03": ([(16.5, 83.7, a, a + 26.8) for a in (16.6, 51.6, 118.6, 153.6)], 0, (0, -3.8, 0, 100, 3.9, 196.7)), "06": ([(11, 99.6, 13, 234)], -3.5, (0, -7.1, 0, 112, 0, 246.7))}
IN, T = 1.0, .6                                                                                                    # the pane goes 1 cm into the frame, 1.2 cm thick
def box(lo, hi): return [((lo, hi)[i >> 0 & 1][0], (lo, hi)[i >> 1 & 1][1], (lo, hi)[i >> 2 & 1][2]) for i in range(8)], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]   # outwards
def mesh(n, parts, mats):
    V, F, S, off = [], [], [], 0
    for v, f, m in parts: V += [(x / 100, -y / 100, z / 100) for x, y, z in v]; F += [tuple(reversed([i + off for i in q])) for q in f]; S += [m] * len(f); off += len(v)   # y flipped, so the winding too
    me = bpy.data.meshes.new(n); me.from_pydata(V, [], F); me.polygons.foreach_set("material_index", S); me.polygons.foreach_set("use_smooth", [False] * len(F)); [me.materials.append(m) for m in mats]; return me
def add(n, me, at=(0, 0, 0), yaw=0, s=(1, 1, 1)):
    o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler[2] = yaw * np.pi / 180; o.scale = s; return o
def join(objs, n):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = objs[0]; o.name = o.data.name = n; return o
pol, gl = M.MAT["police"], M.MAT["glass"]; pol.name = "Police"; gl.name = "Glass"; leaf = {}
def copy(n, at=(0, 0, 0)):
    me = M.load(n).copy(); me.materials.clear(); me.materials.append(pol); me.materials.append(gl); me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32)); return add(n, me, at)
for k, (holes, y, body) in LEAF.items():
    n = f"SM_POL_Door_{k}"; panes = [(*box((x0 - IN, y - T, z0 - IN), (x1 + IN, y + T, z1 + IN)), 1) for x0, x1, z0, z1 in holes]; g = add("panes", mesh("panes", panes, (pol, gl))); g.data.uv_layers.new(name="UVMap")
    assert all(np.dot(p.normal, p.center - g.data.vertices[(p.index // 6) * 8].co.lerp(g.data.vertices[(p.index // 6) * 8 + 7].co, .5)) > 0 for p in g.data.polygons), "pane inside out"
    o = join([copy(f"SM_Bld_Door_{k}"), g] + ([copy("SM_Bld_Door_03_Hatch_01", (.501, -.025, .92))] if k == "03" else []), n); leaf[k] = o; v, f = box(body[:3], body[3:]); c = add(f"UCX_{n}_00", mesh("ucx", [(v, f, 0)], ()))
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); c.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=f"{O}/{n}.fbx", use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    bpy.data.objects.remove(c); q = np.array([w.co for w in o.data.vertices]) * (100, -100, 100); assert len(o.data.materials) == 2, [m.name for m in o.data.materials]
    out[n] = dict(lo=q.min(0).tolist(), hi=q.max(0).tolist(), body=body, tris=sum(len(p.vertices) - 2 for p in o.data.polygons), panes=len(holes))
json.dump(out, open(O + "/leaves.json", "w"), indent=1); print("LEAVES", {k: (v["tris"], v["panes"]) for k, v in out.items()})
# ---- how much of each leaf F can find: rays from both sides (eye 60-200 cm away) at a grid over the leaf, against the solid parts. In the leaf's own frame, so closed and open are the same thing: the box turns with it.
H = {"01": [(0, -4, 0, 29, 4, 197), (29, -4, 175, 71, 4, 197), (70, -4, 0, 100, 4, 197), (29, -4, 0, 71, 4, 108)], "02": [(0, -4, 0, 58, 4, 197), (58, -4, 174, 74, 4, 197), (74, -4, 0, 100, 4, 197), (58, -4, 0, 74, 4, 104)],
     "03": [(0, -4, 0, 34, 4, 197), (34, -4, 104, 66, 4, 197), (66, -4, 0, 100, 4, 197), (34, -4, 0, 66, 4, 92)], "06": [(0, -7, 0, 11, 0, 247), (11, -7, 234, 100, 0, 247), (100, -7, 0, 112, 0, 247), (11, -7, 0, 100, 0, 13)]}   # the game's hulls, read from its files
def share(boxes, body):
    hit = tot = 0; bs = np.array(boxes, float)
    for ey in (-200, -120, -60, 60, 120, 200):
        for ex in np.linspace(body[0] - 30, body[3] + 30, 5):
            e = np.array([ex, ey, 165.]); X, Z = np.meshgrid(np.linspace(body[0] + 2, body[3] - 2, 24), np.linspace(20, body[5] - 5, 40)); d = np.stack([X.ravel(), np.full(X.size, (body[1] + body[4]) / 2), Z.ravel()], -1) - e; d = d * 1.3
            d[abs(d) < 1e-9] = 1e-9; t0 = (bs[:, None, :3] - e) / d; t1 = (bs[:, None, 3:] - e) / d; a = np.minimum(t0, t1).max(-1); b = np.maximum(t0, t1).min(-1); h = ((a <= b) & (a >= 0) & (a <= 1)).any(0); hit += h.sum(); tot += len(h)
    return hit / tot
for k, (_, _, body) in LEAF.items(): a, b = share(H[k], body), share([body], body); print(f"REACH door {k}: before {a:.0%} of the leaf, now {b:.0%}"); assert b == 1
# ---- picture: top = before, bottom = now; front door closed, front door open, 01, 02, 03
W = add("wall", mesh("w", [(*box((-60, 30, 0), (1290, 34, 330)), 0), (*box((-60, -200, -4), (1290, 34, 0)), 0)], [M.MAT["photo"]])); M.MAT["photo"].node_tree.nodes.clear(); M.MAT["photo"].diffuse_color = (.72, .55, .42, 1)
sh = []
for z, new in ((3.5, 0), (0, 1)):
    if z: sh.append(add("wall2", W.data, (0, 0, z)))
    def put(k, x, yaw, s=(1.15, 1, 1.2)):
        o = add("p", leaf[k].data if new else copy(f"SM_Bld_Door_{k}").data, (x, 0, z), yaw, s); o.location.y = .6 if yaw % 180 else .2
    for x, op in ((.2, 0), (3.6, 70)): put("06", x, -op, (1.21, 1, 1.08)); put("06", x + 2.78, 180 + op, (1.21, 1, 1.08))
    for x, k in ((7.2, "01"), (9.0, "02"), (10.8, "03")): put(k, x, 0)
for o in list(bpy.data.objects):
    if o.name.startswith(("SM_Bld", "SM_POL")): bpy.data.objects.remove(o)
S = bpy.context.scene; c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = 13.9; co = add("cam", c, (6.15, 20, 5.2)); co.rotation_euler = (np.radians(84), 0, np.pi); S.camera = co
S.render.engine = "BLENDER_WORKBENCH"; S.display.shading.color_type = "TEXTURE"; S.display.shading.light = "STUDIO"; S.display.shading.show_shadows = False; S.render.resolution_x, S.render.resolution_y = 1900, 1000; S.render.filepath = HERE + "/out/doors_before_after.png"; S.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True)
