"""render_tow.py (21 Dec 2026, deploy AD): the towed net animation, every piece placed per frame from tow_sim.py's
frames (fishing.hpp v8's arithmetic), on the fishing boat, with the same swell.

    python dc_work/fishing/tow_sim.py
    blender -b --python dc_work/fishing/render_tow.py -- <boat fbx> <out dir> [frame step]
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim_plugin as sp
import tow_sim as ts

args = sys.argv[sys.argv.index("--") + 1:]
BOAT, OUT = args[0], args[1]
STEP = int(args[2]) if len(args) > 2 else 1
D = json.load(open(os.path.join(HERE, "render_ad", os.environ.get("RT_JSON", "tow_trawler.json"))))
FR = D["frames"]; MOUNT = D["mount"]
FBX = os.path.join(HERE, "fbx_game")
Sm = Matrix.Diagonal((1, -1, 1, 1))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def ue(M):
    m = Matrix(M); m[0][3] /= 100; m[1][3] /= 100; m[2][3] /= 100
    return Sm @ m @ Sm


def xf3(loc, P, Y, R, s=(1, 1, 1)):
    X, Yx, Z = sp.rot_axes(P, Y, R)
    ax = [[a * s[i] for a in v] for i, v in enumerate((X, Yx, Z))]
    return [[ax[0][0], ax[1][0], ax[2][0], loc[0]], [ax[0][1], ax[1][1], ax[2][1], loc[1]], [ax[0][2], ax[1][2], ax[2][2], loc[2]], [0, 0, 0, 1]]


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == "MESH" and not o.name.startswith("UCX_")]
    for o in new:
        if o.name.startswith("UCX_"): bpy.data.objects.remove(o)
    for o in ms: o.parent = None
    return ms


def mat(name, rgba, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.7
    vc = m.node_tree.nodes.new("ShaderNodeVertexColor")
    if rgba is None: m.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = rgba
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Alpha"])
        try: m.surface_render_method = "DITHERED"
        except Exception: pass
        m.use_backface_culling = False
    return m


VC = mat("VC", None)
NETM = mat("Net", (0.15, 0.40, 0.26, 1), f"{FBX}/T_BT_NetMask.png")
TEXD = os.path.join(HERE, "render_ad", "tex")


def tree(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def img(nodes, links, f, scale=1.0, data=False):
    uv = nodes.new("ShaderNodeTexCoord"); mp = nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, 1)
    links.new(uv.outputs["UV"], mp.inputs["Vector"])
    t = nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEXD, f), check_existing=True)
    if data: t.image.colorspace_settings.name = "Non-Color"
    links.new(mp.outputs["Vector"], t.inputs["Vector"])
    return t


def math_(nodes, links, op, a, b):
    n = nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: links.new(v, n.inputs[i])
    return n.outputs[0]


def normal(nodes, links, b, strength):
    n = img(nodes, links, "T_BT_SteelN.png", data=True); nm = nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = strength
    links.new(n.outputs["Color"], nm.inputs["Color"]); links.new(nm.outputs["Normal"], b.inputs["Normal"])


# the same graphs as w_crane_mats.py (UE), node for node
def painted_mat():
    m, n, l, b = tree("PaintedSteel")
    rust = img(n, l, "T_BT_RustD.png", 0.45); steel = img(n, l, "T_BT_SteelD.png")
    r = n.new("ShaderNodeSeparateColor"); l.new(rust.outputs["Color"], r.inputs["Color"]); R = r.outputs["Red"]
    wear = math_(n, l, "MULTIPLY", math_(n, l, "SUBTRACT", R, 0.58), 7.0); cl = n.new("ShaderNodeClamp"); l.new(wear, cl.inputs["Value"]); wear = cl.outputs[0]
    vc = n.new("ShaderNodeVertexColor")
    g = math_(n, l, "ADD", math_(n, l, "MULTIPLY", R, 0.25), 0.78)
    pm = n.new("ShaderNodeMix"); pm.data_type = "RGBA"; pm.blend_type = "MULTIPLY"; pm.inputs["Factor"].default_value = 1
    l.new(vc.outputs["Color"], pm.inputs["A"]); gc = n.new("ShaderNodeCombineColor"); [l.new(g, gc.inputs[i]) for i in range(3)]; l.new(gc.outputs[0], pm.inputs["B"])
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; l.new(wear, mx.inputs["Factor"]); l.new(pm.outputs["Result"], mx.inputs["A"]); l.new(steel.outputs["Color"], mx.inputs["B"])
    l.new(mx.outputs["Result"], b.inputs["Base Color"]); l.new(wear, b.inputs["Metallic"])
    rg = n.new("ShaderNodeMapRange"); l.new(wear, rg.inputs["Value"]); rg.inputs["To Min"].default_value = 0.5; rg.inputs["To Max"].default_value = 0.32
    l.new(rg.outputs[0], b.inputs["Roughness"]); normal(n, l, b, 0.35)
    return m


def galv_mat():
    m, n, l, b = tree("Galvanised")
    alu = img(n, l, "T_BT_AluD.png"); rust = img(n, l, "T_BT_RustD.png", 0.6)
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    l.new(alu.outputs["Color"], mx.inputs["A"]); mx.inputs["B"].default_value = (0.82, 0.82, 0.82, 1)
    l.new(mx.outputs["Result"], b.inputs["Base Color"]); b.inputs["Metallic"].default_value = 1
    r = n.new("ShaderNodeSeparateColor"); l.new(rust.outputs["Color"], r.inputs["Color"])
    l.new(math_(n, l, "ADD", math_(n, l, "MULTIPLY", r.outputs["Red"], 0.3), 0.28), b.inputs["Roughness"]); normal(n, l, b, 0.5)
    return m


def rope_mat():
    m, n, l, b = tree("Rope")
    uv = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(uv.outputs["UV"], sep.inputs[0])
    s = math_(n, l, "SINE", math_(n, l, "MULTIPLY", math_(n, l, "ADD", sep.outputs[0], sep.outputs[1]), 40 * 2 * math.pi), 0)
    f = math_(n, l, "ADD", math_(n, l, "MULTIPLY", s, 0.18), 0.82)
    cc = n.new("ShaderNodeCombineColor")
    for i, c in enumerate((0.50, 0.38, 0.20)): l.new(math_(n, l, "MULTIPLY", f, c), cc.inputs[i])
    l.new(cc.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.92
    return m


PAINTM, GALVM, ROPEM = painted_mat(), galv_mat(), rope_mat()


def paint(objs, rope=False):
    for o in objs:
        for i, s_ in enumerate(o.data.materials):
            nm = s_.name if s_ else ""
            o.data.materials[i] = ROPEM if rope else NETM if nm.startswith("Net") else PAINTM if nm.startswith("Paint") else \
                GALVM if nm.startswith(("Steel", "Strap")) else ROPEM if nm.startswith("Rope") else VC
    return objs


hull = load(BOAT)
hm = mat("Hull", (0.82, 0.82, 0.80, 1))
for o in hull: o.data.materials.clear(); o.data.materials.append(hm)
parts = {n: paint(load(f"{FBX}/{n}.fbx"), rope=n == "SM_BT_HoistWire") for n in ("SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2",
                                                    "SM_BT_NetCraneS3", "SM_BT_HoistWire", "SM_BT_NetHook", "SM_BT_TrawlNet")}
floats = [paint(load(f"{FBX}/SM_BT_NetFloat.fbx")) for _ in sp.FLOATS]
bag = paint(load(f"{FBX}/SM_BT_NetBagStowed.fbx"))       # the compact bundle (v9 sequence)
SIZE = FR[0].get("size", 1.0); BIG = D.get("boat") == "trawler"
warps = [paint(load(f"{FBX}/SM_BT_WireRope.fbx"), rope=True) for _ in range(2)]

# the sea: a grid that follows the boat, heights from the same swell
G, SZ = 160, 260.0 if os.environ.get("RT_JSON", "tow_trawler.json").startswith("tow_trawler") else 90.0
bpy.ops.mesh.primitive_grid_add(x_subdivisions=G, y_subdivisions=G, size=SZ)
sea = bpy.context.object
smat = mat("Sea", (0.08, 0.26, 0.40, 1)); smat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.55
smat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.15
try: smat.surface_render_method = "BLENDED"
except Exception: pass
sea.data.materials.append(smat)
base = [v.co.copy() for v in sea.data.vertices]


def chain(M, loc, P=0.0, Y=0.0):
    return sp.mul(M, sp.xf(loc, P, Y))


def put(objs, M):
    for o in objs: o.matrix_world = ue(M)


def frame(f):
    k = min(len(FR) - 1, max(0, f - 1))
    F = FR[k]; t = F["sea_t"]
    put(hull, sp.xf(F["boat"], 0, F["byaw"]))
    CSr = F.get("cs", 1.0)
    crane = sp.xf(F["crane"], 0, F["byaw"], (CSr, CSr, CSr))
    ph = F.get("phi", sp.P["TRAWL"]); jp = [ph[0], ph[1] + 180 - ph[0], ph[2] - ph[1] - 180]
    put(parts["SM_BT_NetCraneBase"], crane)
    slew = chain(crane, (0, 0, 100)); put(parts["SM_BT_NetCraneSlew"], slew)
    s1 = chain(slew, (0, 0, 25), -jp[0]); put(parts["SM_BT_NetCraneS1"], s1)
    s2 = chain(s1, (0, 0, 220), -jp[1]); put(parts["SM_BT_NetCraneS2"], s2)
    s3 = chain(s2, (0, 0, -200), -jp[2]); put(parts["SM_BT_NetCraneS3"], s3)
    hd = F["hd"]; yc = math.radians(F["byaw"]); fw = (math.cos(yc), math.sin(yc), 0); rt = (-math.sin(yc), math.cos(yc), 0)
    hf = sum(a * b for a, b in zip(hd, fw)); hr = sum(a * b for a, b in zip(hd, rt))
    R = math.degrees(math.asin(max(-1, min(1, -hr)))); P = math.degrees(math.atan2(hf, -hd[2]))   # hangHook's rotator
    T = F["T"]
    put(parts["SM_BT_HoistWire"], xf3(T, P, F["byaw"], R, (CSr,) * 3))
    put(parts["SM_BT_NetHook"], xf3([T[i] + hd[i] * ts.HOOK_AT * CSr for i in range(3)], P, F["byaw"], R, (CSr,) * 3))
    op = F.get("open", 1.0); bundle = op < 0.25                           # AI: bundle shrinks while the net grows out of it
    put(parts["SM_BT_TrawlNet"], sp.xf(F["np"], 0, F["nyaw"], tuple(F.get("S3", (F["sc"],) * 3))))
    for o, p in zip(floats, F["floats"]): put(o, sp.xf(p, 0, F["nyaw"]))
    put(bag, sp.xf(F["np"], 0, F["byaw"], (F.get("bundle", SIZE),) * 3))
    for o in parts["SM_BT_TrawlNet"]: o.hide_render = op <= 0
    for o in [x for fl in floats for x in fl]: o.hide_render = op <= 0.25
    for o in bag: o.hide_render = not bundle
    S = F["S"]
    for o, d in zip(warps, F["doors"]):
        v = [d[i] - S[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in v))
        Pw = math.degrees(math.atan2(math.hypot(v[0], v[1]), -v[2])); Yw = math.degrees(math.atan2(v[1], v[0]))
        put(o, xf3(S, Pw, Yw, 0, (2.2 / 50, 2.2 / 50, L / 100)))
    bx, by = F["boat"][0] / 100, -F["boat"][1] / 100
    sea.location = (bx - 12 * (3 if BIG else 1), by, 0)
    for v, b0 in zip(sea.data.vertices, base):
        wx, wy = (b0.x + sea.location.x) * 100, -(b0.y + by) * 100
        v.co.z = (MOUNT["water"] + ts.sea(wx, wy, t)) / 100
    sea.data.update()
    # camera: aft quarter chase, then high over the turn, then low beside the net
    tt = F["t"]; byw = math.radians(F["byaw"])
    fwd = Vector((math.cos(byw), -math.sin(byw), 0)); side = Vector((-fwd.y, fwd.x, 0))
    boatv = Vector((bx, by, 0))
    m = 3.2 if BIG else 1.0                                       # the trawler and its x4 net need the camera further out
    Tb = Vector((F["T"][0] / 100, -F["T"][1] / 100, F["T"][2] / 100)); npv = Vector((F["np"][0] / 100, -F["np"][1] / 100, F["np"][2] / 100))
    phs = F.get("phase", "tow")
    if phs in ("unfold", "lower"):                                 # beside the stern: the bundle on the hook, then lowered
        eye = Tb - side * 9 * m + fwd * 2 * m + Vector((0, 0, 1.5 * m)); at = Tb + Vector((0, 0, -2.5 * m))
    elif phs == "open":                                            # it opens under water and streams astern
        eye = Tb - side * 12 * m - fwd * 6 * m + Vector((0, 0, 4 * m)); at = (Tb + npv) * 0.5
    elif phs == "tow" and tt < 24: eye = boatv - fwd * 22 * m - side * 11 * m + Vector((0, 0, 8 * m)); at = boatv - fwd * 9 * m
    elif phs == "tow" and tt < 33: eye = boatv - fwd * 10 * m + Vector((0, 0, 42 * m)); at = boatv - fwd * 10 * m
    elif phs == "tow": eye = boatv - fwd * 16 * m + side * 9 * m + Vector((0, 0, 3.5 * m)); at = boatv - fwd * 12 * m
    elif phs in ("close", "reel"):                                 # closed into the bundle and reeled up
        eye = Tb - side * 11 * m - fwd * 3 * m + Vector((0, 0, 2 * m)); at = (Tb + npv) * 0.5
    else: eye = Tb - side * 8 * m + fwd * 3 * m + Vector((0, 0, 0.5 * m)); at = Tb + fwd * 1.5 + Vector((0, 0, -1.0))
    cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()


cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 26
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(45), 0, math.radians(35)); sun.data.energy = 3.5
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.74, 0.88, 1)
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.fps = D["fps"]
if os.environ.get("RT_JOINTS"):   # close-ups of every joint, mid-fishing: the clearances the crane check guards
    f0 = int(len(FR) * 0.45); frame(f0)
    J = {"slew_s1": parts["SM_BT_NetCraneS1"][0].matrix_world.translation, "s1_s2": parts["SM_BT_NetCraneS2"][0].matrix_world.translation,
         "s2_s3": parts["SM_BT_NetCraneS3"][0].matrix_world.translation, "hook": parts["SM_BT_NetHook"][0].matrix_world.translation}
    for name, c in J.items():
        F = FR[f0 - 1]; byw = math.radians(F["byaw"]); fwd = Vector((math.cos(byw), -math.sin(byw), 0)); side = Vector((-fwd.y, fwd.x, 0))
        eye = c + side * -1.1 + fwd * 0.6 + Vector((0, 0, 0.35)); cam.location = eye
        cam.rotation_euler = (c - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 50
        sc.render.filepath = os.path.join(OUT, f"joint_{name}.png"); bpy.ops.render.render(write_still=True)
    print("RENDERTOW joints done"); raise SystemExit(0)
for f in range(1, len(FR) + 1, STEP):
    frame(f)
    sc.render.filepath = os.path.join(OUT, f"f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERTOW done", len(FR), "frames")
