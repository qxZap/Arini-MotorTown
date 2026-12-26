# 25 Dec 2026: re-import the three catch sacks (rope structure added) through w_import_fish.py ONLY (it keeps the fish
# material, the net material and the box collision the sacks simulate on), then rope / steel / strap slots as w_crane_mats does.
# python dc_work/editor/ue_worker.py -f dc_work/fishing/w_sacks5.py
import unreal
ONLY = ["SM_BT_FishSack_Coastal", "SM_BT_FishSack_Reef", "SM_BT_FishSack_Deep"]
exec(open(r'D:/MTLiveMap/dc_work/fishing/w_import_fish.py', encoding='utf-8').read())
D = "/Game/DC/BoaterTown/Fishing"
L = lambda n: unreal.load_asset(f"{D}/{n}")
GALV, ROPE = L("M_BT_Galvanised"), L("M_BT_Rope")
assert GALV and ROPE
for name in ONLY:
    sm = L(name); mats = list(sm.get_editor_property("static_materials"))
    for s_ in mats:
        n = str(s_.material_slot_name)
        if n.startswith(("Steel", "Strap")): s_.material_interface = GALV
        elif n.startswith("Rope"): s_.material_interface = ROPE
    sm.set_editor_property("static_materials", mats)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    unreal.log_warning(f"SACKS5 {name}: tris {sm.get_num_triangles(0)} " + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats))
