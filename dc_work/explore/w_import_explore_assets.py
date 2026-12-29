# w_import_explore_assets -- headless worker (ue_worker), 25 Dec 2026 (explore3): the parachute canopy into /Game/DC/Explore
#   python dc_work/editor/ue_worker.py -f dc_work/explore/w_import_explore_assets.py
# SM_EX_Parachute (chute_mesh.py's FBX, cm, no collision, Nanite off) on M_EX_VertexColor (ours: vertex colour -> base colour,
# rough, two-sided), so the Explorer pak needs no other pak's material.
import unreal
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
DEST = "/Game/DC/Explore"
mp = f"{DEST}/M_EX_VertexColor"
if lib.does_asset_exist(mp): mat = unreal.load_asset(mp)
else:
    mat = at.create_asset("M_EX_VertexColor", DEST, unreal.Material, unreal.MaterialFactoryNew())
    vc = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -300, 0)
    assert mel.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)   # VertexColor has no pin called "RGB" (it failed silently and drew black); these FBX colours are linear already
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 200); r.set_editor_property("r", 0.85)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mat.set_editor_property("two_sided", True)
    mel.recompile_material(mat); lib.save_loaded_asset(mat)
# (x, y, z) sizes chute_mesh.py prints
for N, WANT in (("SM_EX_Parachute", (300, 979.4, 436.3)), ("SM_EX_ChuteRig", (39.2, 49.7, 57.9)), ("SM_EX_ChuteRigSuit", (39.2, 63.2, 54.6))):
    t = unreal.AssetImportTask(); t.filename = f"D:/MTLiveMap/dc_work/explore/chute/{N}.fbx"; t.destination_path = DEST
    t.destination_name = N; t.automated = True; t.replace_existing = True; t.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.import_materials = False; ui.import_textures = False
    sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 0.01
    sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE; sd.generate_lightmap_u_vs = False
    t.options = ui
    at.import_asset_tasks([t])
    m = unreal.load_asset(f"{DEST}/{N}"); assert m
    aid = m.get_editor_property("asset_import_data")
    if isinstance(aid, unreal.FbxStaticMeshImportData): aid.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    ns = m.get_editor_property("nanite_settings"); ns.enabled = False; m.set_editor_property("nanite_settings", ns)
    m.set_material(0, mat)
    bs = m.get_editor_property("body_setup"); bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX); m.set_editor_property("body_setup", bs)
    b = m.get_bounding_box(); ext = (b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z)
    assert all(abs(e - w) < 3 for e, w in zip(ext, WANT)), (N, "bounds", ext, WANT)
    assert unreal.StaticMeshEditorSubsystem().has_vertex_colors(m) if hasattr(unreal, "StaticMeshEditorSubsystem") else True
    lib.save_loaded_asset(m)
    print("EXPLORE ASSETS", N, "bounds", [round(v) for v in ext])

# the hanging pose + its montage (chute_pose.py's keys), through the suits' own importer, on the game-ordered skeleton
src = open(r"D:/MTLiveMap/dc_work/suits/anim/w_import_finkick.py", encoding="utf-8").read()
for a, b in (("D:/MTLiveMap/dc_work/suits/anim/keys.json", "D:/MTLiveMap/dc_work/explore/chute/keys.json"), ('DEST = "/Game/DC/BoaterTown/Suits/Anim"', 'DEST = "/Game/DC/Explore/Anim"')):
    assert src.count(a) == 1, a; src = src.replace(a, b)
exec(src, dict(globals(), FK_SEQ="A_EX_ChuteHang", FK_MONTAGE="AM_EX_ChuteHang", FK_SKEL="/Game/DC/BoaterTown/SuitsAnimSkel/SK_MTCharacter"))
