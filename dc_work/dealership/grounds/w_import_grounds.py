# Headless (ue_worker): fbx/SM_GRD_{EU,US,Police} -> /Game/DC/Metropolis/Grounds; Grass slot = Mangalia's ground, Hard = the street surface. (29 Dec 2026, like airport/w_import_airport.py)
import unreal, json
at = unreal.AssetToolsHelpers.get_asset_tools(); sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
H, D = "D:/MTLiveMap/dc_work/dealership/grounds", "/Game/DC/Metropolis/Grounds"
HARD, GRASS = unreal.load_asset("/Game/DC/Metropolis/Surface/M_MP_Surface"), unreal.load_asset("/Game/DC/Seabed/M_SB_Floor"); assert HARD and GRASS
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false"); done = 0
for s, t in json.load(open(H + "/grounds.json")).items():
    name = "SM_GRD_" + s; tk = unreal.AssetImportTask(); tk.filename = f"{H}/fbx/{name}.fbx"; tk.destination_path = D; tk.destination_name = name; tk.automated = True; tk.replace_existing = True; tk.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_materials = False; ui.import_textures = False
    sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 1.0; sd.generate_lightmap_u_vs = False
    sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE; tk.options = ui; at.import_asset_tasks([tk])
    m = unreal.load_asset(f"{D}/{name}"); assert m, name; sm = list(m.get_editor_property("static_materials"))
    for q in sm: q.material_interface = GRASS if "grass" in str(q.material_slot_name).lower() else HARD
    m.set_editor_property("static_materials", sm); m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    bs = sub.get_lod_build_settings(m, 0); bs.use_full_precision_u_vs = True; bs.remove_degenerates = False; sub.set_lod_build_settings(m, 0, bs)
    b = m.get_bounding_box(); got = [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z]; err = max(abs(a - c) for a, c in zip(got, t["lo"] + t["hi"])); n = m.get_num_triangles(0)
    unreal.log_warning(f"GROUNDS {name} tris {n}/{t['tris']} box-err {err:.2f} cm slots {[(str(q.material_slot_name), q.material_interface.get_name()) for q in sm]}"); assert err < 1 and abs(n - t["tris"]) <= t["tris"] * .01, (got, t)
    assert unreal.EditorAssetLibrary.save_loaded_asset(m, False); done += 1
unreal.log_warning(f"GROUNDS done {done}")
