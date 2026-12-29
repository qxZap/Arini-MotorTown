# w_import_electric (26 Dec 2026) -- headless: python dc_work/editor/ue_worker.py -f dc_work/electrician/w_import_electric.py
# mesh_blend.py's FBX and icons -> /Game/DC/Electrician (settings as dc_work/explore/w_import_items.py)
import os, unreal
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
SRC, D = r"D:/MTLiveMap/dc_work/electrician/fbx", "/Game/DC/Electrician"


def mat(name, glow=None, rough=0.8):
    p = f"{D}/{name}"
    if lib.does_asset_exist(p): return unreal.load_asset(p)
    m = at.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew()); MP = unreal.MaterialProperty
    if glow:
        c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); c.set_editor_property("constant", unreal.LinearColor(*glow, 1))
        assert mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    else:
        c = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -300, 0); assert mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
        r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); r.set_editor_property("r", rough); assert mel.connect_material_property(r, "", MP.MP_ROUGHNESS)
    mel.recompile_material(m); lib.save_loaded_asset(m); return m


body, red, green, warm = mat("M_EL_Vertex"), mat("M_EL_LampRed", (14, 0.5, 0.25)), mat("M_EL_LampGreen", (0.3, 7, 1.2)), mat("M_EL_LampWarm", (9, 6, 3.2)); mat("M_EL_LampBlue", (0.4, 1.5, 9)); hole = mat("M_EL_Hole", (0.0, 0.0, 0.0))


def pool(name):   # seen through a little, from above and below: the Explorer's pool recipe
    p = f"{D}/{name}"
    if lib.does_asset_exist(p): return unreal.load_asset(p)
    m = at.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew()); MP = unreal.MaterialProperty
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("two_sided", True); m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); c.set_editor_property("constant", unreal.LinearColor(0.02, 0.045, 0.03, 1)); assert mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    for i, (v, q) in enumerate(((0.75, MP.MP_OPACITY), (0.06, MP.MP_ROUGHNESS))): k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 150 + 100 * i); k.set_editor_property("r", v); assert mel.connect_material_property(k, "", q)
    mel.recompile_material(m); lib.save_loaded_asset(m); return m


water = pool("M_EL_Pool")
LAMP = {"Cabinet": green, "Sewer": warm, "Manhole": warm, "WorksCabinet": warm, "WorksStairs": warm}
for name in ("Cabinet", "CabinetDoor", "Manhole", "WorksCabinet", "WorksStairs", "StairTower", "Sewer", "SewerWater", "Stand", "Fuse", "Relay", "Transistor"):
    spare = name in ("Fuse", "Relay", "Transistor")
    t = unreal.AssetImportTask(); t.filename = f"{SRC}/SM_EL_{name}.fbx"; t.destination_path = D; t.destination_name = f"SM_EL_{name}"; t.automated = True; t.replace_existing = True; t.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_materials = False; ui.import_textures = False
    sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.one_convex_hull_per_ucx = True; sd.import_uniform_scale = 0.01
    sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE; sd.generate_lightmap_u_vs = False; t.options = ui
    at.import_asset_tasks([t]); m = unreal.load_asset(f"{D}/SM_EL_{name}"); assert m, name
    ns = m.get_editor_property("nanite_settings"); ns.enabled = False; m.set_editor_property("nanite_settings", ns)
    slots = [str(s.material_slot_name) for s in m.get_editor_property("static_materials")]
    for i, s in enumerate(slots): m.set_material(i, LAMP.get(name, green) if "Lamp" in s else hole if "Hole" in s else water if name == "SewerWater" else body)
    assert name != "Cabinet" or (len(slots) == 2 and "Lamp" in slots[1]), slots
    bs = m.get_editor_property("body_setup"); bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT if spare or name == "SewerWater" else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); m.set_editor_property("body_setup", bs)
    if spare: g = bs.get_editor_property("agg_geom"); assert len(g.get_editor_property("convex_elems")) + len(g.get_editor_property("box_elems")) >= 1, (name, "no hull")
    b = m.get_bounding_box(); lib.save_loaded_asset(m)
    print("ELECTRIC", name, slots, "bounds", [round(v, 1) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)])
    if spare:
        t = unreal.AssetImportTask(); t.filename = f"{SRC}/T_EL_Icon_{name}.png"; t.destination_path = f"{D}/Icons"; t.destination_name = f"T_EL_Icon_{name}"; t.automated = True; t.replace_existing = True; t.save = False
        at.import_asset_tasks([t]); x = unreal.load_asset(f"{D}/Icons/T_EL_Icon_{name}"); assert x, name
        for k, v in (("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT), ("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True), ("srgb", True)): x.set_editor_property(k, v)
        lib.save_loaded_asset(x, only_if_is_dirty=False)
