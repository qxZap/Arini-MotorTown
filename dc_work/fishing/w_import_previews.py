# Headless (ue_worker), 23 Dec 2026: the three net items' shop / held preview meshes (preview_meshes.py) ->
# /Game/DC/BoaterTown/Fishing, dressed by slot name like the crane (w_crane_mats.py's rule), one box collision each
# (the item can be put down).
#   python dc_work/editor/ue_worker.py -f dc_work/fishing/w_import_previews.py
import unreal
at = unreal.AssetToolsHelpers.get_asset_tools()
H, D = "D:/MTLiveMap/dc_work/fishing/fbx_game", "/Game/DC/BoaterTown/Fishing"
NAMES = ["SM_BT_NetCranePreview", "SM_BT_NetCraneBigPreview", "SM_BT_RollNetPreview"]
M = {k: unreal.load_asset(f"{D}/{k}") for k in ("M_BT_PaintedSteel", "M_BT_Galvanised", "M_BT_Rope", "M_BT_Glow", "M_BT_GaugeFace", "M_BT_VC", "M_BT_Net")}
assert all(M.values()), [k for k, v in M.items() if not v]


def pick(n):
    return M["M_BT_GaugeFace"] if n.startswith("GlowFace") else M["M_BT_Glow"] if n.startswith("Glow") else M["M_BT_Net"] if n.startswith("Net") else \
        M["M_BT_PaintedSteel"] if n.startswith("Paint") else M["M_BT_Galvanised"] if n.startswith(("Steel", "Strap")) else \
        M["M_BT_Rope"] if n.startswith("Rope") else M["M_BT_VC"]


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for name in NAMES:
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sd = ui.static_mesh_import_data
    sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 1.0; sd.generate_lightmap_u_vs = True
    sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/{name}.fbx"; tk.destination_path = D; tk.destination_name = name
    tk.automated = True; tk.replace_existing = True; tk.save = False; tk.options = ui
    at.import_asset_tasks([tk])
    sm = unreal.load_asset(f"{D}/{name}"); assert sm, name
    mats = list(sm.get_editor_property("static_materials"))
    for s_ in mats: s_.material_interface = pick(str(s_.material_slot_name))
    sm.set_editor_property("static_materials", mats)
    sub.remove_collisions(sm)
    assert sub.add_simple_collisions(sm, unreal.ScriptCollisionShapeType.BOX) >= 0, name
    b = sm.get_bounding_box()
    unreal.log_warning(f"PREVIEWIMPORT {name}: {len(mats)} slots, box {b.max.x - b.min.x:.0f} x {b.max.y - b.min.y:.0f} x {b.max.z - b.min.z:.0f} cm, "
                       + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats))
