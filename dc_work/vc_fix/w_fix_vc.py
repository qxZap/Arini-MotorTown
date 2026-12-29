# the four materials whose base colour was never wired (black in game): wires the vertex colour in, changes nothing else.  python dc_work/editor/ue_worker.py -f dc_work/vc_fix/w_fix_vc.py
import unreal
VC_ONLY = __import__("os").environ.get("VC_ONLY", "M_BT_VC M_BT_Net M_WL_Animal M_EX_VertexColor").split()   # what the user picked
mel, lib, BC = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary, unreal.MaterialProperty.MP_BASE_COLOR
for p, srgb in (("BoaterTown/Fishing/M_BT_VC", True), ("BoaterTown/Fishing/M_BT_Net", True), ("Wildlife/M_WL_Animal", True), ("Explore/M_EX_VertexColor", False)):   # srgb: its meshes store sRGB bytes, the node gives them raw
    if not p.endswith(tuple(VC_ONLY)): continue
    m = unreal.load_asset("/Game/DC/" + p); assert m, p
    if mel.get_material_property_input_node(m, BC): unreal.log_warning(f"VCFIX {p}: already wired"); continue
    n = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -700, 0)
    if srgb: w = mel.create_material_expression(m, unreal.MaterialExpressionPower, -400, 0); w.set_editor_property("const_exponent", 2.2); assert mel.connect_material_expressions(n, "", w, "Base"), p; n = w
    assert mel.connect_material_property(n, "", BC), p
    mel.recompile_material(m); lib.save_loaded_asset(m, False); unreal.log_warning(f"VCFIX {p}: wired")
