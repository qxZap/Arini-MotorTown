# Headless (ue_worker), 21 Dec 2026 deploy AD: lifelike materials for the net crane, hook block and lines.
#   python dc_work/editor/ue_worker.py -f dc_work/fishing/w_crane_mats.py
# Textures are StarterContent's metal maps, DUPLICATED into /Game/DC/BoaterTown/Fishing so they cook and ship with the
# fishing folder (fish_stage.py copies that folder only). Slots by name: Paint -> painted steel with wear (the vertex
# colour is the paint), Steel/Strap -> galvanised steel, Rope -> manila rope with strands; the whip line and the warps
# (SM_BT_HoistWire, SM_BT_WireRope) are rope whatever their slot. Net stays M_BT_Net; fish keep theirs; the rest M_BT_VC.
import unreal
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
D, SC = "/Game/DC/BoaterTown/Fishing", "/Game/StarterContent/Textures"
TEX = {"SteelD": "T_Metal_Steel_D", "SteelN": "T_Metal_Steel_N", "RustD": "T_Metal_Rust_D", "AluD": "T_Metal_Aluminum_D"}


def tex(key):
    dst = f"{D}/T_BT_{key}"
    if not lib.does_asset_exist(dst):
        assert lib.duplicate_asset(f"{SC}/{TEX[key]}", dst), key
    t = unreal.load_asset(dst); assert t, dst
    return t


def new_mat(name):
    path = f"{D}/{name}"
    m = unreal.load_asset(path) if lib.does_asset_exist(path) else at.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    m.set_editor_property("used_with_skeletal_mesh", True)
    return m


