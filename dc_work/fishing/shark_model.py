"""shark_model.py (26 Dec 2026): the giant shark as ONE cargo, SM_BT_GiantShark (UCX hulls included).

    blender -b --factory-startup -P dc_work/fishing/shark_model.py

From the swallow feature's closed shark (dc_work/sealife/swallow/fbx/SM_SW_Shark_Full.fbx, mouth shut, vertex colours):
LENGTH chosen so it goes lengthwise through the trawler's hold opening (trawler.py HATCH: 4.32 x 3.00 m) with CLEAR at each
end, GIRTH fatter than life (it is a 3 t animal), the pectoral fins raised so it lies on its belly, two lifting bands round
the body (the crane's two lines hold them: fishing.hpp kSharkBand). Nose +X, origin = middle of the length, under the belly.
Writes fbx_game/SM_BT_GiantShark.fbx and shark.json (the sizes fishing.hpp's constants and shark_check.cpp are checked against).
"""
import json, math, os
import bmesh, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); DC = os.path.dirname(HERE)
OPEN_L, OPEN_W, CLEAR = 4.32, 3.00, 0.10
LENGTH, GIRTH = OPEN_L - 2 * CLEAR, 1.5
BANDS = (0.66, -0.52)          # x of the two bands, m: clear of the pectoral, dorsal and second dorsal fins
NAME = "SM_BT_GiantShark"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(DC, "sealife", "swallow", "fbx", "SM_SW_Shark_Full.fbx"))
ob = next(o for o in bpy.data.objects if o.type == "MESH")
bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
col = bm.loops.layers.color.get("Col") or bm.loops.layers.color[0]
xs = [v.co.x for v in bm.verts]; k = LENGTH / (max(xs) - min(xs)); mid = (max(xs) + min(xs)) / 2
for v in bm.verts:
    x, y, z = v.co
    if 0.4 < x < 1.3 and abs(y) > 0.5: z += (abs(y) - 0.5) * 0.42         # the pectoral fins: flat out, not drooping
    v.co = ((x - mid) * k, y * k * GIRTH, z * k * GIRTH)
belly = min(v.co.z for v in bm.verts if abs(v.co.x) < 1.0)
for v in bm.verts: v.co.z = max(v.co.z - belly, 0.0)                      # the lower tail lobe rests on the deck too
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
body = [v.co.copy() for v in bm.verts]


def section(x, half=0.05):
    """the body's outline at x (fins left out): convex hull in y, z"""
    p = [c for c in body if abs(c.x - x) < half]
    if len(p) < 12: p = [c for c in body if abs(c.x - x) < 2 * half]
    h = bmesh.new()
    vs = [h.verts.new((0, c.y, c.z)) for c in p]
    cy = 0.0; cz = (min(c.z for c in p) + max(c.z for c in p)) / 2
    h.free()
    out = []
    for i in range(24):
        a = 2 * math.pi * i / 24; d = (math.cos(a), math.sin(a))
        out.append((d, max((c.y - cy) * d[0] + (c.z - cz) * d[1] for c in p)))
    # support function -> polygon points (intersection of neighbouring support lines)
    pts = []
    for (d0, r0), (d1, r1) in zip(out, out[1:] + out[:1]):
        det = d0[0] * d1[1] - d0[1] * d1[0]
        pts.append((cy + (r0 * d1[1] - r1 * d0[1]) / det, cz + (d0[0] * r1 - d1[0] * r0) / det, d0, d1))
    return pts


def band(x, w=0.12):
    """a closed ring: inner side 1 cm inside the skin, outer 1.5 cm proud of it; its top's height is returned"""
    pts = section(x); n = len(pts); rings = []
    for off, xx in ((-0.01, x - w / 2), (0.015, x - w / 2), (0.015, x + w / 2), (-0.01, x + w / 2)):
        r = []
        for y, z, d0, d1 in pts:
            m = Vector((d0[0] + d1[0], d0[1] + d1[1])).normalized()
            r.append(bm.verts.new((xx, y + m.x * off, max(z + m.y * off, 0.0005 * (1 + off)))))
        rings.append(r)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(n):
            f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            for l in f.loops: l[col] = (0.75, 0.32, 0.02, 1.0)              # orange webbing
    return max(v.co.z for r in rings for v in r)


