"""The four shops' light in lux, before and after 29 Dec 2026, on their real meshes: UE 5.5's falloff, the walls' shadows, no bounce. Reads mt_loader/plugins/shop_light.hpp.
    blender -b --factory-startup -P dc_work/shops/light_check.py"""
import bpy, re, os
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
W = os.path.dirname(os.path.abspath(__file__)) + "/.."; SRC = open(W + "/../mt_loader/plugins/shop_light.hpp", encoding="utf8").read(); REACH = float(re.search(r"kReach = (\d+)", SRC)[1]) / 100
new = lambda n: [(V((x / 100, -y / 100, z / 100)), v, r / 100, "fill" if r else "spot") for x, y, z, v, r in (map(lambda s: float(s.strip(" f")), m.split(",")) for m in re.findall(r"\{([-\d., f]+)\}", re.search(rf"k{n}\[\] = \{{(.*)\}};", SRC)[1]))]
old = lambda pts, cd, r, kind: [(V((x, y, z)), cd, r, kind) for x, y, z in pts]   # "round" with shadows, "bare" without
SHOPS = {   # file, inside (x, y half, ceiling), what was there
    "Explorer": ("explore/shop/SM_EX_ExplorerShop", (.3, 8.1, 4.2, 3.6), old([(x, y, 2.85) for x in (1.9, 6.5) for y in (-2.15, 2.15)], 150, 10, "round")),
    "Electric": ("electrician/shop/SM_EL_Shop", (.4, 11.6, 8.6, 5.0), old([(x, y, 4.3) for x in (3.3, 8.5) for y in (-5.5, 0, 5.5)], 260, 10, "bare")),
    "Dive": ("shops/SM_BT_DiveShop", (.3, 7.3, 4.2, 3.5), []), "Boat": ("shops/SM_BT_FishingShop", (.3, 8.1, 4.7, 3.6), [])}


def lux(bvh, p, n, lamps):
    e = 0
    for q, v, r, kind in lamps:
        d = q - p; D = d.length; u = d / D; c = n.dot(u)
        if c <= 0 or D >= r and kind != "spot" or D >= REACH and kind == "spot": continue
        if kind == "fill": e += v * (1 - (D / r) ** 2) * c; continue
        f = v * (1 - (D / (REACH if kind == "spot" else r)) ** 4) ** 2 / D ** 2 * c
        if kind == "spot": co, ci = np.cos(np.radians([80, 65])); f *= min(1, max(0, (u.z - co) / (ci - co))) ** 2
        if f and kind != "bare" and bvh.ray_cast(p + n * .01, u, D - .02)[0]: f = 0
        e += f
    return e


res = {}
for name, (f, (x0, x1, y1, top), before) in SHOPS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f"{W}/{f}.fbx"); vs, fs = [], []
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        b = len(vs); vs += [o.matrix_world @ v.co for v in o.data.vertices]
        fs += [[b + i for i in p.vertices] for p in o.data.polygons if "Glass" not in o.material_slots[p.material_index].material.name]   # glass casts no shadow
    size = max(v.x for v in vs); k = .01 if size > 100 else 1; vs = [v * k for v in vs]; bvh = BVHTree.FromPolygons(vs, fs); after = new(name); up = V((0, 0, 1))
    def look(what, pts, n):
        a, b = ([lux(bvh, p, n, l) for p in pts] for l in (before, after)); res[name, what] = np.mean(b), max(b); print(f"LUX {name:9s}{what:28s}{len(pts):4d} points  before {np.mean(a):7.2f} (max {max(a):7.1f})   after {np.mean(b):6.3f} (max {max(b):6.3f})")
    grid = [(x, y) for x in np.arange(x0 + .3, x1, .5) for y in np.arange(-y1 + .3, y1, .5)]; floor, high, ceil = [], [], []
    for x, y in grid:
        h = bvh.ray_cast(V((x, y, 2.2)), -up)
        if h[0] and h[1].z > .9 and h[0].z > -.05: (floor if h[0].z < .1 else high if .75 < h[0].z < 1.3 else []).append(h[0])
        h = bvh.ray_cast(V((x, y, 2.6)), up)
        if h[0] and h[1].z < -.8 and h[0].z > top - .3: ceil.append(h[0])
    look("floor", floor, up); high and look("counters", high, up); look("ceiling", ceil, -up)
    look("ground behind closed walls", [V((x, y, -.05)) for x in np.arange(-5, -.5, .5) for y in np.arange(-y1, y1, .8)] + [V((x, s * y, -.05)) for x in np.arange(3, size - 1.5, .6) for y in np.arange(y1 + 1, y1 + 6, .6) for s in (-1, 1)], up)
    look("pavement 1.5-8 m in front", [V((size + a, y, -.05)) for a in np.arange(1.5, 8, .6) for y in np.arange(-y1, y1, .6)], up)
    for q, v, r, kind in after:   # the brightest thing each lamp hits: a buoy hanging right under a lantern would glare
        if kind != "spot": continue
        hits = [(v / max(h[3], .01) ** 2, h) for t in range(0, 76, 5) for a in range(0, 360, 10) if (h := bvh.ray_cast(q, V((np.sin(np.radians(t)) * np.cos(np.radians(a)), np.sin(np.radians(t)) * np.sin(np.radians(a)), -np.cos(np.radians(t))))))[0]]
        e, h = max(hits, key=lambda x: x[0]); print(f"LUX {name} lamp {q.x:.1f} {-q.y:.1f} {q.z:.2f}: nearest thing {h[3]:.2f} m at {h[0].x:.2f} {-h[0].y:.2f} {h[0].z:.2f}, {e:.0f} lux"); assert e < 60, "glare"
for name in SHOPS: assert .6 < res[name, "floor"][0] < 1.8 and res[name, "ground behind closed walls"][1] < .05 and res[name, "pavement 1.5-8 m in front"][0] < .15 * res[name, "floor"][0], (name, "leaks or wrong level")
print("LUX ok")
