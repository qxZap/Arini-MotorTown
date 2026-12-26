# 25 Dec 2026 crane7 -- ONLY after the user's OK on Downloads\BT_crane7_end_before_after.png / BT_crane7_poses_sheet.png:
# imports the new crane end gear (hook_ring.py -> dc_work/fishing/work/crane7/SM_BT_NetHookRing.fbx) next to the other
# fishing meshes, its slots on the existing crane materials, no collision (it swings on the whip). fishing.hpp switches to
# it (kGeoNew) by itself once the mesh ships.
#   blender -b --python dc_work/fishing/hook_ring.py -- D:/MTLiveMap/dc_work/fishing/work/crane7
#   python dc_work/editor/ue_worker.py -f dc_work/fishing/w_hook_ring.py
#   MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/BoaterTown/Fishing/SM_BT_NetHookRing
#   copy the cooked SM_BT_NetHookRing.* into BoaterTown_P/MotorTown/Content/DC/BoaterTown/Fishing, then the boats pack
import unreal
D, FBX = "/Game/DC/BoaterTown/Fishing", "D:/MTLiveMap/dc_work/fishing/work/crane7/SM_BT_NetHookRing.fbx"
t = unreal.AssetImportTask(); t.filename = FBX; t.destination_path = D; t.destination_name = "SM_BT_NetHookRing"
t.automated = True; t.replace_existing = True; t.save = False
o = unreal.FbxImportUI(); o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
o.static_mesh_import_data.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
t.options = o
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
sm = unreal.load_asset(f"{D}/SM_BT_NetHookRing"); assert sm
L = lambda n: unreal.load_asset(f"{D}/{n}")
PAINT, GALV = L("M_BT_PaintedSteel"), L("M_BT_Galvanised"); assert PAINT and GALV
mats = list(sm.get_editor_property("static_materials"))
for s_ in mats: s_.material_interface = PAINT if str(s_.material_slot_name).startswith("Paint") else GALV
sm.set_editor_property("static_materials", mats)
unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(sm)
unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
unreal.log_warning(f"HOOKRING imported: tris {sm.get_num_triangles(0)}, slots " + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats))
