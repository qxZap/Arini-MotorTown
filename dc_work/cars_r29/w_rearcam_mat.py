# ue_worker, 29 Dec 2026: the reverse camera filmed a finished picture without eye adaptation: white by day. Now it films raw scene light (rear_cam.cpp sets CaptureSource = SceneColorHDR)
# into a 16-bit target, and the unlit screen gives the same light out: the driver's own view exposes it, at any hour. Material and targets changed in place.
import unreal
mel, lib = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary; m = unreal.load_asset("/Game/DC/RearCam/M_DC_RearCam"); assert m; C = ("SteelWedge", "StaticBolt", "CrimsonStrike")
for c in C:
    r = unreal.load_asset(f"/Game/DC/RearCam/RT_DC_RearCam_{c}"); r.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA16F); assert lib.save_loaded_asset(r, False)
mel.delete_all_material_expressions(m); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
s = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0); s.set_editor_property("parameter_name", "Feed"); s.set_editor_property("texture", unreal.load_asset("/Game/DC/RearCam/RT_DC_RearCam_SteelWedge")); s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
assert mel.connect_material_property(s, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m); assert lib.save_loaded_asset(m, False)
for c in C:
    i = unreal.load_asset(f"/Game/DC/RearCam/MI_DC_RearCam_{c}"); t = mel.get_material_instance_texture_parameter_value(i, "Feed"); assert i.get_editor_property("parent") == m and c in t.get_name(), (c, t)
unreal.log_warning("REARCAM MAT ok")
