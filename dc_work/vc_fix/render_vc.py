# before / after pictures of what the four black materials draw.  blender -b -t 4 -P render_vc.py -- <outdir>
# "before": those slots pure black (what the shipped shader computes); "after": the stored vertex colours. Every other slot = its flat material's constant (w_matte_mats.py)
import bpy, sys, json, math
from mathutils import Vector
R = "D:/MTLiveMap/dc_work"; OUT = sys.argv[sys.argv.index("--") + 1]; ONLY = sys.argv[sys.argv.index("--") + 2:]
SLOTS = {k.rsplit("/", 1)[1]: dict(v) for k, v in json.load(open(R + "/vc_fix/scan.json"))["meshes"].items()}
FOUR = {"M_BT_VC", "M_BT_Net", "M_EX_VertexColor", "M_WL_Animal"}
FLAT = {"M_BT_PaintedSteel": (.035, .035, .04), "M_BT_PaintedSteelBig": (.035, .035, .04), "M_BT_Galvanised": (.40, .42, .44), "M_BT_Rope": (.41, .31, .16), "M_BT_GaugeFace": (.85, .85, .85), "M_DC_SeaLife": (.45, .5, .55)}
F, A, X, W = R + "/fishing/fbx_game/", R + "/anchor/fbx/", R + "/explore/", R + "/wildlife/fbx/"
SETS = {"crane_small": ([F + "SM_BT_NetCranePreview"], 35), "crane_big": ([F + "SM_BT_NetCraneBigPreview"], 35), "roller": ([F + "SM_BT_RollNetPreview"], 35), "winches": ([A + f"SM_BT_AnchorWinch{s}" for s in "SML"], 35),
        "compressor": ([A + "SM_BT_DiveCompressor"], 35), "trawl": ([F + "SK_BT_TrawlNet"], 60), "sack": ([F + "SM_BT_FishSack_Reef"], 35), "parachute": ([X + "chute/SM_EX_Parachute"], 35),
        "exitems": ([X + f"items/SM_EX_{n}" for n in ("ChutePack", "MapScroll", "Tracker")], 35), "deer": ([W + "SK_WL_Deer"], 55), "fox": ([W + "SK_WL_Fox"], 55), "tiger": ([W + "SK_WL_Tiger"], 55)}
def material(ue, after, col):
    m = bpy.data.materials.new(ue + str(after)); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .95; b.inputs["Specular IOR Level"].default_value = .15
    if ue in FLAT: b.inputs["Base Color"].default_value = (*FLAT[ue], 1)
    elif ue in FOUR and not after: b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    else: v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = col; nt.links.new(v.outputs[0], b.inputs["Base Color"])
    if ue == "M_BT_Net":
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(F + "T_BT_NetMask.png", check_existing=True); t.image.colorspace_settings.name = "Non-Color"
        g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .18; nt.links.new(t.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs["Alpha"])
    return m
for name, (files, yaw) in SETS.items():
    if ONLY and name not in ONLY: continue
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; x = 0; obs = []
    for f in files:
        old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f + ".fbx", colors_type="LINEAR" if f.startswith(X) else "SRGB", use_anim=False); new = [o for o in bpy.data.objects if o not in old]
        for o in [o for o in new if o.name.startswith("UCX")]: bpy.data.objects.remove(o); 
        ms = [o for o in bpy.data.objects if o not in old and o.type == "MESH"]; bpy.context.view_layer.update()
        P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
        d = Vector((x - lo.x, -(lo.y + hi.y) / 2, -lo.z)); x += (hi.x - lo.x) * 1.15
        for o in [o for o in bpy.data.objects if o not in old and not o.parent]: o.matrix_world.translation += d
        obs += [(o, SLOTS[f.rsplit("/", 1)[1]]) for o in ms]
    bpy.context.view_layer.update(); P = [o.matrix_world @ v.co for o, _ in obs for v in o.data.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2; r = (hi - lo).length / 2
    bpy.ops.mesh.primitive_plane_add(size=r * 40, location=(c.x, c.y, lo.z - r * .002)); g = bpy.data.materials.new("g"); g.use_nodes = True; n = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); n.inputs["Base Color"].default_value = (.42, .40, .36, 1); n.inputs["Roughness"].default_value = 1; bpy.context.object.data.materials.append(g)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .68, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .7
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3; s.data.angle = .02; s.rotation_euler = (math.radians(48), 0, math.radians(yaw - 25)); sc.collection.objects.link(s)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; e = math.radians(20); a = math.radians(yaw - 90); D = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); cam.data.lens = 60; cam.data.clip_end = r * 100; cam.data.clip_start = r / 100
    cam.rotation_euler = (-D).to_track_quat("-Z", "Y").to_euler(); cam.location = c + D * r * 5; sc.render.resolution_x, sc.render.resolution_y = 560, 420; bpy.context.view_layer.update()
    loc, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [q for p in P for q in p]); cam.location = loc + D * r * .15
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 32; sc.view_settings.view_transform = "Standard"
    names = [[m.name.split(".")[0] if m else "" for m in o.data.materials] for o, _ in obs]
    for after in (0, 1):
        for (o, sl), nn in zip(obs, names):
            for i, k in enumerate(nn): ue = next((v for q, v in sl.items() if q.split('_0')[0] == k or len(sl) == 1), None); assert ue, (o.name, k, sl); o.data.materials[i] = material(ue, after, o.data.color_attributes[0].name)
        sc.render.filepath = f"{OUT}/{name}_{after}.png"; bpy.ops.render.render(write_still=True)
    print("VCR", name, "ok", names)
