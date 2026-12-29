"""mesh_blend.py (26 Dec 2026): meshes.py's solids -> fbx/SM_EL_*.fbx (cm, slots Body + Lamp), the spares' icons, and the pictures
that sheet() of mesh_sheet.py joins into Downloads/BT_electric26_cabinet.png.
    blender -b -P dc_work/electrician/mesh_blend.py [-- noshots]
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import importlib.util, importlib.machinery                              # EL_MESHES=<file>: an older meshes.py, for a before picture
_l = importlib.machinery.SourceFileLoader("meshes", os.environ.get("EL_MESHES") or os.path.join(HERE, "meshes.py")); M = importlib.util.module_from_spec(importlib.util.spec_from_loader("meshes", _l)); _l.exec_module(M)
FBX, SHOT = os.path.join(HERE, "fbx"), os.path.join(HERE, "shots"); os.makedirs(FBX, exist_ok=True); os.makedirs(SHOT, exist_ok=True)
SPARE = ("Fuse", "Relay", "Transistor")


def material(name, lamp=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if lamp: b.inputs["Base Color"].default_value = (*lamp, 1); b.inputs["Emission Color"].default_value = (*lamp, 1); b.inputs["Emission Strength"].default_value = 6
    else:
        v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Col"; nt.links.new(v.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.75
    return m


def build(name, solids, lamp=(0.9, 0.05, 0.03), scale=1.0, xf=None):
    bm = bmesh.new(); col = bm.loops.layers.color.new("Col")
    for q in solids:
        vs = [bm.verts.new(v) for v in q["v"]]
        for f in q["f"]:
            face = bm.faces.new([vs[i] for i in f]); face.material_index = q["lamp"] if any(p["lamp"] == 1 for p in solids) else min(1, q["lamp"])
            for l in face.loops: l[col] = (*q["c"], 1)
    assert all(len(e.link_faces) == 2 for e in bm.edges), name
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [0] * len(me.polygons))
    me.materials.append(material(name + "_Body")); 
    if any(q["lamp"] for q in solids): me.materials.append(material(name + "_Lamp", lamp))
    if any(q["lamp"] == 2 for q in solids):
        h = material(name + "_Hole"); b = next(n for n in h.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0; me.materials.append(h)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.matrix_world = (xf or Matrix()) @ Matrix.Scale(scale, 4)
    return o


def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True)


def fbx(objs, name):
    for o in objs:                                                     # y mirrored: Unreal is left-handed, its importer mirrors back
        for v in o.data.vertices: v.co.y = -v.co.y
        o.data.flip_normals()
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX, f"SM_EL_{name}.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False, apply_unit_scale=True, colors_type="LINEAR")


def camera(pos, look, ortho=None, lens=35, size=(900, 900), sky=0.8, sun=3.0, clear=False):
    sc = bpy.context.scene
    for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try: sc.render.engine = e; break
        except TypeError: pass
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.film_transparent = clear; sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (0.55, 0.65, 0.75, 1); bg.inputs[1].default_value = sky; sc.world = w
    if sun: s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); s.data.energy = sun; s.rotation_euler = (0.7, 0.35, 0.6); sc.collection.objects.link(s)
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(c); sc.camera = c; c.data.lens = lens; c.data.clip_end = 2000; c.data.clip_start = 0.02
    if ortho: c.data.type = "ORTHO"; c.data.ortho_scale = ortho
    c.location = pos; c.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def shoot(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)


if "stills" in sys.argv:                                                # stills <tag> : the tunnel and the stairs as in game (lamps without shadows), nothing exported
    tag, K = sys.argv[sys.argv.index("stills") + 1], 0.01
    def look(p, q, **k): camera(p, q, size=(900, 600), lens=22, **k)
    for n, p, q in (("ladder", (-1.6, 0.6, 1.7), (8, 0.3, 1.2)), ("crossing", (8.6, 1.65, 1.75), (13, 0.6, 0)), ("bend", (17.6, -1.2, 1.75), (19, 9, 1.2)), ("panel", (18.6, 14.0, 1.75), (20.5, 19.5, 1.2))):
        fresh(); build("sewer", M.sewer(), (1, 0.7, 0.35), K)
        if hasattr(M, "sewer_water"): build("water", M.sewer_water(), scale=K).data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.1
        px, py, pz, yaw = M.SEWER_PANEL; build("cab", M.cabinet(), xf=Matrix.Scale(K, 4) @ Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
        for x, y, z, cd in M.SEWER_LIGHTS:
            l = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT")); l.data.energy = cd / (1 if hasattr(M, "sewer_water") else 8) * 2.5; l.data.use_shadow = False; l.data.color = (1, 0.72, 0.42); l.location = (x * K, y * K, z * K); bpy.context.scene.collection.objects.link(l)
        look(p, q, sky=0.03, sun=0); shoot(os.path.join(SHOT, f"r3_{tag}_{n}.png"))
    fresh(); build("tower", M.tower(), scale=K); look((5.2, 7.2, 5.6), (0, 1.6, 4.6)); shoot(os.path.join(SHOT, f"r3_{tag}_stairs.png"))
    if hasattr(M, "works_stairs"):                                      # the ways in, by day from the street and at night with their lamps
        G = [M.box(-2500, -2500, -10, 2500, 2500, 0, (0.45, 0.44, 0.42))]; ld = (1, 0.8, 0.5)
        for n, parts, p, q, lt in (("manhole", [M.manhole()], (5.2, -2.4, 1.75), (0, 0.1, 0.9), "Manhole"), ("manhole_near", [M.manhole()], (1.9, 0.35, 1.7), (-0.1, 0, 0.3), "Manhole"),
                                   ("cabinet", [M.cabinet(), M.works_cabinet()], (4.4, -1.6, 1.75), (0, 0, 0.8), "WorksCabinet"), ("stairfoot", [M.tower(), M.works_stairs()], (-9.5, 5.2, 1.75), (-2.6, 2.2, 2.2), "WorksStairs")):
            for night in (0, 1):
                fresh(); build("g", G, scale=K); [build("w%d" % i, s, ld if i or len(parts) == 1 else (0.9, 0.05, 0.03), K) for i, s in enumerate(parts)]
                if night: x, y, z, cd = M.WORKS_LIGHT[lt]; l = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT")); l.data.energy = cd * 2.5; l.data.use_shadow = False; l.data.color = (1, 0.72, 0.42); l.location = (x * K, y * K, z * K); bpy.context.scene.collection.objects.link(l)
                look(p, q, **(dict(sky=0.05, sun=0) if night else {})); shoot(os.path.join(SHOT, f"{tag}_{n}_{'night' if night else 'day'}.png"))
    sys.exit()

for name, fn in M.MESHES.items():
    fresh(); s = fn(); objs = [build("SM_EL_" + name, s)]
    if name in SPARE:                                                  # one box hull, as every item the player drops
        V = [v for q in s for v in q["v"]]; lo, hi = [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]
        objs.append(build(f"UCX_SM_EL_{name}_00", [M.box(*lo, *hi, (1, 1, 1))])); objs[1].hide_render = True
        ctr = (Vector(lo) + Vector(hi)) / 2; camera(ctr + Vector((60, -80, 60)), ctr, ortho=max(b - a for a, b in zip(lo, hi)) * 1.5, size=(512, 512), clear=True, sky=0.9)
        shoot(os.path.join(FBX, f"T_EL_Icon_{name}.png"))
    fbx(objs, name)
    print("MESH", name, sum(len(q["f"]) for q in s), "faces")

if "noshots" not in sys.argv:
    G = [M.box(-600, -600, -10, 600, 600, 0, (0.45, 0.44, 0.42))]; K = 0.01
    hinge = lambda a: Matrix.Scale(K, 4) @ Matrix.Translation(M.DOOR_HINGE) @ Matrix.Rotation(math.radians(a), 4, "Z")
    for n, a, lamp in (("closed", 0, (0.05, 0.8, 0.15)), ("open", -110, (0.9, 0.05, 0.03))):
        fresh(); build("g", G, scale=K); build("cab", M.cabinet(), lamp, K); build("door", M.door(), xf=hinge(a)); camera((3.2, 1.7 if a else -1.5, 1.7), (0.1, 0, 0.9), size=(700, 800)); shoot(os.path.join(SHOT, f"cabinet_{n}.png"))
    fresh(); build("g", G, scale=K); build("stand", M.stand(), scale=K); camera((5.6, 2.6, 2.2), (0, 0, 1.2), size=(900, 800)); shoot(os.path.join(SHOT, "stand.png"))
    fresh(); T = M.tower(); build("g", [M.box(-3000, -3000, -10, 3000, 3000, 0, (0.45, 0.44, 0.42)), M.box(-1100, -1500, 0, 1100, -4, M.ROOF_Z, (0.55, 0.33, 0.24)), M.box(-1100, -44, M.ROOF_Z + 0.5, 1100, -4, 2520, (0.5, 0.3, 0.22))], scale=K)
    build("tower", T, scale=K); camera((19, 30, 20), (0, 0, 12.5), size=(800, 1000), lens=30); shoot(os.path.join(SHOT, "tower.png"))
    fresh(); S = M.sewer(); build("sewer", S, (1, 0.7, 0.35), K)
    px, py, pz, yaw = M.SEWER_PANEL; build("cab", M.cabinet(), xf=Matrix.Scale(K, 4) @ Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
    for x, y, z, cd in M.SEWER_LIGHTS:
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT")); l.data.energy = cd * 0.12; l.data.color = (1, 0.72, 0.42); l.location = (x * K, y * K, z * K); bpy.context.scene.collection.objects.link(l)
    camera((0.0, 0.0, 1.7), (11, 0.2, 1.5), size=(900, 700), sky=0.02, sun=0, lens=20); shoot(os.path.join(SHOT, "sewer_a.png"))
    c = bpy.context.scene.camera; c.location = (px * K, py * K - 6.5, 1.75); c.rotation_euler = (Vector((px * K, py * K, 1.2)) - c.location).to_track_quat("-Z", "Y").to_euler(); shoot(os.path.join(SHOT, "sewer_b.png"))
