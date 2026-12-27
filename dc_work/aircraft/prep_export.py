"""Aircraft lab (24 Dec 2026 night): the procedural look-stage models in dc_work/factory/aircraft (cessna.blend, airliner.blend,
aclib.py; vertex colours, glass = vertex alpha, every part's origin = its pivot) -> one FBX per part for the UE import.
  - each part exported alone at the origin (its pivot), so a vehicle component placed at the pivot shows it in place
  - glass faces (vertex alpha < 0.9) go to material slot "Windows" (vanilla car glass in UE), the rest to "Body"
    (a vertex-colour material); colours exported LINEAR (the FBX value reaches UE's VertexColor node raw)
  - parts.json: per part the pivot in UE cm (Blender y = -Unreal y) and its size
blender -b -P prep_export.py -- <craft> [<craft> ...]      (craft = cessna | airliner)"""
import bpy, bmesh, json, os, sys
from mathutils import Vector


def pct(vals, q):
    v = sorted(vals); return v[min(len(v) - 1, max(0, int(q * (len(v) - 1))))]


def region_box(vs, cond, lo=0.02, hi=0.98, fix=None):
    """the box holding the [lo, hi] share of the body vertices that pass cond, per axis (Blender metres); fix overrides"""
    p = [v for v in vs if cond(v)]
    if len(p) < 8: return None
    b = [[pct([v[i] for v in p], lo) for i in range(3)], [pct([v[i] for v in p], hi) for i in range(3)]]
    for (k, i), val in (fix or {}).items(): b[k][i] = val
    return b


# 25 Dec 2026 night (in game): convex decomposition of a whole body hugged the fixed gear's tyres, the gear pods and the
# tail cone, so the plane rested on its hull instead of its physics wheels (it would not roll; the airliner sat 7.8 deg
# nose up on its tail). The bodies now carry hand-shaped UCX boxes: fuselage, wing, tail -- never below the belly.
def ucx_boxes(name, vs):
    a = abs
    if name == "SM_Cessna_Body":
        boxes = [region_box(vs, lambda v: a(v.y) < 0.7 and -1.0 < v.x < 4.45 and v.z > 1.0, fix={(0, 2): 1.06, (0, 1): -0.64, (1, 1): 0.64}),
                 region_box(vs, lambda v: a(v.y) < 0.5 and -5.3 < v.x < -1.0 and v.z > 1.2, 0.05, 0.95),
                 region_box(vs, lambda v: a(v.y) > 0.9 and v.z > 2.35, 0.0, 1.0),
                 region_box(vs, lambda v: v.x < -4.2 and a(v.y) > 0.4 and v.z < 2.3, 0.0, 1.0),
                 region_box(vs, lambda v: v.x < -4.0 and a(v.y) < 0.12 and v.z > 2.15, 0.0, 1.0)]
    elif name == "SM_Airliner_Body":
        nac = lambda v: 4.1 < a(v.y) < 6.3 or 8.5 < a(v.y) < 10.7
        # air7 (the user: a walkable cabin): the fuselage box made hollow -- belly under the deck (ZF 3.0), the two walls (the
        # left one open at the passenger door, x -4.75..-3.65), the ceiling (5.0), a rear wall at the cabin's end and the nose
        # ahead of the panel; the cabin and cockpit floors are the Interior mesh's own collision
        boxes = [[[-11.5, -2.0, 1.3], [12.4, 2.0, 2.95]],
                 [[-7.0, 1.82, 2.95], [-4.75, 2.0, 5.0]], [[-3.65, 1.82, 2.95], [10.6, 2.0, 5.0]], [[-7.0, -2.0, 2.95], [10.6, -1.82, 5.0]],
                 [[-7.0, -1.9, 5.0], [10.6, 1.9, 5.45]], [[-11.5, -2.0, 2.95], [-7.0, 2.0, 5.45]],
                 region_box(vs, lambda v: a(v.y) < 2.0 and 10.6 < v.x < 12.4 and v.z > 2.95, 0.0, 1.0),
                 region_box(vs, lambda v: a(v.y) < 1.6 and v.x < -11.5 and v.z > 2.2, 0.02, 0.98),
                 region_box(vs, lambda v: a(v.y) > 2.2 and not nac(v) and v.z > 1.8 and v.x > -6, 0.01, 0.99),
                 region_box(vs, lambda v: v.x < -12.5 and a(v.y) > 1.3, 0.0, 1.0),
                 region_box(vs, lambda v: v.x < -11.5 and a(v.y) < 0.3 and v.z > 5.2, 0.0, 1.0)]
    elif name == "SM_HeliM_Body":
        # air6: the cabin stays hollow (people walk in over the ramp on the Interior mesh's own collision): belly under the
        # floor (ZF 1.5), thin cabin walls, roof + engines over the ceiling (3.62), nose ahead of the panel, sponsons, boom
        boxes = [[[-3.25, -1.45, 0.82], [4.3, 1.45, 1.45]],
                 [[-3.25, 1.38, 1.45], [3.0, 1.45, 3.62]], [[-3.25, -1.45, 1.45], [3.0, -1.38, 3.62]],
                 region_box(vs, lambda v: -3.3 < v.x < 3.6 and v.z > 3.68, 0.0, 1.0, fix={(0, 2): 3.68}),
                 region_box(vs, lambda v: v.x > 4.35, 0.0, 1.0),
                 region_box(vs, lambda v: a(v.y) > 1.5 and v.z < 1.6 and -2.4 < v.x < -0.2 and v.y > 0, 0.0, 1.0),   # air9: sponsons 1.6 m aft
                 region_box(vs, lambda v: a(v.y) > 1.5 and v.z < 1.6 and -2.4 < v.x < -0.2 and v.y < 0, 0.0, 1.0),
                 [[-3.9, -1.3, 1.2], [-3.25, 1.3, 1.45]],                         # belly upsweep under the floor deck to the ramp hinge
                 region_box(vs, lambda v: v.x < -5.6 and a(v.y) < 1.0, 0.0, 1.0),
                 region_box(vs, lambda v: -5.6 <= v.x < -3.25 and v.z > 3.62, 0.0, 1.0, fix={(0, 2): 3.62})]   # air7: over the ramp only from the ceiling up (it shut the way in at 2.6 m)
    else:
        return []
    return [b for b in boxes if b]


