# 25 Dec 2026 (user: the crane's materials look far too detailed -- "concrete or metal thing" textures; the game's look is
# plain): M_BT_PaintedSteel, M_BT_PaintedSteelBig and M_BT_Galvanised rebuilt as FLAT materials -- a constant (or the
# vertex colour, the paint) base, matte, no textures, no normal map. Same asset names, so no mesh changes.
# python dc_work/editor/ue_worker.py -f dc_work/fishing/w_flat_mats.py
import unreal
D = "/Game/DC/BoaterTown/Fishing"
mel, lib = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
def E(m, cls, x, y, **p):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in p.items(): e.set_editor_property(k, v)
    return e
def flat(name, base, metallic, rough):
    m = unreal.load_asset(f"{D}/{name}"); assert m, name
    mel.delete_all_material_expressions(m)
    b = E(m, unreal.MaterialExpressionVertexColor, -500, 0) if base is None else E(m, unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(*base, 1))
    if base is None:   # VertexColor has no pin called "RGB": that call failed silently and drew black. Stored colours are sRGB bytes, hence ^2.2
        pw = E(m, unreal.MaterialExpressionPower, -300, 0, const_exponent=2.2); assert mel.connect_material_expressions(b, "", pw, "Base"); b = pw
    assert mel.connect_material_property(b, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(E(m, unreal.MaterialExpressionConstant, -500, 200, r=metallic), "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(E(m, unreal.MaterialExpressionConstant, -500, 300, r=rough), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    lib.save_loaded_asset(m, False)
    unreal.log_warning(f"FLATMAT {name}: base {'vertex colour' if base is None else base}, metallic {metallic}, roughness {rough}, "
                       f"{len(mel.get_used_textures(m))} textures")
# the user's crane reads BLACK in game (their screenshot: "orange instead of black" on the factory one), so both paints are
# one plain matte charcoal -- the shop crane and the factory crane look the same whichever item it is
flat("M_BT_PaintedSteel", (0.035, 0.035, 0.04), 0.1, 0.65)
flat("M_BT_PaintedSteelBig", (0.035, 0.035, 0.04), 0.1, 0.65)
flat("M_BT_Galvanised", (0.40, 0.42, 0.44), 0.3, 0.6)      # plain grey metal (pins, rams' rods, anchors, deck gear)
