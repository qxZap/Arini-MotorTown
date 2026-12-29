# ue_worker only: banks/SM_HL_Bank_*.obj -> /Game/DC/Highland (the edge pieces' own dirt, the mesh itself as collision). Bounds checked against banks.json.
import json, unreal
H = "D:/MTLiveMap/dc_work/restaurants/banks/"; info = json.load(open(H + "banks.json")); D = "/Game/DC/Highland"
MI = unreal.load_asset("/Game/DC/Materials/MI_DC_DirtBase"); assert MI
at = unreal.AssetToolsHelpers.get_asset_tools()
for n, e in info.items():
    t = unreal.AssetImportTask(); t.filename = H + n + ".obj"; t.destination_path = D; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.import_materials = False; ui.import_textures = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    t.options = ui; at.import_asset_tasks([t]); m = unreal.load_asset(f"{D}/{n}"); assert m, n
    sm = list(m.get_editor_property("static_materials"))
    for s in sm: s.material_interface = MI
    m.set_editor_property("static_materials", sm); m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    b = m.get_bounding_box(); got = [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z]; want = e["lo"] + e["hi"]
    assert all(abs(a - w) < 2 for a, w in zip(got, want)), (n, got, want); assert m.get_num_triangles(0) >= e["tris"] * .99
    unreal.EditorAssetLibrary.save_loaded_asset(m); print("BANK ok", n, m.get_num_triangles(0))