# air6 (25 Dec 2026, the user: interior paint independent of the outside): paintable faces -> their own slots on the game's
# M_Body (painted by the row's ColorSlots, keyed by slot name). Exact colour matches only: aclib's darker() grooves and every
# other colour stay on the vertex-colour slot "Body". (sRGB colours as the craft scripts write them.)
CHANNELS = {
    "heli_medium": {"Body": [("Body_0", (0.95, 0.42, 0.06)), ("Body_1", (0.93, 0.93, 0.9))],
                    "Interior": [("Interior_0", (0.66, 0.67, 0.66)), ("Interior_0", (0.84, 0.84, 0.81)),
                                 ("Interior_1", (0.2, 0.32, 0.5)), ("Interior_2", (0.16, 0.24, 0.38))]},
    "cessna": {"Body": [("Body_0", (0.88, 0.88, 0.86)), ("Body_1", (0.12, 0.3, 0.68))],
               "Interior": [("Interior_0", (0.62, 0.6, 0.56)), ("Interior_0", (0.82, 0.8, 0.76)),
                            ("Interior_1", (0.42, 0.36, 0.3)), ("Interior_2", (0.32, 0.27, 0.22))]},
    "airliner": {"Body": [("Body_0", (0.78, 0.8, 0.82)), ("Body_1", (0.93, 0.93, 0.9)), ("Body_2", (0.1, 0.22, 0.5)), ("Body_3", (0.62, 0.64, 0.66))],
                 "Interior": [("Interior_0", (0.86, 0.83, 0.74)), ("Interior_0", (0.92, 0.91, 0.86)),
                              ("Interior_1", (0.6, 0.14, 0.16)), ("Interior_2", (0.48, 0.1, 0.12))]},
}
def channel_of(craft, part, col):
    kind = "Interior" if part.endswith("_Interior") else "Body"   # air7: doors, gear doors, the stair's door panel paint with the body
    for slot, c in CHANNELS.get(craft, {}).get(kind, []) if kind else []:
        if all(abs(a - b ** 2.2) < 0.004 for a, b in zip(col[:3], c)): return slot
    return None


