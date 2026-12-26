# 24 Dec 2026 crane2: import the approved v2 SM_BT_TrawlNet (w_import_fish.py ONLY) and dress its slots by w_crane_mats.py's
# rule with the EXISTING materials (no material rebuild). Run: python dc_work/editor/ue_worker.py -f dc_work/fishing/w_net_v2.py
import unreal
ONLY = ['SM_BT_TrawlNet']
exec(open(r'D:/MTLiveMap/dc_work/fishing/w_import_fish.py', encoding='utf-8').read())
D = "/Game/DC/BoaterTown/Fishing"
L = lambda n: unreal.load_asset(f"{D}/{n}")
PAINT, GALV, ROPE, NETM, VCM = L("M_BT_PaintedSteel"), L("M_BT_Galvanised"), L("M_BT_Rope"), L("M_BT_Net"), L("M_BT_VC")
assert all((PAINT, GALV, ROPE, NETM, VCM))
sm = L("SM_BT_TrawlNet"); mats = list(sm.get_editor_property("static_materials"))
for s_ in mats:
    n = str(s_.material_slot_name)
    s_.material_interface = NETM if n.startswith("Net") else PAINT if n.startswith("Paint") else GALV if n.startswith(("Steel", "Strap")) else ROPE if n.startswith("Rope") else VCM
sm.set_editor_property("static_materials", mats)
unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
unreal.log_warning("NETV2 " + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats) + f" tris {sm.get_num_triangles(0)}")