tops = [band(x) for x in BANDS]
bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bad = [e for e in bm.edges if not e.is_manifold]
assert not bad, f"{len(bad)} open edges"
vol = bm.calc_volume()
me = bpy.data.meshes.new(NAME); bm.to_mesh(me)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
mat = bpy.data.materials.new("Shark"); me.materials.clear(); me.materials.append(mat)
for p in me.polygons: p.material_index = 0
ob = bpy.data.objects.new(NAME, me); bpy.context.scene.collection.objects.link(ob)
hulls = []


def hull(pts):
    h = bmesh.new()
    for p in pts: h.verts.new(p)
    r = bmesh.ops.convex_hull(h, input=h.verts[:])
    bmesh.ops.delete(h, geom=[v for v in h.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(h, faces=h.faces[:])
    assert len(h.faces) >= 4
    m = bpy.data.meshes.new(f"UCX_{NAME}_{len(hulls):02d}"); h.to_mesh(m); h.free()
    o = bpy.data.objects.new(m.name, m); bpy.context.scene.collection.objects.link(o); hulls.append(o)


x0, x1 = -LENGTH / 2, LENGTH / 2
cuts = [x0 + 0.34, -1.1, -0.35, 0.4, 1.15, x1]                              # five body slices, then the tail and the fins
for a, b in zip(cuts, cuts[1:]):
    ring = []
    for x in (a + 0.02, (a + b) / 2, b - 0.02):
        near = [c for c in body if abs(c.x - x) < 0.09]
        cz = sorted(c.z for c in near)[len(near) // 2]; r = sorted(math.hypot(c.y, c.z - cz) for c in near)
        ring += [(a if x < (a + b) / 2 - 0.01 else b if x > (a + b) / 2 + 0.01 else c.x, c.y, c.z) for c in near if math.hypot(c.y, c.z - cz) <= 1.45 * r[len(r) // 2]]
    hull(ring)
hull([c for c in body if c.x < x0 + 0.40])                                 # the tail fin
for s in (1, -1): hull([c for c in body if s * c.y > 0.36 and 0.2 < c.x < 0.95])   # pectorals
lo = [min(v.co[i] for v in me.vertices) for i in range(3)]; hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
hlo = [min(v.co[i] for o in hulls for v in o.data.vertices) for i in range(3)]; hhi = [max(v.co[i] for o in hulls for v in o.data.vertices) for i in range(3)]
assert abs(hi[0] - lo[0] - LENGTH) < 0.01 and hi[1] - lo[1] < OPEN_W and lo[2] >= 0
assert hlo[0] >= lo[0] - 1e-3 and hhi[0] <= hi[0] + 1e-3 and hlo[2] >= -1e-3, "a hull sticks out"
bpy.ops.object.select_all(action="SELECT"); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "fbx_game", NAME + ".fbx"), use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", colors_type="SRGB", use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False, object_types={"MESH"})
r = {"size_cm": [round((hi[i] - lo[i]) * 100, 1) for i in range(3)], "lo_cm": [round(v * 100, 1) for v in lo], "bands_cm": [[round(x * 100, 1), round(t * 100, 1)] for x, t in zip(BANDS, tops)],
     "opening_cm": [OPEN_L * 100, OPEN_W * 100], "clear_cm": [round((OPEN_L - hi[0] + lo[0]) * 50, 1), round((OPEN_W - hi[1] + lo[1]) * 50, 1)],
     "volume_m3": round(vol, 2), "tris": sum(len(p.vertices) - 2 for p in me.polygons), "hulls": len(hulls)}
json.dump(r, open(os.path.join(HERE, "shark.json"), "w"), indent=1)
print("SHARK", json.dumps(r))