def add_box(name, b):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    (x0, y0, z0), (x1, y1, z1) = b
    vv = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vv[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o
SRC = "D:/MTLiveMap/dc_work/factory/aircraft"
OUT = "D:/MTLiveMap/dc_work/aircraft/fbx"
os.makedirs(OUT, exist_ok=True)
crafts = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["cessna", "airliner"]
pj = os.path.join(OUT, "parts.json")
parts = json.load(open(pj)) if os.path.exists(pj) else {}
for craft in crafts:
    bpy.ops.wm.open_mainfile(filepath=f"{SRC}/{craft}.blend")
    mb, mw = bpy.data.materials.new("Body"), bpy.data.materials.new("Windows")
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("SM_")]
    for o in objs:
        o.rotation_euler = (0, 0, 0)          # the blends are saved in a render pose (doors open...): parts ship closed/extended
    bpy.context.view_layer.update()
    for o in objs:
        me = o.data
        me.materials.clear(); me.materials.append(mb); me.materials.append(mw)
        col = me.color_attributes.get("Col")
        nglass = 0; chans = {}
        for p in me.polygons:
            a = sum(col.data[li].color[3] for li in p.loop_indices) / max(1, len(p.loop_indices)) if col else 1.0
            p.material_index = 1 if a < 0.9 else 0
            nglass += a < 0.9
            ch = channel_of(craft, o.name, col.data[p.loop_indices[0]].color) if col and a >= 0.9 else None
            if ch:
                if ch not in chans:
                    chans[ch] = len(me.materials); m_ = bpy.data.materials.get(ch) or bpy.data.materials.new(ch); me.materials.append(m_)
                p.material_index = chans[ch]
        if chans: print("CHANNELS", o.name, {k: sum(p.material_index == i for p in me.polygons) for k, i in chans.items()})
        if True:   # always: aclib parts carry no real UVs
            bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003); bpy.ops.object.mode_set(mode="OBJECT")
        piv = o.location.copy()
        o.location = (0, 0, 0)
        bpy.context.view_layer.update()
        extra = []
        for i, b in enumerate(ucx_boxes(o.name, [v.co for v in me.vertices])):
            extra.append(add_box(f"UCX_{o.name}_{i:02d}", b))
            print("UCX", o.name, i, [[round(x, 2) for x in c] for c in b])
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        for e in extra: e.select_set(True)
        bpy.ops.export_scene.fbx(filepath=f"{OUT}/{o.name}.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
                                 add_leaf_bones=False, colors_type="LINEAR")
        vs = [v.co for v in me.vertices]
        mn = [min(v[i] for v in vs) for i in range(3)]; mx = [max(v[i] for v in vs) for i in range(3)]
        parts[o.name] = {"craft": craft, "pivot_cm": [round(piv.x * 100, 1), round(-piv.y * 100, 1), round(piv.z * 100, 1)],
                         "local_min_cm": [round(mn[0] * 100, 1), round(-mx[1] * 100, 1), round(mn[2] * 100, 1)],
                         "local_max_cm": [round(mx[0] * 100, 1), round(-mn[1] * 100, 1), round(mx[2] * 100, 1)],
                         "tris": sum(len(p.vertices) - 2 for p in me.polygons), "glass_faces": nglass}
        for e in extra: bpy.data.objects.remove(e)
        parts[o.name]["ucx"] = len(extra)
        o.location = piv
        print("PART", o.name, parts[o.name])
json.dump(parts, open(pj, "w"), indent=1)
print("WROTE", pj, len(parts))
