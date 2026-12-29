# ue_worker, 29 Dec 2026: the Weather Radar's mesh, icon and page pictures -> /Game/DC/BoaterTown/Radar.  python dc_work/editor/ue_worker.py -f dc_work/weather_radar/w_import.py
import unreal
H, D, FD = "D:/MTLiveMap/dc_work/weather_radar", "/Game/DC/BoaterTown/Radar", "/Game/DC/BoaterTown/Fishing"
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); C = unreal.TextureCompressionSettings
for n, comp, mips in (("T_BT_WeatherRadarIcon", C.TC_DEFAULT, 0), ("T_WX_Atlas", C.TC_EDITOR_ICON, 0), ("T_WX_Map", C.TC_BC7, 1), ("T_WX_Waves", C.TC_BC7, 1)):   # the atlas uncompressed: its edges stay clean
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/art/{n}.png"; tk.destination_path = D; tk.destination_name = n; tk.replace_existing = True; tk.automated = True; tk.save = False
    at.import_asset_tasks([tk]); t = unreal.load_asset(f"{D}/{n}"); assert t, n
    t.set_editor_property("compression_settings", comp); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if mips else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    t.set_editor_property("srgb", True); t.set_editor_property("never_stream", True); t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    lib.save_loaded_asset(t); unreal.log_warning(f"WXIMPORT {n} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")
# own paint: the shared M_BT_VC compiles to black (VertexColor has no pin called "RGB", the colour pin is ""). The stored colours are sRGB bytes, the node gives them raw: ^2.2 = the model's own colours
mel, MP = unreal.MaterialEditingLibrary, unreal.MaterialProperty; P = unreal.load_asset(f"{D}/M_BT_RadarPaint") or at.create_asset("M_BT_RadarPaint", D, unreal.Material, unreal.MaterialFactoryNew()); mel.delete_all_material_expressions(P)
def E(c, **k):
    e = mel.create_material_expression(P, c, -400, 0); [e.set_editor_property(*i) for i in k.items()]; return e
pw = E(unreal.MaterialExpressionPower, const_exponent=2.2); assert mel.connect_material_expressions(E(unreal.MaterialExpressionVertexColor), "", pw, "Base")
for e, pin in ((pw, MP.MP_BASE_COLOR), (E(unreal.MaterialExpressionConstant, r=.95), MP.MP_ROUGHNESS), (E(unreal.MaterialExpressionConstant, r=.15), MP.MP_SPECULAR)): assert mel.connect_material_property(e, "", pin), pin
mel.recompile_material(P); lib.save_loaded_asset(P, False)
M = {"M_BT_Galvanised": unreal.load_asset(f"{FD}/M_BT_Galvanised"), "M_BT_RadarPaint": P}; assert all(M.values())
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false"); name = "SM_BT_WeatherRadar"
if lib.does_asset_exist(f"{D}/{name}"): assert lib.delete_asset(f"{D}/{name}")
ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 1.0; sd.generate_lightmap_u_vs = True
sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE; sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
tk = unreal.AssetImportTask(); tk.filename = f"{H}/out/model/{name}.fbx"; tk.destination_path = D; tk.destination_name = name; tk.automated = True; tk.replace_existing = True; tk.save = False; tk.options = ui
at.import_asset_tasks([tk]); m = unreal.load_asset(f"{D}/{name}"); assert m, name
sm = list(m.get_editor_property("static_materials"))
for s in sm: s.material_interface = M["M_BT_Galvanised" if str(s.material_slot_name).startswith("Steel") else "M_BT_RadarPaint"]
m.set_editor_property("static_materials", sm); sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); sub.remove_collisions(m); sub.add_simple_collisions(m, unreal.ScriptCollisionShapeType.BOX)
b = m.get_bounding_box(); z = b.max.z - b.min.z; assert 55 < z < 65 and abs(b.min.z) < .5 and 1000 < m.get_num_triangles(0) < 6000, (b.min.z, z)
lib.save_loaded_asset(m, False); unreal.log_warning(f"WXIMPORT {name} tris {m.get_num_triangles(0)} box {b.min} {b.max} slots {[str(s.material_slot_name) for s in sm]}")
