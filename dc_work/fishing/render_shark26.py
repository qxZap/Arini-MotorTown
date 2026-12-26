"""render_shark26.py (26 Dec 2026): the giant shark's two previews, day light.

    blender -b --factory-startup -P dc_work/fishing/render_shark26.py -- <out dir>     (writes _raw pngs + shark26_px.json)
    python dc_work/fishing/render_shark26.py <out dir> <final dir>                     (labels -> BT_shark26_*.png)

Arm and hook gear: render_crane7.py's pieces and transforms; the shark by shark_roll.hpp's sharkPose (hanging: w 1, o 0).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "shark.json")))
HX0, HX1, HY = -9.60, -5.28, 1.50                                    # the clear opening (ray test on SM_Trawler_Walk.fbx)
MID = (HX0 + HX1) / 2
try: import bpy
except ImportError: bpy = None
if bpy:
    import math
    from mathutils import Vector
    src = open(os.path.join(HERE, "render_crane7.py"), encoding="utf-8").read().split("\nsc, cam = setup()")[0]
    exec(compile(src, "render_crane7.py", "exec"))
    sc, cam = setup(); sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.view_settings.view_transform = "Standard"

    def flat(name, col, rough=0.6):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; return m

    def fbx(path):
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        for o in [o for o in new if o.name.startswith("UCX")]: bpy.data.objects.remove(o); new.remove(o)
        return next(o for o in new if o.type == "MESH")

    shark = fbx(os.path.join(HERE, "fbx_game", "SM_BT_GiantShark.fbx"))
    m = flat("SharkSkin", (1, 1, 1), 0.35); nt = m.node_tree; vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = shark.data.color_attributes[0].name
    nt.links.new(vc.outputs["Color"], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    shark.data.materials.clear(); shark.data.materials.append(m); shark.hide_viewport = True
    hull = fbx(os.path.join(os.path.dirname(HERE), "factory", "trawler", "out", "SM_Trawler.fbx")); hull.hide_viewport = True
    for i, mm in enumerate(hull.data.materials):
        n = (mm.name if mm else "").lower()
        hull.data.materials[i] = flat("H%d" % i, (0.05, 0.12, 0.25) if "body_0" in n else (0.55, 0.57, 0.58) if "body" in n else (0.06, 0.08, 0.1) if "glass" in n or "window" in n else (0.4, 0.4, 0.42))
    bpy.ops.mesh.primitive_plane_add(size=400); sea = bpy.context.object; sea.data.materials.append(flat("Sea", (0.02, 0.10, 0.14), 0.25)); sea.hide_viewport = True

    # 1. hanging from the trawler's big arm: the t = 7 s pose, on an upright boat, the crane where the boat carries it
    p = next(q for q in POSES if q["case"] == "trawler_small_x2.5" and q["t"] == 7.0); s = p["s"]
    fo, fa = p["F"]; loc = lambda w: [sum((w[k] - fo[k]) * fa[i][k] for k in range(3)) for i in range(3)]
    F2 = [-1633.0, 0.0, 170.2]; put = lambda w: [F2[i] + v for i, v in enumerate(loc(w))]
    I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    top = put(p["whip"][0]); tip = [top[0], top[1], top[2] - 6 * s]; gear = [tip[0], tip[1], tip[2] - 60 * s]; thr = [tip[0], tip[1], tip[2] - 134 * s]
    b0, b1 = S["bands_cm"][1][0], S["bands_cm"][0][0]; at = [thr[0] - (b0 + b1) / 2, thr[1], thr[2] - 195.2]
    lines = [[[gear[0], gear[1] + sg * 7.66 * s, gear[2] - 28.43 * s], [at[0] + b, at[1], at[2] + 91.2]] for sg, b in ((-1, b0), (1, b1))]
    q = {**p, "F": [F2, I], "S3": [put(p["S3"][0]), p["S3"][1]], "hd": [0, 0, -1], "gear": [gear, I], "whip": [top, gear], "throat": thr, "lines": lines, "net": None}
    build(q)
    for o in [o for o in sc.collection.objects if not o.hide_viewport and o.data == TEMPL["bag"].data]: bpy.data.objects.remove(o)
    shark.matrix_world = M_ue(at, I) @ shark.matrix_world if False else Matrix.Translation((at[0] / 100, -at[1] / 100, at[2] / 100)) @ shark.matrix_world.copy()
    base = shark.matrix_world.copy()
    lowest = at[2]
    sea.location.z = 0.0 if not os.environ.get("SEA_Z") else float(os.environ["SEA_Z"])
    A = lambda v: v
    shoot(sc, cam, [(at[0] + F2[0]) / 2, at[1] / 2, thr[2] + 60], (-14, -13, 3.5), 28, os.path.join(OUT, "crane_raw.png"))
    shoot(sc, cam, [at[0], at[1], thr[2] - 50], (-3.2, -8.5, 1.4), 38, os.path.join(OUT, "crane_close_raw.png"))
    clear()

    # 2. in the hold opening: from above, and the boat cut open along its middle
    shark.matrix_world = Matrix.Translation((MID - at[0] / 100, at[1] / 100, 0.35 - at[2] / 100)) @ base
    px = {}
    from bpy_extras.object_utils import world_to_camera_view
    def ortho(name, eye, rot, scale, clip, pts):
        cam.data.type = "ORTHO"; cam.data.ortho_scale = scale; cam.location = eye; cam.rotation_euler = rot; cam.data.clip_start = clip; cam.data.clip_end = 100
        sc.render.filepath = os.path.join(OUT, name + "_raw.png"); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)
        px[name] = {k: [world_to_camera_view(sc, cam, Vector(v)).x * 1600, (1 - world_to_camera_view(sc, cam, Vector(v)).y) * 1000] for k, v in pts.items()}
    L2, W2, H = S["size_cm"][0] / 200, S["size_cm"][1] / 200, S["size_cm"][2] / 100
    ortho("top", (MID, 0, 12), (0, 0, 0), 7.2, 8.0, {"h0": (HX0, HY, 1.6), "h1": (HX1, -HY, 1.6), "s0": (MID - L2, W2, 1), "s1": (MID + L2, -W2, 1)})
    hull.hide_render = False
    ortho("side", (MID, -20, 0.2), (math.pi / 2, 0, 0), 10.5, 18.75, {"h0": (HX0, 0, 1.63), "h1": (HX1, 0, 1.63), "s0": (MID - L2, 0, 0.35), "s1": (MID + L2, 0, 0.35 + H), "f": (MID, 0, -2.0), "c": (MID, 0, 1.37)})
    json.dump(px, open(os.path.join(OUT, "shark26_px.json"), "w")); print("RENDERED")
else:
    from PIL import Image, ImageDraw, ImageFont
    raw, out = sys.argv[1], sys.argv[2]; px = json.load(open(os.path.join(raw, "shark26_px.json")))
    fnt = lambda n: ImageFont.truetype("arialbd.ttf", n)
    def dim(d, a, b, text, dx=0, dy=0, col=(255, 230, 60), size=26):
        d.line([a, b], fill=col, width=4); v = a[0] == b[0]
        for q in (a, b): d.line([(q[0] - 12, q[1]), (q[0] + 12, q[1])] if v else [(q[0], q[1] - 12), (q[0], q[1] + 12)], fill=col, width=4)
        x, y = (a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy; bb = d.textbbox((x, y), text, font=fnt(size), anchor="mm")
        d.rectangle([bb[0] - 6, bb[1] - 4, bb[2] + 6, bb[3] + 4], fill=(20, 24, 30)); d.text((x, y), text, font=fnt(size), fill=col, anchor="mm")
    c, sz = S["clear_cm"], S["size_cm"]
    T = Image.open(os.path.join(raw, "top_raw.png")).convert("RGB"); d = ImageDraw.Draw(T); q = px["top"]
    x0, y0, x1, y1 = q["h0"][0], q["h0"][1], q["h1"][0], q["h1"][1]; sx0, sy0, sx1, sy1 = q["s0"][0], q["s0"][1], q["s1"][0], q["s1"][1]
    dim(d, (x0, y1 + 45), (x1, y1 + 45), f"opening {S['opening_cm'][0]:.0f} cm", dy=34); dim(d, (sx0, y0 - 45), (sx1, y0 - 45), f"shark {sz[0]:.0f} cm  ({c[0]:.0f} cm free at each end)", dy=-32, col=(140, 230, 255))
    dim(d, (x1 + 60, y0), (x1 + 60, y1), f"opening {S['opening_cm'][1]:.0f} cm", dx=130); dim(d, (x0 - 60, sy0), (x0 - 60, sy1), f"fins {sz[1]:.0f} cm", dx=-20, col=(140, 230, 255))
    d.text((800, 30), "From above: level through the trawler's hold opening", font=fnt(34), fill="white", anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    B = Image.open(os.path.join(raw, "side_raw.png")).convert("RGB"); d = ImageDraw.Draw(B); q = px["side"]
    dim(d, (q["h0"][0], q["h0"][1] - 60), (q["h1"][0], q["h1"][1] - 60), f"opening {S['opening_cm'][0]:.0f} cm", dy=-32)
    dim(d, (q["s0"][0], q["s0"][1] + 40), (q["s1"][0], q["s0"][1] + 40), f"shark {sz[0]:.0f} cm", dy=34, col=(140, 230, 255))
    dim(d, (q["h0"][0] - 130, q["c"][1]), (q["h0"][0] - 130, q["f"][1]), "hold 337 cm high"); dim(d, (q["h1"][0] + 120, q["s0"][1]), (q["h1"][0] + 120, q["s1"][1]), f"{sz[2]:.0f} cm", col=(140, 230, 255))
    d.text((800, 30), "Cut along the middle of the boat", font=fnt(34), fill="white", anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    im = Image.new("RGB", (1600, 2000)); im.paste(T, (0, 0)); im.paste(B, (0, 1000)); im.save(os.path.join(out, "BT_shark26_trawler.png"))
    a, b = (Image.open(os.path.join(raw, n)).convert("RGB") for n in ("crane_raw.png", "crane_close_raw.png"))
    im = Image.new("RGB", (1600, 2000)); im.paste(a, (0, 0)); im.paste(b, (0, 1000)); im.save(os.path.join(out, "BT_shark26_crane.png"))
