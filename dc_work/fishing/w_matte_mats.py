# 25 Dec 2026 crane7 (user: "most of the crane textures are still shiny"; screenshot 12:36: the charcoal arm reads blue-green
# from the sky's reflection): every crane material MATTE -- roughness 0.95, metallic 0, Specular 0.15 (UE's default 0.5
# mirrors the sky at grazing angles even on a rough black base). Same asset names, so no mesh or blueprint changes.
# python dc_work/editor/ue_worker.py -f dc_work/fishing/w_matte_mats.py
import unreal
D = "/Game/DC/BoaterTown/Fishing"
mel, lib = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
def E(m, cls, x, y, **p):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in p.items(): e.set_editor_property(k, v)
    return e
def matte(m, base, rough=0.95, spec=0.15):
    """base: an RGB tuple, or None = the vertex colour"""
    b = E(m, unreal.MaterialExpressionVertexColor, -500, 0) if base is None else E(m, unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(*base, 1))
    if base is None:   # VertexColor has no pin called "RGB": that call failed silently and drew black. Stored colours are sRGB bytes, hence ^2.2
        pw = E(m, unreal.MaterialExpressionPower, -300, 0, const_exponent=2.2); assert mel.connect_material_expressions(b, "", pw, "Base"); b = pw
    assert mel.connect_material_property(b, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(E(m, unreal.MaterialExpressionConstant, -500, 200, r=0.0), "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(E(m, unreal.MaterialExpressionConstant, -500, 300, r=rough), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(E(m, unreal.MaterialExpressionConstant, -500, 400, r=spec), "", unreal.MaterialProperty.MP_SPECULAR)
def save(m, name):
    mel.recompile_material(m); lib.save_loaded_asset(m, False)
    unreal.log_warning(f"MATTE {name}: {len(mel.get_used_textures(m))} textures, blend {m.get_editor_property('blend_mode')}")
for name, base in (("M_BT_PaintedSteel", (0.035, 0.035, 0.04)), ("M_BT_PaintedSteelBig", (0.035, 0.035, 0.04)),
                   ("M_BT_Galvanised", (0.40, 0.42, 0.44)), ("M_BT_VC", None)):
    m = unreal.load_asset(f"{D}/{name}"); assert m, name
    mel.delete_all_material_expressions(m); matte(m, base); save(m, name)
# the net (the bundle on the crane, the trawl net): vertex colour x the twine mask, masked, two-sided -- rebuilt the same way
# w_import_fish.material() makes it, plus the matte inputs
m = unreal.load_asset(f"{D}/M_BT_Net"); t = unreal.load_asset(f"{D}/T_BT_NetMask"); assert m and t
mel.delete_all_material_expressions(m); matte(m, None, 0.95, 0.12)
uv = E(m, unreal.MaterialExpressionTextureCoordinate, -900, 600)
s = E(m, unreal.MaterialExpressionTextureSample, -600, 600, texture=t, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
mel.connect_material_expressions(uv, "", s, "UVs")
mel.connect_material_property(s, "R", unreal.MaterialProperty.MP_OPACITY_MASK)
assert m.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_MASKED
save(m, "M_BT_Net")
