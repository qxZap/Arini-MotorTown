# 26 Dec 2026: SM_BT_GiantShark (shark_model.py) into /Game/DC/BoaterTown/Fishing: hulls, 3 LODs, the sea creatures' own
# vertex-colour material (no UVs). Then: python dc_work/editor/cook_dirs.py /Game/DC/BoaterTown/Fishing/SM_BT_GiantShark
# python dc_work/editor/ue_worker.py -f dc_work/fishing/w_import_shark.py
import json, unreal
N, D = "SM_BT_GiantShark", "/Game/DC/BoaterTown/Fishing"
H = r"D:/MTLiveMap/dc_work/fishing/"
want = json.load(open(H + "shark.json"))
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")   # Interchange drops UCX hulls
t = unreal.AssetImportTask(); t.filename = H + "fbx_game/" + N + ".fbx"; t.destination_path = D; t.destination_name = N
t.automated = True; t.replace_existing = True; t.save = False
ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_materials = False; ui.import_textures = False
sd = ui.static_mesh_import_data
sd.combine_meshes = True; sd.auto_generate_collision = False; sd.one_convex_hull_per_ucx = True; sd.import_uniform_scale = 1.0; sd.generate_lightmap_u_vs = False
sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
t.options = ui
if unreal.EditorAssetLibrary.does_asset_exist(f"{D}/{N}"): unreal.EditorAssetLibrary.delete_asset(f"{D}/{N}")
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
m = unreal.load_asset(f"{D}/{N}"); assert m
mat = unreal.load_asset("/Game/DC/BoaterTown/SeaLife/Swallow/M_SW_Flesh"); assert mat
for i in range(len(m.get_editor_property("static_materials"))): m.set_material(i, mat)
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
o = unreal.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False
o.reduction_settings = [unreal.StaticMeshReductionSettings(p, s) for p, s in ((1.0, 1.0), (0.35, 0.3), (0.1, 0.1))]
assert sub.set_lods(m, o) == 3
b = m.get_bounding_box(); got = [b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z]
assert all(abs(g - w) < 1.0 for g, w in zip(got, want["size_cm"])), (got, want["size_cm"])
assert abs(b.min.z) < 0.5 and abs(b.min.x + want["size_cm"][0] / 2) < 0.5, b
n = sub.get_convex_collision_count(m); assert n == want["hulls"], n
assert sub.has_vertex_colors(m)
bs = m.get_editor_property("body_setup")
assert bs.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
unreal.EditorAssetLibrary.save_loaded_asset(m, False)
unreal.log_warning(f"SHARK import ok: {got}, {n} hulls, tris {[m.get_num_triangles(i) for i in range(3)]}")
exec(open(H + "w_mat_check.py", encoding="utf-8").read())
