# Rescue cage (25 Dec 2026): dc_work/cage/fbx (cage_model.py --fbx) -> /Game/DC/Vehicles/RescueCage. Run through ue_worker:
#   python dc_work/editor/ue_worker.py -f dc_work/cage/w_import_cage.py
# Copy of the aircraft import: classic FBX, vertex colours (REPLACE) on one material M_Cage_VC, the FBX's own UCX boxes
# (body: floor slab, walls, door header, ring box; each door leaf: one box), one convex per UCX.
import unreal
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
D = "/Game/DC/Vehicles/RescueCage"; F = r"D:/MTLiveMap/dc_work/cage/fbx"
mp = f"{D}/M_Cage_VC"
m = unreal.load_asset(mp) if lib.does_asset_exist(mp) else at.create_asset("M_Cage_VC", D, unreal.Material, unreal.MaterialFactoryNew())
ONLY = globals().get("ONLY")   # e.g. ONLY = {"SM_RescueCage"}: just that mesh, the material untouched
if not ONLY:
    mel.delete_all_material_expressions(m)
    vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -500, 0)
    mel.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200); r.set_editor_property("r", 0.55)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    s = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 300); s.set_editor_property("r", 0.1)
    mel.connect_material_property(s, "", unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(m); lib.save_loaded_asset(m)
EXPECT_UCX = {"SM_RescueCage": 13, "SM_RescueCage_DoorL": 1, "SM_RescueCage_DoorR": 1}
for name, nucx in EXPECT_UCX.items():
    if ONLY and name not in ONLY:
        continue
    t = unreal.AssetImportTask(); t.filename = f"{F}/{name}.fbx"; t.destination_path = D; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.import_materials = False; ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 1.0
    sd.generate_lightmap_u_vs = False; sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    sd.set_editor_property("one_convex_hull_per_ucx", True)
    t.options = ui
    at.import_asset_tasks([t]); sm = unreal.load_asset(f"{D}/{name}")
    assert sm, name
    slots = list(sm.get_editor_property("static_materials"))
    for sl in slots:
        sl.material_interface = m
    sm.set_editor_property("static_materials", slots)
    lib.save_loaded_asset(sm); b = sm.get_bounding_box()
    n = sub.get_convex_collision_count(sm)
    print("CAGEIMP", name, [round(v, 1) for v in (b.min.x, b.min.y, b.min.z)], [round(v, 1) for v in (b.max.x, b.max.y, b.max.z)],
          "slots", len(slots), "convex", n, "vc", sub.has_vertex_colors(sm))
    assert n == nucx, f"{name}: {n} convex hulls, expected {nucx}"
    assert sub.has_vertex_colors(sm), f"{name}: no vertex colours"
    if name == "SM_RescueCage":   # 3.3 x 2.9 x 4.6 m in cm, origin at the skids' underside
        assert 300 < b.max.x - b.min.x < 400 and 280 < b.max.y - b.min.y < 320 and 440 < b.max.z < 480 and abs(b.min.z) < 1, "body bounds"
