# Headless (ue_worker): the fishing assets (20 Dec 2026, fish_export.py + mask.py) -> /Game/DC/BoaterTown/Fishing.
#   python dc_work/editor/ue_worker.py -f dc_work/fishing/w_import_fish.py
# Materials (own, so no shared asset changes): M_BT_VC = vertex colour, opaque; M_BT_Net = vertex colour x the twine mask,
# masked, two-sided. Both flagged for skeletal meshes (the skinned net). The sacks' fish keep the sea-life fish material
# (read off SM_DC_Silver). Collision: none on the moving crane/net parts; one box on the base (the interaction trace hits it) and on each
# sack cargo mesh (they simulate).
import unreal
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
H, D = "D:/MTLiveMap/dc_work/fishing/fbx_game", "/Game/DC/BoaterTown/Fishing"
STATICS = ["SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2", "SM_BT_NetCraneS3",
           "SM_BT_NetBagStowed", "SM_BT_NetHook", "SM_BT_HoistWire", "SM_BT_NetFloat", "SM_BT_WireRope", "SM_BT_TrawlNet",
           "SM_BT_FishSack_Coastal", "SM_BT_FishSack_Reef", "SM_BT_FishSack_Deep", "SM_BT_GaugeNeedle", "SM_BT_RollNetDrum", "SM_BT_RollNetWrap", "SM_BT_RollNetDrumS", "SM_BT_RollNetWrapS",
           # 23 Dec c: the big crane's own arm (crane_big.py), no longer recoloured copies of the small one
           "SM_BT_NetCraneBaseBig", "SM_BT_NetCraneSlewBig", "SM_BT_NetCraneS1Big", "SM_BT_NetCraneS2Big", "SM_BT_NetCraneS3Big"]
BIGS = [n for n in STATICS if n.endswith("Big")]
SACKS = [n for n in STATICS if n.startswith("SM_BT_FishSack_")]


def texture():
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/T_BT_NetMask.png"; tk.destination_path = D
    tk.destination_name = "T_BT_NetMask"; tk.automated = True; tk.replace_existing = True; tk.save = False
    at.import_asset_tasks([tk])
    t = unreal.load_asset(f"{D}/T_BT_NetMask"); assert t
    t.set_editor_property("srgb", False)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    # mips back on (21 Dec AC): the twine is thick and coarse enough now (mask.py) that its far mips stay over the clip,
    # so a distant net reads as a grey sheet instead of sparkling or vanishing
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    return t


def material(name, masked, tex=None):
    path = f"{D}/{name}"
    m = unreal.load_asset(path) if lib.does_asset_exist(path) else \
        at.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -600, 0)
    pw = mel.create_material_expression(m, unreal.MaterialExpressionPower, -400, 0); pw.set_editor_property("const_exponent", 2.2)   # VertexColor has no pin called "RGB": that call failed silently and drew black. Stored colours are sRGB bytes, hence ^2.2
    assert mel.connect_material_expressions(vc, "", pw, "Base") and mel.connect_material_property(pw, "", unreal.MaterialProperty.MP_BASE_COLOR), name
    rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 200)
    rough.set_editor_property("r", 0.65)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("used_with_instanced_static_meshes", True)   # 21 Dec AD: the floats are an ISM -- without it they drew the default material
    m.set_editor_property("used_with_static_lighting", True)
    if masked:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property("two_sided", True)
        uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 400)
        s = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 400)
        s.set_editor_property("texture", tex)
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_expressions(uv, "", s, "UVs")
        mel.connect_material_property(s, "R", unreal.MaterialProperty.MP_OPACITY_MASK)
        m.set_editor_property("opacity_mask_clip_value", 0.18)
    mel.recompile_material(m)
    return m


def fbx_ui(skeletal):
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False
    ui.import_as_skeletal = skeletal
    if skeletal:
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
        ui.create_physics_asset = False
        sd = ui.skeletal_mesh_import_data
        sd.import_uniform_scale = 1.0
        sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
        sd.set_editor_property("import_morph_targets", False)
    else:
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        sd = ui.static_mesh_import_data
        sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 1.0
        sd.generate_lightmap_u_vs = True
        sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
        sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    return ui


def import_one(name, skeletal):
    # AP: FRESH=[...] deletes those first -- a re-import keeps the asset's old material slot NAMES (the gauge's new
    # "Glow*" slots came in as the old "Face"/"Green"...), and the materials are picked by slot name
    if (name in (globals().get("FRESH") or []) or name in BIGS) and unreal.EditorAssetLibrary.does_asset_exist(f"{D}/{name}"):
        assert unreal.EditorAssetLibrary.delete_asset(f"{D}/{name}"), "could not delete " + name
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/{name}.fbx"; tk.destination_path = D; tk.destination_name = name
    tk.automated = True; tk.replace_existing = True; tk.save = False; tk.options = fbx_ui(skeletal)
    at.import_asset_tasks([tk])
    a = unreal.load_asset(f"{D}/{name}")
    assert a, name
    return a


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
tex = texture()
VC, NET = material("M_BT_VC", False), material("M_BT_Net", True, tex)
fish_mat = unreal.load_asset("/Game/DC/BoaterTown/SeaLife/SM_DC_Silver").get_editor_property("static_materials")[0].material_interface
assert fish_mat, "no sea-life fish material"


def pick(slot):
    n = str(slot)
    return NET if n.startswith("Net") else fish_mat if n.startswith("FishPalette") else VC


sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
ONLY = globals().get("ONLY")     # e.g. "ONLY=['SM_BT_NetHook']; exec(...)": just those meshes, no skeletal net
for name in [n for n in STATICS if not ONLY or n in ONLY]:
    m = import_one(name, False)
    sm = list(m.get_editor_property("static_materials"))
    for s in sm: s.material_interface = pick(s.material_slot_name)
    m.set_editor_property("static_materials", sm)
    if name in SACKS or name in ("SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2", "SM_BT_NetCraneS3", "SM_BT_RollNetDrum", "SM_BT_RollNetDrumS") or name in BIGS:
        # the sacks simulate; the base and (AH) the whole arm are what the interaction trace hits
        sub.remove_collisions(m)
        sub.add_simple_collisions(m, unreal.ScriptCollisionShapeType.BOX)
    print("FISHIMPORT", name, "tris", m.get_num_triangles(0), [str(s.material_slot_name) for s in sm])

if not ONLY:
    sk = import_one("SK_BT_TrawlNet", True)
    mats = list(sk.get_editor_property("materials"))
    for s in mats: s.material_interface = pick(s.material_slot_name)
    sk.set_editor_property("materials", mats)
    skel = sk.get_editor_property("skeleton")
    bones = [str(skel.get_editor_property("bone_tree")[i]) for i in range(0)] if False else None
    print("FISHIMPORT SK_BT_TrawlNet", "skeleton", skel.get_path_name() if skel else None, "slots",
          [str(s.material_slot_name) for s in mats])

# the crane/hook/line materials (painted steel, galvanised, rope) go on after every import: an import resets slots to M_BT_VC
exec(open(r"D:/MTLiveMap/dc_work/fishing/w_crane_mats.py").read())
