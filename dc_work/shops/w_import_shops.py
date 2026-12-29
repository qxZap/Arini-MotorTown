# Headless (ue_worker), 24 Dec 2026: the two Boater Town port shops (shops.py) -> /Game/DC/BoaterTown/Shops.
#   python dc_work/editor/ue_worker.py -f dc_work/shops/w_import_shops.py
# Classic FBX importer. One flat material instance per FBX slot (colours from shop_mats.json, dumped from the .blends), glass
# on a translucent material, the mannequins on the suits' own MIs. Walk collision = the mesh (complex-as-simple), except the
# net sections (M_BT_Net*: hanging nets, net piles, the drum's net), which get none. Mirroring check: every slot's centroid
# box must be Blender's (centroids.json) with y flipped -- the importer's Y flip, which keeps left and right as rendered.
import unreal, json
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
H, D = "D:/MTLiveMap/dc_work/shops", "/Game/DC/BoaterTown/Shops"
DM = D + "/Materials"
MESHES = ["SM_BT_DiveShop", "SM_BT_FishingShop", "SM_BT_DiveShop_Mannequins"]
MATS = json.load(open(f"{H}/shop_mats.json"))
CENT = json.load(open(f"{H}/centroids.json"))
SUITS = "/Game/DC/BoaterTown/Suits"


def material(name, translucent):
    path = f"{DM}/{name}"
    m = unreal.load_asset(path) if lib.does_asset_exist(path) else at.create_asset(name, DM, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    def p(cls, pname, y, val):
        e = mel.create_material_expression(m, cls, -500, y); e.set_editor_property("parameter_name", pname)
        e.set_editor_property("default_value", val); return e
    col = p(unreal.MaterialExpressionVectorParameter, "Color", 0, unreal.LinearColor(0.8, 0.8, 0.8, 1))
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(p(unreal.MaterialExpressionScalarParameter, "Roughness", 200, 0.7), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(p(unreal.MaterialExpressionScalarParameter, "Metallic", 300, 0.0), "", unreal.MaterialProperty.MP_METALLIC)
    if translucent:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        mel.connect_material_property(p(unreal.MaterialExpressionScalarParameter, "Opacity", 400, 0.18), "", unreal.MaterialProperty.MP_OPACITY)
    else:
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 500)
        mel.connect_material_expressions(col, "", mul, "A")
        mel.connect_material_expressions(p(unreal.MaterialExpressionScalarParameter, "Emissive", 500, 0.0), "", mul, "B")
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    return m


def instance(slot, parent):
    v = MATS[slot]; name = "MI_BTS_" + slot[len("M_BT_"):]
    path = f"{DM}/{name}"
    mi = unreal.load_asset(path) if lib.does_asset_exist(path) else \
        at.create_asset(name, DM, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*v["c"], 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", v["r"])
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", v["m"])
    if v["a"] < 1: mel.set_material_instance_scalar_parameter_value(mi, "Opacity", v["a"])
    else: mel.set_material_instance_scalar_parameter_value(mi, "Emissive", v["e"])
    lib.save_loaded_asset(mi, False)
    return mi


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
if globals().get("ONLY"):   # ONLY = ["SM_BT_FishingShop"]: just these meshes, the two parent materials as they are
    MESHES = ONLY; FLAT, GLASS = unreal.load_asset(f"{DM}/M_BTS_Flat"), unreal.load_asset(f"{DM}/M_BTS_Glass"); assert FLAT and GLASS
else:
    FLAT, GLASS = material("M_BTS_Flat", False), material("M_BTS_Glass", True)
    lib.save_loaded_asset(FLAT, False); lib.save_loaded_asset(GLASS, False)
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def pick(slot):
    if slot.startswith("M_BT_"): return instance(slot, GLASS if MATS[slot]["a"] < 1 else FLAT)
    suit = "_".join(slot.split("_")[1:3])               # M_Wetsuit_Teal_26 -> Wetsuit_Teal
    mi = unreal.load_asset(f"{SUITS}/MI_BT_{suit}"); assert mi, "no suit material for " + slot
    return mi


for name in MESHES:
    if lib.does_asset_exist(f"{D}/{name}"):   # fresh: a re-import keeps old slot names
        assert lib.delete_asset(f"{D}/{name}"), "could not delete " + name
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False
    ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sd = ui.static_mesh_import_data
    sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 100.0   # shops.py works in metres and its FBX comes in 1 m = 1 uu; sd.generate_lightmap_u_vs = True
    sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/{name}.fbx"; tk.destination_path = D; tk.destination_name = name
    tk.automated = True; tk.replace_existing = True; tk.save = False; tk.options = ui
    at.import_asset_tasks([tk])
    m = unreal.load_asset(f"{D}/{name}"); assert m, name
    sm = list(m.get_editor_property("static_materials"))
    slots = [str(s.material_slot_name) for s in sm]
    want = CENT[name]
    assert sorted(slots) == sorted(want), f"{name}: slots {slots} vs FBX {sorted(want)}"
    for s in sm: s.material_interface = pick(str(s.material_slot_name))
    m.set_editor_property("static_materials", sm)
    sub.remove_collisions(m)
    bs = m.get_editor_property("body_setup")
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    nets, worst = [], 0.0
    for sec in range(m.get_num_sections(0)):
        slot = slots[sub.get_lod_material_slot(m, 0, sec)]
        if slot.startswith("M_BT_Net"):
            sub.enable_section_collision(m, False, 0, sec); nets.append(slot)
        verts = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, sec)[0]
        lo = [min(getattr(v, a) for v in verts) for a in "xyz"]; hi = [max(getattr(v, a) for v in verts) for a in "xyz"]
        (blo, bhi) = want[slot]
        # UE (x, y, z) = Blender (x, -y, z): the box's y range flips. Not mirrored = this holds; mirrored = lo/hi y match unflipped
        err = max(abs(lo[0] - blo[0]), abs(hi[0] - bhi[0]), abs(lo[1] + bhi[1]), abs(hi[1] + blo[1]), abs(lo[2] - blo[2]), abs(hi[2] - bhi[2]))
        worst = max(worst, err)
    assert worst < 1.0, f"{name}: slot boxes off by {worst:.1f} cm from Blender (x, -y, z) -- mirrored or moved"
    assert (name != "SM_BT_FishingShop") or nets, "fishing shop: no net sections found"
    assert str(m.get_editor_property("body_setup").get_editor_property("collision_trace_flag")) == str(unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    lib.save_loaded_asset(m, False)
    bb = m.get_bounding_box()
    unreal.log_warning(f"SHOPIMPORT {name} tris {m.get_num_triangles(0)} slots {len(slots)} nets-no-collision {nets} "
                       f"box-err {worst:.1f} cm bounds {bb.min} .. {bb.max}")
