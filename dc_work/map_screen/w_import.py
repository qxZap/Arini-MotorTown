# ue_worker, 29 Dec 2026: the Map Screen's mesh, face material, icon and pictures -> /Game/DC/BoaterTown/MapScreen.  python dc_work/editor/ue_worker.py -f dc_work/map_screen/w_import.py
import unreal
H, D, R, FD = "D:/MTLiveMap/dc_work/map_screen", "/Game/DC/BoaterTown/MapScreen", "/Game/DC/BoaterTown/Radar", "/Game/DC/BoaterTown/Fishing"
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); C = unreal.TextureCompressionSettings
for n, comp, mips in (("T_BT_MapScreenIcon", C.TC_DEFAULT, 0), ("T_MS_Kinds", C.TC_EDITOR_ICON, 0), ("T_MS_Map", C.TC_BC7, 1)):
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/art/{n}.png"; tk.destination_path = D; tk.destination_name = n; tk.replace_existing = True; tk.automated = True; tk.save = False
    at.import_asset_tasks([tk]); t = unreal.load_asset(f"{D}/{n}"); assert t, n
    t.set_editor_property("compression_settings", comp); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if mips else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    t.set_editor_property("srgb", True); t.set_editor_property("never_stream", True); t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    lib.save_loaded_asset(t); unreal.log_warning(f"MSIMPORT {n} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")
# the face: unlit, the picture x the camera's exposure undone, so it reads the same at noon and at night. "Texture" = what the plugin swaps for its live picture
mel, MP = unreal.MaterialEditingLibrary, unreal.MaterialProperty; F = unreal.load_asset(f"{D}/M_BT_MapFace") or at.create_asset("M_BT_MapFace", D, unreal.Material, unreal.MaterialFactoryNew()); mel.delete_all_material_expressions(F)
F.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); E = lambda c, y: mel.create_material_expression(F, c, -500, y)
t = E(unreal.MaterialExpressionTextureSampleParameter2D, 0); t.set_editor_property("parameter_name", "Texture"); t.set_editor_property("texture", unreal.load_asset(f"{D}/T_MS_Map")); t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
m2 = E(unreal.MaterialExpressionMultiply, 200); assert mel.connect_material_expressions(t, "RGB", m2, "A") and mel.connect_material_expressions(E(unreal.MaterialExpressionEyeAdaptationInverse, 300), "", m2, "B") and mel.connect_material_property(m2, "", MP.MP_EMISSIVE_COLOR)
mel.recompile_material(F); assert lib.save_loaded_asset(F, False); assert [str(n) for n in mel.get_texture_parameter_names(F)] == ["Texture"]
M = {"Steel": unreal.load_asset(f"{FD}/M_BT_Galvanised"), "MapFace": F, "": unreal.load_asset(f"{R}/M_BT_RadarPaint")}; assert all(M.values())
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false"); name = "SM_BT_MapScreen"
if lib.does_asset_exist(f"{D}/{name}"): assert lib.delete_asset(f"{D}/{name}")
ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 1.0; sd.generate_lightmap_u_vs = True
sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE; sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
tk = unreal.AssetImportTask(); tk.filename = f"{H}/out/model/{name}.fbx"; tk.destination_path = D; tk.destination_name = name; tk.automated = True; tk.replace_existing = True; tk.save = False; tk.options = ui
at.import_asset_tasks([tk]); m = unreal.load_asset(f"{D}/{name}"); assert m, name
sm = list(m.get_editor_property("static_materials")); assert sorted(str(s.material_slot_name) for s in sm) == ["Black", "Grey", "MapFace", "Orange", "Steel"], [str(s.material_slot_name) for s in sm]   # the plugin looks the face up by this name
for s in sm: s.material_interface = M.get(str(s.material_slot_name), M[""])
m.set_editor_property("static_materials", sm); sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); sub.remove_collisions(m); sub.add_simple_collisions(m, unreal.ScriptCollisionShapeType.BOX)
b = m.get_bounding_box(); z = b.max.z - b.min.z; assert 34 < z < 38 and abs(b.min.z) < .5 and 35 < b.max.y - b.min.y < 38 and 400 < m.get_num_triangles(0) < 700, (b, z)
lib.save_loaded_asset(m, False); unreal.log_warning(f"MSIMPORT {name} tris {m.get_num_triangles(0)} box {b.min} {b.max}")