def E(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e


def sample(m, t, uv, x, y, normal=False):
    s = E(m, unreal.MaterialExpressionTextureSample, x, y, texture=t,
          sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    mel.connect_material_expressions(uv, "", s, "UVs")
    return s


def const(m, v, x, y): return E(m, unreal.MaterialExpressionConstant, x, y, r=v)


def op(m, cls, a, b, x, y, ia="A", ib="B"):
    e = E(m, cls, x, y)
    assert mel.connect_material_expressions(a[0], a[1], e, ia) and mel.connect_material_expressions(b[0], b[1], e, ib), (m.get_name(), a[1], b[1])
    return e


def soft_normal(m, n, k, x, y):   # lerp(flat, n, k)
    flat = E(m, unreal.MaterialExpressionConstant3Vector, x - 200, y + 120, constant=unreal.LinearColor(0, 0, 1, 0))
    l = E(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    mel.connect_material_expressions(flat, "", l, "A"); mel.connect_material_expressions(n, "RGB", l, "B")
    mel.connect_material_expressions(const(m, k, x - 200, y + 220), "", l, "Alpha")
    return l


def painted(t, name="M_BT_PaintedSteel", colour=None):
    """colour: a fixed paint (the big trawler crane's red-orange) instead of the vertex colour"""
    m = new_mat(name)
    uv = E(m, unreal.MaterialExpressionTextureCoordinate, -1400, 0)
    uv2 = E(m, unreal.MaterialExpressionTextureCoordinate, -1400, 300, u_tiling=0.45, v_tiling=0.45)
    rust = sample(m, t["RustD"], uv2, -1150, 300)
    steel = sample(m, t["SteelD"], uv, -1150, 0)
    vc = E(m, unreal.MaterialExpressionVertexColor, -1150, -300) if colour is None else \
        E(m, unreal.MaterialExpressionConstant3Vector, -1150, -300, constant=unreal.LinearColor(*colour))
    # wear: where the rust map's red is high the paint is chipped down to steel (clamp((r - 0.58) * 7))
    sub = op(m, unreal.MaterialExpressionSubtract, (rust, "R"), (const(m, 0.58, -1000, 500), ""), -850, 400)
    mul = op(m, unreal.MaterialExpressionMultiply, (sub, ""), (const(m, 7.0, -850, 550), ""), -700, 400)
    wear = E(m, unreal.MaterialExpressionClamp, -550, 400); mel.connect_material_expressions(mul, "", wear, "")
    # paint: the vertex colour, a little grimed by the rust map's darker patches
    grime = op(m, unreal.MaterialExpressionMultiply, (rust, "R"), (const(m, 0.25, -850, 150), ""), -700, 100)
    gfac = op(m, unreal.MaterialExpressionAdd, (grime, ""), (const(m, 0.78, -700, 250), ""), -550, 100)
    paint = op(m, unreal.MaterialExpressionMultiply, (vc, ""), (gfac, ""), -400, -200)
    base = E(m, unreal.MaterialExpressionLinearInterpolate, -200, -100)
    mel.connect_material_expressions(paint, "", base, "A"); mel.connect_material_expressions(steel, "RGB", base, "B")
    mel.connect_material_expressions(wear, "", base, "Alpha")
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(wear, "", unreal.MaterialProperty.MP_METALLIC)
    rough = E(m, unreal.MaterialExpressionLinearInterpolate, -200, 200)
    mel.connect_material_expressions(const(m, 0.5, -350, 250), "", rough, "A"); mel.connect_material_expressions(const(m, 0.32, -350, 330), "", rough, "B")
    mel.connect_material_expressions(wear, "", rough, "Alpha")
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(soft_normal(m, sample(m, t["SteelN"], uv, -1150, 700, True), 0.35, -200, 600), "", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m); return m


def galvanised(t):
    m = new_mat("M_BT_Galvanised")
    uv = E(m, unreal.MaterialExpressionTextureCoordinate, -1200, 0)
    uv2 = E(m, unreal.MaterialExpressionTextureCoordinate, -1200, 300, u_tiling=0.6, v_tiling=0.6)
    alu = sample(m, t["AluD"], uv, -950, 0)
    rust = sample(m, t["RustD"], uv2, -950, 300)
    base = op(m, unreal.MaterialExpressionMultiply, (alu, "RGB"), (const(m, 0.82, -800, 150), ""), -600, 0)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.35, -600, 200), "", unreal.MaterialProperty.MP_METALLIC)   # 24 Dec 2026: 1.0 read as a mirror (user)
    mot = op(m, unreal.MaterialExpressionMultiply, (rust, "R"), (const(m, 0.3, -800, 450), ""), -600, 350)   # galvanising spangle / dull patches
    rough = op(m, unreal.MaterialExpressionAdd, (mot, ""), (const(m, 0.6, -600, 500), ""), -400, 350)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(soft_normal(m, sample(m, t["SteelN"], uv, -950, 650, True), 0.5, -300, 650), "", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m); return m


def rope():
    m = new_mat("M_BT_Rope")
    # three-strand look: bands across the rope from the UVs (box-projected along each cylinder), sin(40 (u + v))
    uv = E(m, unreal.MaterialExpressionTextureCoordinate, -1200, 0, u_tiling=40.0, v_tiling=40.0)
    u = E(m, unreal.MaterialExpressionComponentMask, -1000, -60, r=True, g=False, b=False, a=False); mel.connect_material_expressions(uv, "", u, "")
    v = E(m, unreal.MaterialExpressionComponentMask, -1000, 60, r=False, g=True, b=False, a=False); mel.connect_material_expressions(uv, "", v, "")
    s = op(m, unreal.MaterialExpressionAdd, (u, ""), (v, ""), -850, 0)
    sn = E(m, unreal.MaterialExpressionSine, -700, 0, period=1.0); mel.connect_material_expressions(s, "", sn, "")
    k = op(m, unreal.MaterialExpressionMultiply, (sn, ""), (const(m, 0.18, -700, 150), ""), -550, 0)
    f = op(m, unreal.MaterialExpressionAdd, (k, ""), (const(m, 0.82, -550, 150), ""), -400, 0)
    col = E(m, unreal.MaterialExpressionConstant3Vector, -550, -200, constant=unreal.LinearColor(0.50, 0.38, 0.20, 1))   # manila
    base = op(m, unreal.MaterialExpressionMultiply, (col, ""), (f, ""), -250, -100)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.92, -250, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); return m


def glow():
    """The gauge's printed parts (slots "Glow*": arcs, needle tip): the vertex colour, NOT emissive (23 Dec 2026, user: no
    glowing gauge). The slot names stay (a rename would mean a re-export of the meshes)."""
    m = new_mat("M_BT_Glow")
    vc = E(m, unreal.MaterialExpressionVertexColor, -600, 0)
    mel.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.8, -300, 350), "", unreal.MaterialProperty.MP_ROUGHNESS)   # matte print, no glint
    return no_glow(m)


