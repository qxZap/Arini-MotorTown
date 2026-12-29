# 28 Dec 2026: re-imports the gauge meshes (dial on the crane bases and roll net drums, needle), slots as w_crane3.py
import unreal
ONLY = ["SM_BT_NetCraneBase", "SM_BT_NetCraneBaseBig", "SM_BT_RollNetDrum", "SM_BT_RollNetDrumS", "SM_BT_GaugeNeedle"]
exec(open(r'D:/MTLiveMap/dc_work/fishing/w_import_fish.py', encoding='utf-8').read())
D = "/Game/DC/BoaterTown/Fishing"
L = lambda n: unreal.load_asset(f"{D}/{n}")
PAINT, PAINT_BIG, GALV, ROPE, NETM, VCM, GLOW, FACE = [L(n) for n in ("M_BT_PaintedSteel", "M_BT_PaintedSteelBig", "M_BT_Galvanised", "M_BT_Rope",
                                                                      "M_BT_Net", "M_BT_VC", "M_BT_Glow", "M_BT_GaugeFace")]
assert all((PAINT, PAINT_BIG, GALV, ROPE, NETM, VCM, GLOW, FACE))
for name in ONLY:
    sm = L(name); mats = list(sm.get_editor_property("static_materials"))
    paint = PAINT_BIG if name.endswith("Big") else PAINT
    for s_ in mats:
        n = str(s_.material_slot_name)
        s_.material_interface = FACE if n.startswith("GlowFace") else GLOW if n.startswith("Glow") else NETM if n.startswith("Net") else \
            paint if n.startswith("Paint") else GALV if n.startswith(("Steel", "Strap")) else ROPE if n.startswith("Rope") else VCM
    sm.set_editor_property("static_materials", mats)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    unreal.log_warning(f"GAUGE {name}: tris {sm.get_num_triangles(0)} " + ", ".join(f"{s_.material_slot_name}={s_.material_interface.get_name()}" for s_ in mats))

# w_import_fish.py ends in w_crane_mats.py, which rebuilds the OLD textured materials: put the matte ones back
exec(open(r"D:/MTLiveMap/dc_work/fishing/w_matte_mats.py", encoding="utf-8").read())
