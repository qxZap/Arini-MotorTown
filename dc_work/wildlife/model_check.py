"""look at the animals offline, nothing of Unreal: blender -b -P dc_work/wildlife/model_check.py -- <out dir> [old] [cyc] [names...]
Rows per animal: side, front, 3/4, back 3/4 (idle frame 1) and 6 run frames; `old` uses animals.py.bak_2026-12-29_models. sheets: contact.py-free, one PNG per view."""
import bpy, sys, os, math, importlib.util, importlib.machinery
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[sys.argv.index("--") + 1:]; OUT = a[0]; old = "old" in a; cyc = "cyc" in a; coats = "coats" in a
f = os.path.join(HERE, "animals.py" + (".bak_2026-12-29_models" if old else "")); sys.path.insert(0, HERE)
ld = importlib.machinery.SourceFileLoader("animals", f); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("animals", ld)); ld.exec_module(m)
names = [x for x in a[1:] if x in m.SPECIES] or list(m.SPECIES); os.makedirs(OUT, exist_ok=True); m.clear(); sc = bpy.context.scene; B = m.build_all(names)
for d in B.values(): d[1].hide_render = True; d[1].data.attributes.active_color_name = "Col"; d[1].data.attributes.render_color_index = 0
sc.render.engine = "CYCLES" if cyc else "BLENDER_WORKBENCH"; sc.view_settings.view_transform = "Standard"
if cyc: sc.cycles.device = "CPU"; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.render.threads_mode = "FIXED"; sc.render.threads = 8
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "VERTEX"; sh.show_shadows = True; sh.show_cavity = False; sh.background_type = "WORLD" if hasattr(sh, "background_type") else sh.background_type
sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.color = (.55, .6, .62); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .68, .85, 1); bg.inputs[1].default_value = .8
bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.object; g.data.materials.append(m.flat_mat("g", (.42, .46, .36))); c = g.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
for x in c.data: x.color = (.42, .46, .36, 1)
g.data.attributes.active_color_name = "Col"
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3.2; s.data.angle = .02; sc.collection.objects.link(s)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
def shot(name, act, fr, az, el, path, res=(480, 380)):
    ao, ob, acts = B[name]; S = m.SPECIES[name]; ob.hide_render = False; ao.animation_data.action = acts[act]; sc.frame_set(fr)
    r = max(S["L"], S["H"]) * (1.02 if name != "Deer" else 1.18); c = Vector((S["L"] * .12, 0, S["H"] * (.66 if name not in ("Deer", "Horse") else .74 if name == "Deer" else .66)))
    if "_head" in path: h = ao.data.bones["head"]; c = (Vector(h.head_local) + Vector(h.tail_local)) / 2; r = (h.tail_local - h.head_local).length * 1.25
    e, z = math.radians(el), math.radians(az); D = Vector((math.cos(z) * math.cos(e), math.sin(z) * math.cos(e), math.sin(e))); cam.location = c + D * r * 4.1; cam.rotation_euler = (-D).to_track_quat("-Z", "Y").to_euler()
    s.rotation_euler = (math.radians(48), 0, z + math.radians(90 - 35)); sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; bpy.ops.render.render(write_still=True); ob.hide_render = True
if "gaps" in a:   # every frame of every clip: the hidden first ring of each leg and the tail's root must stay inside the body, or a hole opens
    from mathutils.bvhtree import BVHTree
    for n in names:
        ao, ob, acts = B[n]; mk = ob.get("marks") or {"body": [0, 42]}; nb = mk["body"][1]; bad = {}; low = 9
        for k, act in acts.items():
            ao.animation_data.action = act
            for f in range(1, int(act.frame_range[1]) + 1):
                sc.frame_set(f); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.data; V = [v.co.copy() for v in me.vertices]; low = min(low, min(v.z for v in V))
                T = BVHTree.FromPolygons(V[:nb], [tuple(p.vertices) for p in me.polygons if max(p.vertices) < nb])
                for part, (i0, c) in mk.items():
                    if part == "body": continue
                    for v in V[i0:i0 + c]:
                        co, nr, _, dist = T.find_nearest(v); out = (v - co).dot(nr)
                        if out > 0: bad[k, part] = max(bad.get((k, part), 0), out)
        print("GAPS", n, "lowest point %.3f m" % low, {q: round(v * 100, 1) for q, v in bad.items()} or "none")
    sys.exit()
for n in names:
    ao, ob, acts = B[n]
    if coats:
        for k in m.models.COATS: m.recolour(ob, k) if k else None; shot(n, "Walk", 5, -52, 12, f"{OUT}/{n}_coat_{k or 'Bay'}.png")
        continue
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons); print("TRIS", n, tris)
    for v, az, el in (("side", 90, 4), ("front", 0, 6), ("q", -48, 14), ("back", -140, 18), ("head", 52, 10)): shot(n, "Idle", 1, az, el, f"{OUT}/{n}_{v}.png")
    if True:
        e = int(acts["Run"].frame_range[1]); 
        for i in range(6): shot(n, "Run", 1 + round(i * (e - 1) / 6), -70, 8, f"{OUT}/{n}_run{i}.png")