def no_glow(m):
    """23 Dec b (user: the arcs still glow at night): delete_all_material_expressions left M_BT_Glow's old emissive
    input wired (the saved asset still had EmissiveColor + the x3 Multiply), so the cook kept it emissive. Emissive is
    now driven by an explicit black constant, and checked."""
    black = E(m, unreal.MaterialExpressionConstant3Vector, -300, 500, constant=unreal.LinearColor(0, 0, 0, 1))
    mel.connect_material_property(black, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    n = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    assert n is not None and isinstance(n, unreal.MaterialExpressionConstant3Vector), (m.get_name(), n)
    unreal.log_warning(f"NOGLOW {m.get_name()}: emissive = black constant")
    return m


def face():
    """23 Dec 2026 (user): the dial face is flat white -- a plain painted face, no emissive."""
    m = new_mat("M_BT_GaugeFace")
    mel.connect_material_property(E(m, unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(0.85, 0.85, 0.85, 1)), "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.6, -300, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
    return no_glow(m)


t = {k: tex(k) for k in TEX}
PAINT, GALV, ROPE, GLOW, FACE = painted(t), galvanised(t), rope(), glow(), face()
# 23 Dec b: the big trawler net crane in its icon's red-orange (preview_meshes.BIG_PAINT), so it differs from the small one
# in the world AND in the shop, whose preview is the attachment actor itself (the item's StaticMesh is not used there)
PAINT_BIG = painted(t, "M_BT_PaintedSteelBig", (0.70, 0.18, 0.06, 1))
VC, NET = unreal.load_asset(f"{D}/M_BT_VC"), unreal.load_asset(f"{D}/M_BT_Net")
CRANE = ["SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2", "SM_BT_NetCraneS3",
         "SM_BT_NetHook", "SM_BT_HoistWire", "SM_BT_WireRope", "SM_BT_TrawlNet", "SM_BT_NetBagStowed", "SM_BT_NetFloat", "SM_BT_GaugeNeedle", "SM_BT_RollNetDrum", "SM_BT_RollNetWrap"]
ROPES = {"SM_BT_HoistWire", "SM_BT_WireRope"}
for name in CRANE:
    sm = unreal.load_asset(f"{D}/{name}"); assert sm, name
    mats = list(sm.get_editor_property("static_materials"))
    for s_ in mats:
        n = str(s_.material_slot_name)
        s_.material_interface = FACE if n.startswith("GlowFace") else GLOW if n.startswith("Glow") else ROPE if name in ROPES else NET if n.startswith("Net") else PAINT if n.startswith("Paint") else \
            GALV if n.startswith(("Steel", "Strap")) else ROPE if n.startswith("Rope") else VC
    sm.set_editor_property("static_materials", mats)
    unreal.log_warning(f"CRANEMAT {name}: " + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats))
# 23 Dec c: the big crane's OWN arm meshes (crane_big.py, imported by w_import_fish.py), dressed by the same slot rule with
# its red-orange paint. A *Big asset that is still a duplicate of the small mesh (before that import) is dressed the same way.
def pick(n, name, paint):
    return FACE if n.startswith("GlowFace") else GLOW if n.startswith("Glow") else ROPE if name in ROPES else NET if n.startswith("Net") else \
        paint if n.startswith("Paint") else GALV if n.startswith(("Steel", "Strap")) else ROPE if n.startswith("Rope") else VC
for name in ["SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2", "SM_BT_NetCraneS3"]:
    sm = unreal.load_asset(f"{D}/{name}Big"); assert sm, name + "Big"
    mats = list(sm.get_editor_property("static_materials"))
    for s_ in mats: s_.material_interface = pick(str(s_.material_slot_name), name, PAINT_BIG)
    sm.set_editor_property("static_materials", mats)
    lib.save_loaded_asset(sm, False)
    unreal.log_warning(f"CRANEMAT {name}Big: " + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats))
for a in [PAINT, GALV, ROPE, GLOW, FACE, PAINT_BIG] + list(t.values()): lib.save_loaded_asset(a, False)
# the approved look is flat matte charcoal (25 Dec): the textured paint above never stays
exec(open(r"D:/MTLiveMap/dc_work/fishing/w_matte_mats.py", encoding="utf-8").read())
